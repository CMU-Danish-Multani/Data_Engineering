# Ask the filings

The RAG pipeline uses MongoDB earnings releases as sources, local
`sentence-transformers/all-MiniLM-L6-v2` embeddings, a persistent Chroma index,
PostgreSQL financial/product views, and Groq `openai/gpt-oss-120b` for answers.
Only questions and selected public filing/KPI evidence are sent to Groq.
Database credentials and the full source corpus are never sent to the model.

## Configure and build

From the repository root, install the optional RAG dependencies:

```sh
uv sync --locked --extra rag
```

Add your existing MongoDB Atlas connection and Groq key to the ignored file
`src/stock_db/alembic_migration/.env`:

```dotenv
MONGODB_URI=mongodb+srv://USER:PASSWORD@CLUSTER.mongodb.net/stock_intelligence
GROQ_API_KEY=your_key_here
GROQ_MODEL=openai/gpt-oss-120b
CHROMA_PERSIST_DIRECTORY=data/chroma
```

The default MongoDB database is `stock_intelligence` if the URI has no database
name. Use the same database as `fetch_earnings_releases.py`. Do not put real keys
in `.env.example` or the frontend. Existing environment variables override .env.

Build the index while the local servers are stopped:

```sh
uv run --extra rag python src/scripts/index_rag.py
```

This reads the `earnings_releases` collection. It does not download new releases
or alter MongoDB/PostgreSQL. If that collection is empty, run the existing release
fetcher first. Initial indexing downloads MiniLM; subsequent builds reuse the
ignored `data/model_cache/` directory. The embedding model runs on CPU.

Then start the application:

```sh
python local_launcher.py
```

Open http://127.0.0.1:5173/#ask. Ctrl+C stops both servers. Restart the backend
after changing keys or rebuilding the index. Running `uv sync` without the
`--extra rag` option removes optional RAG packages; keep that extra enabled when
working on this feature.

## Index structure

One Chroma record holds a narrative passage, its 384-dimensional normalized
embedding, SEC accession, company, fiscal year/quarter, period end, filing date,
SEC URL, HTML content hash, chunk index, and model ID. Chroma uses cosine distance.
Tables, script/style content and trailing boilerplate are excluded from HTML.
Chunks preserve exact substrings of whitespace-normalized narrative paragraphs,
using at most 220 word-piece tokens plus model special tokens, with 32-token
within-paragraph overlap. This avoids MiniLM's 256-token truncation limit.

The latest filed release for each company/reporting period is selected. Stable
source/chunk IDs prevent duplicate upserts. A source/configuration digest makes
unchanged reruns skip embedding. A fresh collection is built for changed inputs;
`active.json` is atomically replaced only when all source documents have chunks.
Failure leaves the previous active index available. `--force` rebuilds unchanged
inputs. A file lock prevents concurrent builds on macOS/Linux. Old collections
are intentionally retained for rollback/in-flight readers; no automatic cleanup.
Chroma data is local to each developer and excluded from Git.

Only earnings releases are indexed. Transcripts, 10-K/10-Q narrative sections,
prices, 13F tables and arbitrary uploaded documents are not included. RAG is
limited to the source corpus; indexing does not establish coverage of today's
filings. A release with no usable narrative stops publication for manual review.

## API and answers

- `GET /api/rag/status`: index availability, counts, indexed years/companies and
  whether a Groq key is configured. It does not expose the key or load MiniLM.
- `POST /api/rag/ask`: `{question, ticker?, fiscal_year?, fiscal_quarter?, latest?, top_k?}`.
  Latest defaults to true and means latest indexed period separately for each
  company. Explicit year/quarter filters override it. Set latest=false for a
  historical search. Company filters accept MSFT, AMZN, GOOGL, META, NVDA.

Retrieval uses the same model as indexing, returning up to 6 passages by default
(maximum 8). A provisional cosine-similarity floor of 0.25 excludes weak matches;
this is not a confidence probability and should be tuned on real questions.
No matches produce an insufficient-evidence response without a Groq request.
Questions exceeding the model's input length are rejected rather than truncated.

For retrieved company/period pairs, the backend reads
`final.company_financials_quarterly` and `final.product_kpis_quarterly` using
predefined parameterized queries inside a read-only transaction. No generated
SQL or unrestricted tools are executed. Pure numerical questions for periods
without retrieved narrative may be unanswered; the dashboard remains the direct
source for such queries. Valuation and 13F evidence are not added to this first
RAG version.

Groq receives the question, labeled passages S1…Sn and KPI evidence K1…Kn. Its
answer must include inline evidence IDs. Unknown, missing or inconsistent
citation IDs are rejected. This checks reference integrity, not whether every
statement is semantically entailed: users should inspect the displayed evidence.
Source text is treated as untrusted data in the prompt. The UI renders all text
as React text, never injected HTML, and source URLs come from SEC metadata.

The response includes `answer`, `sources`, `kpis` and `status` (`answered` or
`insufficient_evidence`). Missing index/key/model errors return actionable 503
messages; invalid input returns 422. Model and Chroma loading are lazy and locked,
so dashboard startup does not require RAG dependencies or credentials. First
question is slower because it loads MiniLM into memory.

## Validation

```sh
uv run --extra rag python -m unittest discover -s tests
cd frontend
npm run build
```

Tests cover chunk boundaries/overlap, HTML exclusions, corpus change detection,
filter semantics, citation validation, input validation, missing setup and CORS.
Before the presentation, index the real corpus and review questions with known
answer passages (AI demand, cloud capacity, CapEx outlook, and unsupported dates),
including each company. Actual MongoDB ingestion and live Groq generation require
your credentials and are separate from local fixture-based retrieval checks.
