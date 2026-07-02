from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.utils.task_group import TaskGroup
from airflow.models import Variable
import pendulum
import datetime


# These files Need to exists before starting airflow

# source folder:
# - top_250_airports_europe_2025.csv

# silver folder:
# - stg_weather_daily.csv


"""
Airflow DAG to orchestrate the mini ETL pipeline.

Notes for deployment:
- Set an Airflow Variable named `project_root` to the absolute path
  of the project on the Airflow worker (e.g. `/opt/mini_etl_project`).
  If not set, the DAG defaults to ~/mini_etl_project.
- The DAG runs the Python scripts using the virtual environment's python.
"""

# Path to your local WSL project directory
PROJECT_ROOT = Variable.get("project_root", default_var="~/mini_etl_project")
# Use Python directly from your .venv to ensure all installed packages are found
PYTHON_CMD = Variable.get("python_cmd", default_var="./.venv/bin/python3")

default_args = {
    'owner': 'airflow',
    'depends_on_past': False,
    'retries': 1,
}

with DAG(
    dag_id="mini_etl_project_dag",
    default_args=default_args,
    description="Orchestrate ETL pipeline (bronze -> silver -> gold)",
    schedule="0 2 * * *", # Airflow 3.x uses 'schedule' instead of 'schedule_interval'
    # start_date=pendulum.datetime(2026, 1, 1, tz="UTC"), # Airflow 3.x modern timezone-aware start date
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Berlin"),
    catchup=False,
) as dag:

    # =========================================================================
    # TASK DEFINITIONS
    # =========================================================================

    # Bronze ingestion: these can run in parallel
    with TaskGroup('bronze_ingest', tooltip='Ingest bronze layer files') as bronze_ingest:
        ingest_airport_flights = BashOperator(
            task_id='ingest_airport_flights',
            bash_command=f'cd {PROJECT_ROOT} && {PYTHON_CMD} src/python/ingest_airport_flights.py',
        )

        ingest_airports_source = BashOperator(
            task_id='ingest_airports_source',
            bash_command=f'cd {PROJECT_ROOT} && {PYTHON_CMD} src/python/ingest_airports_source.py',
        )

        ingest_top250_airports = BashOperator(
            task_id='ingest_top250_airports',
            bash_command=f'cd {PROJECT_ROOT} && {PYTHON_CMD} src/python/ingest_top250_airports.py',
        )

    # Silver preparation: cleaning, joins, and weather ingestion
    with TaskGroup('silver_prep', tooltip='Prepare silver staging tables') as silver_prep:
        clean_airport_locations = BashOperator(
            task_id='clean_airport_locations',
            bash_command=f'cd {PROJECT_ROOT} && {PYTHON_CMD} src/python/clean_airport_locations.py',
        )

        join_top250_locations = BashOperator(
            task_id='join_top250_locations',
            bash_command=f'cd {PROJECT_ROOT} && {PYTHON_CMD} src/python/join_top250_locations.py',
        )

        # # takes one hour to complete so we wont use it for demonstration
        # ingest_weather_data = BashOperator(
        #     task_id='ingest_weather_data',
        #     bash_command=f'cd {PROJECT_ROOT} && {PYTHON_CMD} src/python/ingest_weather_data.py',
        # )

        # just a dummy for ingest_weather for the live demo
        ingest_weather_data = BashOperator(
            task_id='ingest_weather_data',
            bash_command='echo ingested',
        )

        clean_weather_data = BashOperator(
            task_id='clean_weather_data',
            bash_command=f'cd {PROJECT_ROOT} && {PYTHON_CMD} src/python/clean_weather_data.py',
        )

        clean_airport_flights = BashOperator(
            task_id='clean_airport_flights',
            bash_command=f'cd {PROJECT_ROOT} && {PYTHON_CMD} src/python/clean_airport_flights.py',
        )

    # Validation joins and validation
    validation_joins = BashOperator(
        task_id='validation_joins',
        bash_command=f'cd {PROJECT_ROOT} && {PYTHON_CMD} src/python/validation_joins.py',
    )

    validate_silver = BashOperator(
        task_id='validate_silver',
        bash_command=f'cd {PROJECT_ROOT} && {PYTHON_CMD} src/python/validate_silver.py',
    )

    # Gold creation and loading
    create_gold_tables = BashOperator(
        task_id='create_gold_tables',
        bash_command=f'cd {PROJECT_ROOT} && {PYTHON_CMD} src/python/gold_tables_creation.py',
    )

    load_gold_tables = BashOperator(
        task_id='load_gold_tables',
        bash_command=f'cd {PROJECT_ROOT} && {PYTHON_CMD} src/python/data_loading_to_gold.py',
    )

    # Optional: handle review rows if you want to process review_rows.csv
    handle_review_rows = BashOperator(
        task_id='handle_review_rows',
        bash_command=f'cd {PROJECT_ROOT} && {PYTHON_CMD} src/python/handle_review_rows.py',
        trigger_rule='none_failed_min_one_success',
    )

    # =========================================================================
    # DEPENDENCIES (Airflow 3.x compatible)
    # =========================================================================
    
    # 1. Entire Bronze group must finish before Silver prep starts
    bronze_ingest >> silver_prep

    # 2. Within silver_prep: clean -> join
    clean_airport_locations >> join_top250_locations
    ingest_top250_airports >> join_top250_locations
    ingest_airport_flights >> clean_airport_flights

    # 3. Weather data cleaning starts after the location join
    # takes one hour so we wont to ingest weather data

    # ingest weather dummy for the live demo
    join_top250_locations >> ingest_weather_data >> clean_weather_data
    # join_top250_locations >> clean_weather_data

    # 4. Validation requires cleaned flights and cleaned weather data
    [clean_airport_flights, clean_weather_data] >> validation_joins >> validate_silver

    # 5. Gold layer is built after successful validations
    validate_silver >> create_gold_tables >> load_gold_tables

    # 6. Optional review task execution after validation
    validate_silver >> handle_review_rows