# Stock Intelligence frontend

React + TypeScript + Vite, following the team's GitHub Pages prototype's fonts,
colors, layout, navigation and chart style. All four dashboards fetch the FastAPI
backend; there is no bundled financial snapshot. Ask the filings connects to the RAG API; configure and index the corpus first
using `src/stock_db/backend/rag/README.md`.

## Run the local demo

Install Node.js 22 or newer and npm. Run the backend from the repository root:

```sh
.venv/bin/python -m uvicorn main:app --app-dir src --reload
```

In a second terminal:

```sh
cd frontend
npm ci
npm run dev
```

Open http://127.0.0.1:5173. The Vite development server proxies `/api` to
http://127.0.0.1:8000. Database credentials stay exclusively in the backend;
no frontend environment file or credentials are needed.

## Pages

- Overview: fiscal-year filter, four summary cards, KPI comparison and ten-KPI table.
- Company: company/year selectors, annual cards, annual/quarterly trends and valuation history.
- Products: company tabs, latest available metrics, coverage counts, missing-data gaps and SEC source links.
- Fund activity: report-date/security filters, comparison counts, stacked bars and paginated manager rankings.
- Ask the filings: company/period filters, cited answers, source passages and PostgreSQL KPI evidence.

Use hash URLs such as `/#company/MSFT` and `/#products/META` for direct links.
Dollar values are formatted in billions, percentages in percentage points, and
missing values remain unavailable. Annual company charts use backend aggregates.
Each product card labels its own latest available fiscal period. Fund activity
retains the backend's distinction between one-sided disclosures and actual
increases/decreases among comparable managers.

Loading and error states include a retry action. Fund queries can take several
seconds while the backend reconciles filings. Charts support keyboard focus,
negative values and explicit missing-data gaps. Wide tables/charts scroll on
small screens.

## Build

```sh
npm run build
npm run preview
```

Build performs strict TypeScript checking and writes `dist/`. Preview also proxies
requests to the local backend. Deployment outside this local setup needs an API
reverse proxy; GitHub Pages alone cannot run the Python backend.
