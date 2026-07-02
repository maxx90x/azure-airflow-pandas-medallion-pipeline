# European Airport Traffic and Weather Analytics

Data Engineering mini-project using a Medallion Architecture pipeline for European airport traffic, delay, and weather analytics from 2021-2025.

## Project Overview

This project builds an end-to-end ETL/ELT pipeline that combines European airport traffic, delay, airport geography, date, and weather data into analytics-ready Gold tables for BI reporting.

## Architecture

The project follows a Bronze, Silver, and Gold Medallion Architecture.


![Medallion architecture](documentation/medallion_architecture_flow_chart.png)

## Source Data

Exact source URLs and source file paths are documented in [documentation/data_dictionary.md](documentation/data_dictionary.md) under `Source Systems`.

## Repository Structure

```text
data/
  bronze/       Raw ingested files
  silver/       Cleaned, joined, and validated files
  source/       Local source files required by the pipeline
documentation/
  bronze_layer_documentation.md
  silver_layer_documentation.md
  gold_layer_documentation.md
  data_dictionary.md
  project_runbook.md
src/
  python/       Pipeline scripts
```

## How to Run

The full execution order, prerequisites, validation checks, and Gold loading steps are documented in [documentation/project_runbook.md](documentation/project_runbook.md).

## Documentation Index

- [Bronze layer documentation](documentation/bronze_layer_documentation.md)
- [Silver layer documentation](documentation/silver_layer_documentation.md)
- [Gold layer documentation](documentation/gold_layer_documentation.md)
- [Data dictionary and source systems](documentation/data_dictionary.md)
- [Project runbook](documentation/project_runbook.md)
- [Gold model diagram](documentation/gold_model_diagram.png)
- [Medallion architecture diagram](documentation/medallion_architecture_flow_chart.png)

## Requirements

- Internet access for EuroControl, OpenFlights, and Open-Meteo ingestion
- `data/source/top_250_airports_europe_2025.csv`
- ODBC Driver 18 for SQL Server and `.env` database connection values for Gold table creation/loading
