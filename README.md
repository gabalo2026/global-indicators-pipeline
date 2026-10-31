# Global Indicators Pipeline

A data pipeline that ingests global development indicators from several sources and formats (JSON, XML, CSV), organizes them in medallion layers (bronze, silver, gold) and loads them into SQL Server for analysis.

This is a learning and portfolio project, built in two versions: the first with Python and pandas, the second adding orchestration and a cloud-oriented architecture.

> **Status: work in progress.** The connectors, the transformations and their unit tests are finished. The extract, transform and load stages are being built.

## Data sources

| Source | Format | Content |
|---|---|---|
| World Bank Indicators API | JSON | Indicator values per country and year |
| World Bank Countries API | XML | Countries with their region and income level |
| Our World in Data | CSV | Indicator files, downloaded by slug |

All sources can be joined by country code and year.

Indicators currently configured: `SP.POP.TOTL` (population, total) from the World Bank and `co-emissions-per-capita` from Our World in Data. More indicators are planned (for example GDP per capita and life expectancy).

## Architecture

```
Sources  →  Bronze (files)  →  Silver (Parquet)  →  Stage (SQL Server)  →  Gold (SQL Server)
```

| Layer | Content |
|---|---|
| Bronze | Data as it comes from each source, saved in the source's own format (`.json`, `.xml`, `.csv`) on the local filesystem. |
| Silver | Selected fields with the right data types, saved as Parquet. |
| Stage and gold | SQL Server tables. The target model is a narrow fact table (country, indicator, year) with country, indicator and year dimensions. |

Bronze folder layout, one folder per source, dataset and ingest date:

```
data/bronze/
├── world_bank/
│   ├── SP.POP.TOTL/ingest_date=YYYY-MM-DD/
│   └── countries/ingest_date=YYYY-MM-DD/
└── owid/
    └── co-emissions-per-capita/ingest_date=YYYY-MM-DD/
```

Each ingest is a full snapshot in its own date folder, so bronze keeps the history of what each source sent.

## Design decisions

- **One client per source, with a shared HTTP client.** `RequestClient` retries failed requests with exponential backoff, only for errors that can succeed later (timeouts, connection errors, HTTP 429 and 5xx). Client errors such as 400 and 404 fail immediately. The retry loop is written by hand in this version.
- **Completeness check.** Every paginated fetch compares the total reported by the API with the records collected, and fails if they differ.
- **Clients return source data; transformations select fields.** The clients do not reshape anything. The functions in `transformations/` take source records in and return the selected fields, with no file or database access.
- **Bronze is equivalent to the source, not byte-identical.** The clients parse JSON and XML, so the saved content is the same data but the original text layout (spacing, formatting) may differ. The Our World in Data CSV is saved exactly as received.
- **SQL Server credentials come from environment variables,** never from the code.

## Tech stack

**In use**

- Python
- `requests` for HTTP and `lxml` for XML
- `pytest` and `pytest-cov` for the unit tests

**Planned for this version**

- `pandas` and `pyarrow` for the silver layer
- `SQLAlchemy` and `pyodbc` for SQL Server
- Great Expectations for data quality checks
- `ruff` as linter

**Planned for the second version**

- Airflow for orchestration and dbt for the star schema
- A cloud database and intermediate storage such as S3
- `tenacity` for the retry logic
- GitHub Actions to run the tests on every push

## Project structure

```
global_indicators_pipeline/
├── config/              # Settings (paths, URLs, indicators, SQL Server)
├── connectors/          # RequestClient, WorldBankClient, OWIDClient, SQLServerClient
├── transformations/     # Field selection for indicators and countries
├── utils/               # File and logging helpers
├── tests/               # Unit tests and sample data
├── requirements.txt     # Dependencies to run the pipeline
├── requirements-dev.txt # Test and development tools
└── pyproject.toml       # pytest configuration
```

Still to be added: the ETL stages (`etl/`), the SQL scripts (`scripts/`) and the entry point (`main.py`).

## Running the tests

On Windows (PowerShell):

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements-dev.txt
pytest
```

The tests use mocks, so they need neither network access nor a database.

To see the coverage per file:

```
pytest --cov=connectors --cov=transformations --cov-report=term-missing
```

## Configuration

Settings live in `config/settings.py`. The SQL Server connection reads these environment variables, which only the load stage needs:

| Variable | Purpose |
|---|---|
| `INDICATORS_DB_USER` | SQL Server user |
| `INDICATORS_DB_PASSWORD` | SQL Server password |

The host, database name and driver have defaults in the settings file and can be overridden with environment variables.

## Roadmap

- [x] Connectors with retry logic, pagination and unit tests
- [x] Transformations for indicators and countries, with unit tests
- [ ] Extract: save each source to bronze
- [ ] Transform: bronze to silver
- [ ] Load: silver to SQL Server, with full and incremental modes
- [ ] Pipeline entry point
- [ ] Data quality checks with Great Expectations
- [ ] Second version: Airflow, dbt, cloud database and storage

## License

See the `LICENSE` file.
