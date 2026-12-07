# Stock Intelligence backend

FastAPI entry point: `src/main.py`. Routers live in `routes/`; each request uses
one read-only PostgreSQL transaction. Lifespan creates the shared connection
pool and disposes it on shutdown. No ingestion or MongoDB access occurs during
dashboard requests. See `rag/README.md` for optional RAG setup and endpoints.

## Local demo

From the repository root:

```sh
uv sync --locked
uv run alembic -c src/stock_db/alembic_migration/alembic.ini upgrade head
uv run uvicorn main:app --app-dir src --reload --host 127.0.0.1 --port 8000
```

Use the existing `DATABASE_URL` in `src/stock_db/alembic_migration/.env` or the
shell environment. No new secrets are required. The migration adds four views
to the existing populated database. Historical migrations assume an existing
`public.quarterly_revenue` table and `dev` schema; this is not an empty-database
bootstrap. Never run a downgrade against the shared database casually.

API documentation: http://127.0.0.1:8000/docs
OpenAPI schema: http://127.0.0.1:8000/openapi.json

The future Vite frontend can call this API from `http://localhost:5173` or
`http://127.0.0.1:5173`. This is a local read-only demo API without authentication.
Database failures return a generic 503 without exposing connection details.

## Routes and page mapping

| Route | Purpose |
| --- | --- |
| `GET /api/health` | Process liveness, no database query |
| `GET /api/ready` | Database connectivity and required serving views |
| `GET /api/metadata` | Fiscal years, 13F date pairs, securities, units and caveats |
| `GET /api/companies` | Five companies and fiscal calendar metadata |
| `GET /api/overview?fiscal_year=2025` | Annual comparison rows with all ten KPIs |
| `GET /api/companies/MSFT/financials?period=quarterly&start_year=2019&end_year=2025` | Company trend; period also accepts annual |
| `GET /api/companies/MSFT/valuations?period=annual` | Valuation table; period also accepts quarterly |
| `GET /api/companies/MSFT/products` | Product series, growth, missing-value notes and SEC links |
| `GET /api/funds/summary` | All six securities for latest available comparison date |
| `GET /api/funds/changes?security=NVDA&activity=increased&sort=largest_increase&limit=10` | Manager rankings |

Financial, valuation and product routes accept `start_year` and `end_year`
(default FY2019 to FY2025). Overview defaults to FY2025, matching the reference.
Available filters come from metadata. An unsupported company/security returns
404; invalid filters return 422; a valid filter without data returns an empty
list. Securities include GOOGL and GOOG separately.

Both fund routes accept `report_date=YYYY-MM-DD`. Changes support `activity`:
`all`, `increased`, `decreased`, `unchanged`, `current_only`, `prior_only`, `invalid`.
Sorts: `largest_increase`, `largest_decrease`, `manager`. Pagination uses `limit`
(1 to 100) and `offset` (zero or greater); response includes `items`, `total`,
`limit`, `offset`. Stable ties use manager CIK. Filing accessions are retained.
For the two ranking panels request increased/descending and decreased/ascending.

## Frontend contract

Amounts are unrounded USD JSON numbers, percentages are percentage points
(e.g. 39 means 39%), ratios are multiples and dates are ISO strings. Display
rounding and billions conversion belong in the frontend. Financial arithmetic
is performed by PostgreSQL before serialization. Missing values remain null.

The Overview rows include prior-year CapEx totals so its four-cloud-buyer card
can sum MSFT, AMZN, GOOGL and META and compare their aggregate CapEx with the
prior year. Do not treat an incomplete set as a full total. NVIDIA revenue,
highest operating margin, and lowest positive P/E come from the same rows.
The same endpoint supplies the Company's ten annual summary cards.

Product series include each quarter, even when its value is null. Select the
latest non-null observation separately for each card, displaying its actual
fiscal period. Growth cards use `yoy_growth_pct`, except Azure, whose `value`
is already a growth percentage. Preserve each row's unit; Meta revenue per
person is USD, not a percentage. Coverage is the count of non-null observations
within the selected period. Never replace unavailable quarters with zeros.

Annual revenue uses the annual filing amount retained in revenue source facts.
Annual CapEx, income and cash flows require all four non-null quarters; annual
ratios use annual totals, not averages of quarterly ratios. Existing valuations
retain their original TTM definitions. FY labels do not imply matching calendar
periods between companies.

13F summaries count only comparable managers for increase/decrease percentages;
handle a zero denominator. `current_only` and `prior_only` describe one-sided
disclosures, not verified new purchases or exits. Do not hardcode the prototype's
manager warning names as verified anomalies.

## Validation

```sh
uv run python -m unittest discover -s tests
uv run alembic -c src/stock_db/alembic_migration/alembic.ini heads
```

The new migration is `d8a41f6c920b`, following `9c4b2f61e8a7`. Its downgrade
removes only its four views, in dependency order.
