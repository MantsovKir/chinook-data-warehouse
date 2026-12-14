# Technical notes

## Data flow

Operational Chinook tables in PostgreSQL staging → Python enrichment tables → SQL warehouse → analytical SQL and Python notebook.

The database can run on a PostgreSQL host such as Supabase. The warehouse SQL is PostgreSQL-specific; dbt is not used in this repository.

## Warehouse grains

| Table | Grain and purpose |
|---|---|
| `dwh.dim_customer` | One customer with standardized names and an email domain. |
| `dwh.dim_track` | One track enriched with album, artist, genre, media type, and duration. |
| `dwh.dim_employee` | One employee enriched with department budget and hierarchy attributes. |
| `dwh.dim_playlist` | One playlist-track relationship; this is a bridge despite the dimension name. |
| `dwh.dim_currency` | A requested invoice date and currency pair with its exchange rate. |
| `dwh.fact_invoice` | One invoice, with USD and converted ILS amounts. |
| `dwh.fact_invoice_line` | One invoice line, with quantity, line amount, and converted ILS amount. |

Do not sum invoice totals after joining invoices to multiple invoice lines: this repeats invoice revenue. Use line amounts for track- or genre-level sales. Playlist joins can also duplicate tracks across playlists.

## Reproduce the project

### Restore the saved staging data

Follow the commands in [Run locally](../README.md#run-locally), using a new dedicated database. The [snapshot](../data/chinook_stg.sql) includes the project-specific employee `departmentid` and both Python enrichment tables, so rerunning the loaders is optional.

The dump was exported from PostgreSQL 17.11 using pg_dump 18.0. Restore it with PostgreSQL 18 `psql`; it contains `COPY FROM stdin` data and psql commands such as `\restrict`, so do not run it as an ordinary query in a database editor. Local restore, warehouse creation, and the analytical SQL were successfully run by the project owner on PostgreSQL 18 on 14 December 2026.

On macOS with the PostgreSQL installer, client tools may be in `/Library/PostgreSQL/18/bin`. Use the full path to each command if that directory is not on PATH.

Expected staging row counts:

| Table | Rows |
|---|---:|
| `stg.customer` | 657 |
| `stg.invoice` | 3,811 |
| `stg.invoiceline` | 13,463 |
| `stg.currency_rates` | 1,592 |
| `stg.department_budget` | 3 |

### Run the Python notebook

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r python_part/requirements.txt ipykernel
cp -n python_part/.env.example python_part/.env
```

Set `DB_HOST=localhost`, `DB_PORT=5432`, `DB_NAME=chinook_portfolio_test`, `DB_USER=postgres`, and your local password in `python_part/.env`. Keep credentials out of Git.

Start Jupyter from the notebook directory so the relative import path resolves:

```bash
cd python_part/notebooks
python -m jupyter notebook chinook_python_analysis.ipynb
```

For VS Code, select the repository's `.venv` kernel and ensure the notebook working directory is `python_part/notebooks/`. On 14 December 2026, the project owner ran all notebook code cells successfully against the restored local PostgreSQL 18 database and pushed the refreshed outputs. All 17 code cells have execution counts, including the recommendation preview, with no saved error outputs.

### Optionally refresh enrichment data

The small department input files are included under `python_part/data/raw/`. From `python_part/`, with the environment activated and database variables configured:

```bash
python python/load_department_budget.py
python python/load_currency_rates.py
```

The exchange-rate script needs `stg.invoice` first and requires network access. These loaders replace their staging targets; skip them to retain the snapshot's enrichment values. After refreshing enrichment data, rebuild the warehouse with `sql_part/01_create_dwh_schema.sql`.

The warehouse script drops and recreates its DWH tables. Use a dedicated project database.

## Exchange-rate interpretation

The loader records both `requested_date` and `api_rate_date`. The API may return an earlier available rate for non-trading days. The warehouse joins using the requested invoice date. Requests that fail are logged and skipped, so check rate coverage and null ILS amounts before interpreting converted totals.

## Analysis notes

- The country-ranking view is named `dwh.v_country_sales_rankings` in the SQL.
- Track sales buckets in the SQL count invoice-line occurrences, not summed quantities.
- Yearly growth uses `LAG`, which compares the previous available row; it is only a consecutive-year comparison when years have no gaps.
- The saved duration/revenue calculation reports correlation near 0.15. It groups by track name and duration, so it is not guaranteed to represent unique track IDs, and it does not establish causation.
- The recommendation section is an exploratory rule-based prototype, not a trained or evaluated recommendation model. No recommendation accuracy or commercial uplift is claimed.
- Spending segments use fixed total-spend thresholds. They do not model recency, frequency, margin, or future value.

## Recommendation checks

The recommendation cell uses invoice-line revenue for both customer genre preferences and track rankings. Reference joins require unique invoice and track keys, and missing reference data stops the calculation. Recommendations exclude purchased tracks and return at most three tracks per selected genre, with deterministic tie ordering.

Run the regression checks from the repository root after installing the Python dependencies:

```bash
python -m unittest discover -s python_part/tests -v
```

These checks use controlled purchase data and execute the recommendation cell from the notebook. On 14 December 2026, the project owner reran all notebook code cells against both the source warehouse and the restored local database. The saved notebook contains outputs for every code cell, including the recommendation preview, with no error outputs.

## Additional query output

The original SQL-result screenshots remain available as supporting material in [the screenshots folder](../screenshots). The main README uses charts and links to executable source instead of embedding database editor captures.
