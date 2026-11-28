# AI-Powered Restaurant Recommendation System

Zomato-inspired service that filters a real restaurant dataset by user preferences, then uses an LLM to rank options and explain why they fit.

## Documentation

| Doc | Purpose |
|---|---|
| [Docs/problemStatement.md](Docs/problemStatement.md) | Project goals and workflow |
| [Docs/architecture.md](Docs/architecture.md) | System design and layers |
| [Docs/implementation-plan.md](Docs/implementation-plan.md) | Phase-wise build plan |
| [Docs/edge-case.md](Docs/edge-case.md) | Edge cases and failure handling |
| [Docs/deployment-plan.md](Docs/deployment-plan.md) | Vercel + Railway free deploy guide |

## Requirements

- Python 3.11+
- Node.js 20+ (for the Vite React UI under `web/`)
- (Phase 3+) An LLM API key if `LLM_ENABLED=true`

## Quick start

```bash
# From the repository root
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
# source .venv/bin/activate

pip install -e ".[dev]"
copy .env.example .env   # Windows
# cp .env.example .env   # macOS / Linux

# Smoke-check: loads config only (no dataset download, no LLM call)
python -m app.main
# or: zomato-rec
```

Expected output includes a JSON snapshot of public settings and Phase 2 pointers.

## Configuration

Priority (highest wins): process env → `.env` → `config/defaults.yaml` → code defaults.

| Variable | Meaning |
|---|---|
| `HF_DATASET_ID` | Hugging Face dataset id |
| `DATASET_CACHE_DIR` | Local dataset cache path |
| `MAX_CANDIDATES` | Max restaurants sent to the LLM |
| `DEFAULT_TOP_K` | Results shown to the user |
| `BUDGET_LOW_MAX` / `BUDGET_MEDIUM_MAX` | `cost_for_two` band cutoffs |
| `LLM_ENABLED` | `true` to use Groq ranking |
| `LLM_PROVIDER` | `groq` |
| `LLM_MODEL` | e.g. `openai/gpt-oss-20b` |
| `LLM_API_KEY` / `GROQ_API_KEY` | Groq API key |
| `PROMPT_VERSION` | Template set under `prompts/` |
| `CORS_ORIGINS` | Comma-separated browser origins (Vercel + local Vite) |
| `SERVE_SPA` | `false` on Railway when Vercel hosts the UI |
| `VITE_API_BASE_URL` | Frontend only — Railway API origin (see `web/.env.example`) |

Secrets belong in `.env` only — never commit them. Split deploy: [Docs/deployment-plan.md](Docs/deployment-plan.md).

## Project layout

```
Zomato/
├── Docs/                 # Product & engineering docs
├── config/defaults.yaml  # Non-secret defaults
├── data/                 # Cache; restaurants.jsonl kept for Railway deploys
├── prompts/v1/           # Versioned LLM prompt templates
├── web/                  # Vite + React + TypeScript SPA
├── src/
│   ├── app/              # Entrypoints, settings, FastAPI
│   ├── domain/           # Models
│   ├── data/             # Loader / preprocess / repository
│   ├── integration/      # Prompt builder
│   ├── ai/               # Groq client + parser + assembler
│   └── services/         # Recommendation orchestration
└── tests/
```

## Tests

```bash
pytest
```

Phase 0 covers config loading without an API key.

## Phase 1 — data layer

Load/preprocess the Hugging Face Zomato dataset and run hard filters:

```bash
# Uses data/cache/zomato.csv if present; otherwise downloads from Hugging Face
# Later runs reuse processed JSONL (data/cache/restaurants.jsonl)
python -m app.inspect_data

# Custom filter sample
python -m app.inspect_data --location Banashankari --cuisine Italian --budget medium --min-rating 4.0

# Rebuild processed cache (and re-download CSV if missing)
python -m app.inspect_data --force-refresh
```

The raw CSV is large (~547MB). You can place `zomato.csv` manually at `data/cache/zomato.csv` (same schema as [the HF dataset](https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation)). Truncated downloads are parsed up to the last complete row.

Budget mapping is documented in [config/budget.md](config/budget.md).

## Phase 2 — preferences → candidates (no LLM)

Hard-filter shortlist only (`LLM_ENABLED=false` path still available):

```bash
python -m app.candidates --location Banashankari --cuisine Italian --budget medium --min-rating 4.0
```

`POST /api/candidates` returns dataset facts without AI explanations.

## Phase 3 — Groq ranking + explanations

Filter first, send at most `MAX_CANDIDATES` to Groq, parse JSON ranks/explanations,
and join explanations onto dataset name/cuisine/rating/cost. On LLM failure or
malformed JSON (after one retry), falls back to rating-sorted results.

### Enable Groq

```bash
# in .env
LLM_ENABLED=true
LLM_PROVIDER=groq
LLM_MODEL=openai/gpt-oss-20b
LLM_API_KEY=gsk_...   # or GROQ_API_KEY=...
```

### CLI

```bash
python -m app.recommend --location Banashankari --cuisine Italian --budget medium --min-rating 4.0 --additional-preferences "family-friendly"
# or: zomato-recommend
```

### API

| Endpoint | Purpose |
|---|---|
| `GET /` | Web UI |
| `GET /health` | Liveness + Groq/config info |
| `POST /api/candidates` | Hard-filter shortlist only |
| `POST /api/recommend` | Filter → Groq rank/explain (or fallback) |

Response `mode` is `ai`, `fallback`, or `empty`.

## Phase 4 — Vite React web UI

Component-based dark UI under `web/` (Vite + React + TypeScript). FastAPI stays the
API (`/health`, `/api/meta`, `/api/recommend`). Dev uses a Vite proxy; production
serves `web/dist` from uvicorn.

### Development (two terminals)

```bash
# Terminal 1 — API
uvicorn app.api:app --reload --app-dir src --host 127.0.0.1 --port 8000

# Terminal 2 — UI (proxies /api and /health to :8000)
cd web
npm install
npm run dev
```

Open [http://127.0.0.1:5173/](http://127.0.0.1:5173/).

### Production-style (API serves the built SPA)

```bash
cd web
npm install
npm run build
cd ..
uvicorn app.api:app --app-dir src --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/).

## Implementation status

| Phase | Status |
|---|---|
| 0 — Project foundation | Done |
| 1 — Data layer | Done |
| 2 — Preferences → candidates | Done |
| 3 — LLM engine (Groq) | Done |
| 4 — UI polish | Done |
| 5 — Hardening | Next |

See [Docs/implementation-plan.md](Docs/implementation-plan.md) for details.
