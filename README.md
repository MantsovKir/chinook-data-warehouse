# Chinook Sales & Customer Analytics

PostgreSQL analytical warehouse built on the Chinook music-store dataset, with SQL and Python analysis of sales, customer spending, and catalog performance.

Python loads department budgets and historical USD-to-ILS exchange rates. SQL builds invoice and invoice-line facts with supporting dimensions; a notebook uses these tables for analysis and charts.

**Tools:** PostgreSQL, Python, Pandas, SQLAlchemy, Requests, Matplotlib, and Seaborn.

## Dataset

The source was supplied as a ready-made educational Chinook database. This version contains 657 customers and invoices dated 2018–2022. The project adds warehouse transformations, enrichment, and analysis; it does not generate the source customers or purchases.

## Questions explored

- Which countries and customers generate the most revenue?
- How does monthly revenue vary across years?
- How do customer counts and revenue differ across spending segments?
- Which tracks have few or no recorded sales?

## Selected results

### Customer spending segments

The saved notebook groups 657 purchasing customers by total spending in USD: Low (up to $10), Medium (over $10 to $20), High (over $20 to $30), and VIP (over $30). The VIP group contains **164 customers, about 25% of purchasers, and accounts for about 44% of recorded revenue**.

These are descriptive spending bands, not a predictive customer-lifetime-value model. They provide a starting point for comparing customer groups and exploring retention or recommendation ideas.

![Customer counts and revenue by spending segment](screenshots/python_analysis_06_customer_segmentation.png)

### Monthly revenue

Across **60 months (January 2018–December 2022)**, recorded revenue totals **$13,856.37**. The highest-revenue month is **October 2021: $336.75 from 83 invoices**; the lowest is **December 2022: $162.39 from 41 invoices**.

Monthly revenue ranges from **$162.39 to $336.75**. The notebook charts revenue in both USD and ILS.

![Monthly revenue by year in USD and ILS](screenshots/python_analysis_03_monthly_revenue_trends.png)

## Explore the work

| Artifact | What to inspect |
|---|---|
| [Warehouse SQL](sql_part/01_create_dwh_schema.sql) | Invoice and invoice-line facts, enriched dimensions, currency conversion, and indexes. |
| [Analytical SQL](sql_part/02_analysis_queries.sql) | Country rankings, track sales distribution, customer behavior, and yearly growth using CTEs and window functions. |
| [Python notebook](python_part/notebooks/chinook_python_analysis.ipynb) | Catalog exploration, customer spending, monthly revenue, correlation analysis, and a recommendation prototype. |
| [ETL scripts](python_part/python) | Department budget preparation and exchange-rate API integration. |
| [Technical notes](docs/TECHNICAL_NOTES.md) | Data grains, setup requirements, and interpretation limits. |

## Warehouse structure

The warehouse separates invoice-level revenue from invoice-line sales. Customer, track, employee, and currency tables provide analytical attributes; a playlist-track table represents the many-to-many relationship between tracks and playlists.

![Warehouse entity relationship diagram](screenshots/erd_diagram.png)

## Run locally

The included [staging snapshot](data/chinook_stg.sql) contains all 13 staging tables, including department budgets and historical exchange rates. No Supabase account or API request is needed for the SQL workflow.

With a running PostgreSQL server and PostgreSQL 18 client tools on your PATH, run from the repository root:

```bash
createdb -h localhost -p 5432 -U postgres chinook_portfolio_test
psql -X -h localhost -p 5432 -U postgres -d chinook_portfolio_test -v ON_ERROR_STOP=1 --single-transaction -f data/chinook_stg.sql
psql -X -h localhost -p 5432 -U postgres -d chinook_portfolio_test -v ON_ERROR_STOP=1 --single-transaction -f sql_part/01_create_dwh_schema.sql
psql -X -h localhost -p 5432 -U postgres -d chinook_portfolio_test -v ON_ERROR_STOP=1 -P pager=off -f sql_part/02_analysis_queries.sql
```

Use a new, dedicated database: the snapshot creates `stg`, and the warehouse script recreates its DWH tables. For Python setup and validation details, see [Technical notes](docs/TECHNICAL_NOTES.md#reproduce-the-project).

## Scope and limitations

This is a learning and portfolio dataset, not a live commercial system. The repository includes transformations, analysis, and saved outputs; a staging snapshot is included to rebuild the warehouse in your own PostgreSQL database. Historical findings describe the project dataset and should not be treated as conclusions about the wider music market.

**Contact:** [Kyrylo Mantsov on LinkedIn](https://www.linkedin.com/in/kyrylo-mantsov-259ba4168)
