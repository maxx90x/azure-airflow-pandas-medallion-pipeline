# Gold Layer Documentation
Project: Medallion Architecture - European Airport Traffic and Weather Analytics (2021-2025)

## 1. Purpose & Scope of the Gold Layer

The Gold layer is the analytics-ready layer of the pipeline. It stores validated Silver data in dimensional tables for reporting and analysis.

## 2. Gold Input Sources

| Source | Description | Comes From | Used For |
|---|---|---|---|
| `valid_rows.csv` | Silver rows that passed validation | `data/silver/valid_rows.csv` | Build Gold dimensions and fact table |

## 3. Gold Output Tables

| Table | Purpose |
|---|---|
| `gold.dim_date` | Date dimension for calendar analysis |
| `gold.dim_airport` | Airport dimension with location attributes |
| `gold.fact_flights` | Fact table with flight, delay, and weather measures |

## 4. Gold Scripts and Flow

1. `src/python/gold_tables_creation.py`
   Creates the `gold` schema and Gold tables in SQL Server.
2. `src/python/data_loading_to_gold.py`
   Reads `data/silver/valid_rows.csv`, builds `dim_date`, `dim_airport`, and `fact_flights`, then loads them to SQL Server.

## 5. Gold Modeling Rules

- Gold loads only from `valid_rows.csv`.
- `dim_date` is built from distinct validated dates.
- `dim_airport` is built from distinct airport records using `apt_icao`.
- `fact_flights` joins to `dim_date` through `date_key`.
- `fact_flights` joins to `dim_airport` through `departure_apt_key`.
- `fact_flights.departures` uses Silver `departures_data_submitted`.
- `fact_flights.departures_delay_m` uses Silver `delay_minutes`.

## 6. Handoff to Reporting

| Gold Table | Reporting Use |
|---|---|
| `gold.dim_date` | Filtering and grouping by date, month, year, season, weekday/weekend |
| `gold.dim_airport` | Filtering and grouping by airport, city, country, and coordinates |
| `gold.fact_flights` | Analyzing departures, delay minutes, and weather conditions |