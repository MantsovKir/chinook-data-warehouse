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

## Reproduction prerequisites

The source staging database is not included. Before running the project, provide the required `stg` tables and columns referenced by [the warehouse script](../sql_part/01_create_dwh_schema.sql), including the project-specific `departmentid` on employees.

The small department input files are included under `python_part/data/raw/`. Configure the variables described in `python_part/.env.example`; keep the real credentials out of Git.

From `python_part/`:

```bash
python -m pip install -r requirements.txt
cp -n .env.example .env
# Set local database credentials in .env before running:
python python/load_department_budget.py
python python/load_currency_rates.py
```

The exchange-rate script needs `stg.invoice` first. Once both enrichment tables exist, run the warehouse SQL and then the analytical SQL against the configured database. The warehouse script drops and recreates its DWH tables; the Python loaders replace their staging targets. Use a project database, not a database containing unrelated work.

Open the analysis notebook from `python_part/notebooks/`, because its import path is based on the notebook working directory.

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

These checks use controlled purchase data and execute the recommendation cell from the notebook. On 14 December 2026, the project owner reran all notebook code cells against the source warehouse. The saved notebook contains outputs for every code cell, including the recommendation preview, with no error outputs.

## Additional query output

The original SQL-result screenshots remain available as supporting material in [the screenshots folder](../screenshots). The main README uses charts and links to executable source instead of embedding database editor captures.
