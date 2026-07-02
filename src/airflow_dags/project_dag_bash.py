from airflow import DAG
from airflow.utils.dates import days_ago
from airflow.operators.bash import BashOperator
from airflow.utils.task_group import TaskGroup
from airflow.models import Variable
import datetime

"""
Airflow DAG to orchestrate the mini ETL pipeline.

Notes for deployment:
- Set an Airflow Variable named `project_root` to the absolute path
  of the project on the Airflow worker (e.g. `/opt/mini_etl_project`).
  If not set, the DAG defaults to `/opt/mini_etl_project`.
- The DAG runs the Python scripts under `src/python/` using `python3`.
"""

PROJECT_ROOT = Variable.get("project_root", default_var="/opt/mini_etl_project")
PYTHON_CMD = Variable.get("python_cmd", default_var="python3")

default_args = {
    'owner': 'airflow',
    'depends_on_past': False,
    'retries': 1,
}

with DAG(
    dag_id='project_dag',
    default_args=default_args,
    description='Orchestrate ETL pipeline (bronze -> silver -> gold)',
    schedule_interval='@daily',
    start_date=days_ago(1),
    catchup=False,
) as dag:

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

        # the ingestions takes one hour to complete so we will use the finished csv instead
        # ingest_weather_data = BashOperator(
        #     task_id='ingest_weather_data',
        #     bash_command=f'cd {PROJECT_ROOT} && {PYTHON_CMD} src/python/ingest_weather_data.py',
        # )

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

    # Define dependencies between groups and tasks
    # Bronze must finish before silver prep starts
    bronze_ingest >> silver_prep

    # Within silver_prep, set sensible ordering:
    # - `join_top250_locations` requires `clean_airport_locations` and `ingest_top250_airports` (from bronze)
    clean_airport_locations >> join_top250_locations
    ingest_top250_airports = bronze_ingest.get_task('ingest_top250_airports')
    ingest_top250_airports >> join_top250_locations

    # Weather ingestion depends on joined locations

    ### ingest_weather_data takes 1 h so we will directly use the csv
    # join_top250_locations >> ingest_weather_data >> clean_weather_data
    join_top250_locations >> clean_weather_data

    # Flight cleaning depends on flights ingestion
    ingest_airport_flights = bronze_ingest.get_task('ingest_airport_flights')
    ingest_airport_flights >> clean_airport_flights

    # Validation joins needs cleaned flights and cleaned weather
    [clean_airport_flights, clean_weather_data] >> validation_joins >> validate_silver

    # Gold creation/load after validations
    validate_silver >> create_gold_tables >> load_gold_tables

    # Optionally handle review rows after validation
    validate_silver >> handle_review_rows
