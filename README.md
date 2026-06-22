# PipelineIQ

**Intelligent Data Quality & Pipeline Monitoring Platform**

PipelineIQ watches a data pipeline the way an SRE watches a production service: it validates incoming datasets, auto-cleans what can be safely fixed, flags duplicates and schema drift, scores overall quality across six dimensions, detects statistical anomalies, and generates plain-English root-cause analysis — all before bad data reaches the systems (dashboards, ML models, AI assistants) that depend on it.

Built as a learning project applying advanced Python concepts (generators, decorators, async/await, context managers) to a real enterprise problem: most AI projects fail not because of the model, but because of the data underneath it.

---

## Quickstart (Docker)

The fastest way to run the whole stack — PostgreSQL, FastAPI backend, and the React dashboard — is with Docker Compose. No local Python or Node setup required.

```bash
git clone https://github.com/<your-username>/PipelineIQ.git
cd PipelineIQ
docker compose up --build
```

Once all three services report healthy (the first build takes a few minutes):

| Service | URL |
|---|---|
| Dashboard | http://localhost:5173 |
| API | http://localhost:8000 |
| API docs (Swagger) | http://localhost:8000/docs |

Upload a CSV, Excel, JSON, or Parquet file from the Upload page and watch it move through the full pipeline.

```bash
# Stop everything
docker compose down

# Stop and remove volumes (full reset)
docker compose down -v
```

**Configuration:** Copy `.env.example` to `.env` to override defaults. `docker-compose.yml` ships with working dev defaults so this step is optional.

**AI Insights** run in mock mode by default (`AI_MOCK_MODE=true`) — deterministic, rule-based insights from real pipeline data, no OpenAI API key required. See `backend/app/services/ai_engine.py` for the swap-in point.

---

## Running without Docker

**Backend** (defaults to SQLite — zero setup):

```bash
cd backend
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev
```

The Vite dev server automatically proxies `/api` to `http://localhost:8000`.

**Tests:**

```bash
cd backend
pytest tests/ -v
```

---

## Architecture

```
Upload → Validate → Clean → Detect Duplicates → Track Schema Drift
       → Score Quality → Detect Anomalies → Generate AI Insights → Alert
```

| Layer | Tech |
|---|---|
| Frontend | React 19, TypeScript, Tailwind CSS v4, Recharts |
| Backend | FastAPI, async SQLAlchemy 2.0 |
| Database | PostgreSQL (Docker) / SQLite (local dev) |
| Data processing | pandas, rapidfuzz, scikit-learn (Isolation Forest) |
| AI Insights | Rule-based mock engine, swappable for OpenAI API |

---

## What each module does

**Validation** checks missing values, type mismatches, out-of-range values, malformed patterns (e.g. email format), and cross-column business rules (e.g. order date <= delivery date). Uses a Python **generator** to stream issues row-by-row — memory stays flat regardless of file size.

**Cleaning** auto-fixes what is safe to fix: missing values via mean/median/mode (chosen per-column based on distribution skew), whitespace cleanup, canonical spelling standardization ("USA"/"U.S.A" → "United States"), and outlier capping via IQR. Never silently drops rows. Logs every change for full audit transparency.

**Duplicate Detection** runs exact matching and fuzzy matching via `rapidfuzz`, catching near-duplicate entities like "Jhalak Yadav" vs "Jhalak Yadaw" at configurable similarity thresholds — with an explicit guard against a real false-positive bug where sequential IDs ("person1@x.com" vs "person2@x.com") were scoring as duplicates under naive character-similarity metrics.

**Schema Drift Detection** compares a dataset's current column structure to its last known snapshot, flagging added/removed columns and type changes — the "customer_id silently changed from INT to STRING" scenario that breaks production pipelines.

**Quality Scoring** combines six weighted dimensions (completeness, consistency, accuracy, uniqueness, validity, timeliness) into a single 0–100 score that drives pipeline health status and alert thresholds.

**Anomaly Detection** combines two strategies: statistical deviation from recent pipeline history (for quality score and runtime) and Isolation Forest for in-dataset multivariate outliers — rows that only look suspicious when several numeric fields are considered together.

**AI Insights** generates an executive summary, root-cause analysis, and suggested fixes from actual pipeline data. Fully functional in mock mode, with a documented swap-in point for a live LLM call.

**Resilience** is built in via **decorators**: `@with_retry` wraps failure-prone stages with exponential backoff, `@track_stage` times and logs every stage. Database sessions use an **async context manager** that guarantees commit-on-success and rollback-on-failure even if an exception fires mid-pipeline.

---

## Testing

38 unit tests covering validation, cleaning, duplicate detection, quality scoring, anomaly detection, and the retry/resilience decorators. Includes regression tests for two bugs caught during development:

1. **False-positive fuzzy duplicates** — sequential IDs like "Person 1"/"Person 2" and "person1@x.com"/"person2@x.com" were scoring above the similarity threshold despite being different entities. Fixed with a numeric-ID boundary guard.

2. **Timezone-naive datetime bug** — `pd.Timestamp.utcnow()` produces a timezone-aware datetime; PostgreSQL's `TIMESTAMP WITHOUT TIME ZONE` columns reject it. SQLite silently accepted the mismatch. Caught by testing against a real Postgres instance before shipping Docker support.

---

## Project structure

```
PipelineIQ/
├── backend/
│   ├── app/
│   │   ├── api/              # FastAPI route handlers
│   │   ├── core/             # Config (pydantic-settings)
│   │   ├── database/         # Async session + DB init
│   │   ├── models/           # SQLAlchemy ORM + Pydantic schemas
│   │   ├── services/         # Pipeline modules (validator, cleaner, etc.)
│   │   └── utils/            # Decorators (@with_retry, @track_stage)
│   └── tests/                # 38 unit + regression tests
├── frontend/
│   └── src/
│       ├── components/       # StatusBadge, PipelineTrail, Card, etc.
│       ├── pages/            # Overview, Upload, Quality, Monitoring, Insights
│       ├── lib/              # Axios API client
│       └── types/            # TypeScript types matching backend schemas
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Author

Built by [Jhalak Yadav](https://www.linkedin.com/in/jhalak-yadav/) as part of a structured LLM/AI engineering learning path. Module 1 (advanced Python: generators, decorators, async/await, context managers, APIs, Git) applied directly to a real enterprise problem.
