# Deployment Plan — Vercel (Frontend) + Railway (Backend)

Free-tier plan to ship the Zomato Recommender as two services:

| Service | Host | What it runs |
|---|---|---|
| Frontend | **Vercel** | Vite + React SPA (`web/`) |
| Backend | **Railway** | FastAPI + dataset + Groq ranking (`src/`) |

Related: [architecture.md](./architecture.md), [implementation-plan.md](./implementation-plan.md), root [README.md](../README.md).

---

## 1. Target architecture

```
Browser
   │
   │  https://<app>.vercel.app
   ▼
┌──────────────────────┐
│  Vercel (static SPA) │  web/dist assets
└──────────┬───────────┘
           │  HTTPS fetch
           │  /health, /api/meta, /api/recommend
           ▼
┌──────────────────────┐
│  Railway (FastAPI)   │  uvicorn app.api:app
│  + data/cache        │  Groq API (outbound)
└──────────────────────┘
```

**Important:** Local Vite **proxy** (`/api` → `:8000`) does **not** exist on Vercel. The SPA must call the Railway base URL explicitly (via `VITE_API_BASE_URL`).

---

## 2. Prerequisites

- GitHub (or GitLab/Bitbucket) repo with this project pushed
- [Vercel](https://vercel.com) account (Hobby / free)
- [Railway](https://railway.app) account (free trial / Hobby credits — confirm current free allowance)
- Groq API key (if `LLM_ENABLED=true`)
- Node 20+ locally (to verify `web` build)
- Python 3.11+ locally (optional smoke tests)

### Free-tier caveats (read before deploying)

1. **Railway** free/hobby credits are limited; services may sleep or stop when credits run out.
2. **Dataset size** — raw `zomato.csv` is large (~547MB). Prefer deploying with a **prebuilt** `data/cache/restaurants.jsonl` (processed catalog) so cold starts do not download/rebuild the full HF dataset on every deploy.
3. **Secrets** — never put `LLM_API_KEY` / `GROQ_API_KEY` in the Vite app or Vercel public env without the `VITE_` prefix discipline; keys belong **only** on Railway.
4. **CORS** — Railway must allow the Vercel origin(s).

---

## 3. Code changes required before first deploy

Complete these in the repo (checklist for implementation; not optional for a working split deploy).

### 3.1 Backend — CORS for Vercel

Today [`src/app/api.py`](../src/app/api.py) only allows `localhost:5173`. Extend to env-driven origins, e.g.:

| Variable | Example |
|---|---|
| `CORS_ORIGINS` | `https://your-app.vercel.app,http://localhost:5173` |

Parse as a comma-separated list and pass into `CORSMiddleware.allow_origins`. Keep local origins for development.

### 3.2 Frontend — API base URL

Add a small client helper so all fetches use:

```text
${import.meta.env.VITE_API_BASE_URL}/health
${import.meta.env.VITE_API_BASE_URL}/api/meta
${import.meta.env.VITE_API_BASE_URL}/api/recommend
```

| Variable | Local | Production |
|---|---|---|
| `VITE_API_BASE_URL` | empty (use Vite proxy) **or** `http://127.0.0.1:8000` | `https://<railway-service>.up.railway.app` |

- No trailing slash.
- Document in [`web/.env.example`](../web/) (create if missing).

### 3.3 Backend — production start command

Railway should run (from repo root):

```bash
pip install -e .
uvicorn app.api:app --host 0.0.0.0 --port $PORT --app-dir src
```

Railway injects `PORT`. Do **not** hard-code `8000` in production.

### 3.4 Optional — stop serving `web/dist` from FastAPI in split mode

In split deploy, Vercel owns the UI. FastAPI can keep serving `web/dist` if present (harmless) or skip mounting UI when `SERVE_SPA=false`. Prefer an env flag so Railway does not need a Node build.

### 3.5 Dataset strategy for Railway

**Recommended for free tier:**

1. Locally run once: `python -m app.inspect_data` (or existing load path) to produce `data/cache/restaurants.jsonl`.
2. Commit a **trimmed** processed cache if license/size allows, **or** upload it as a Railway volume / build artifact.
3. Set `DATASET_CACHE_DIR=data/cache` so the app loads JSONL without re-downloading HF on every boot.

If you must download from Hugging Face at runtime:

- First boot will be slow and may exceed free memory/disk.
- Ensure Railway has enough disk; set a persistent volume on `data/cache` if available on your plan.

---

## 4. Railway — backend deploy

### 4.1 Create service

1. Log in to Railway → **New Project** → **Deploy from GitHub repo**.
2. Select this repository.
3. Add a service rooted at the **repo root** (not `web/`).

### 4.2 Build & start

**Builder:** Nixpacks or Dockerfile (Nixpacks is fine for Python).

Suggested settings:

| Setting | Value |
|---|---|
| Root directory | `/` (repo root) |
| Build command | `pip install -e .` |
| Start command | `uvicorn app.api:app --host 0.0.0.0 --port $PORT --app-dir src` |
| Watch paths | `src/**`, `prompts/**`, `config/**`, `pyproject.toml` |

Optional `Dockerfile` (if Nixpacks fails):

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY prompts ./prompts
COPY config ./config
COPY data/cache ./data/cache
RUN pip install --no-cache-dir -e .
ENV PYTHONUNBUFFERED=1
CMD uvicorn app.api:app --host 0.0.0.0 --port $PORT --app-dir src
```

### 4.3 Environment variables (Railway)

Set in Railway → Variables (mirror [`.env.example`](../.env.example)):

| Variable | Production value |
|---|---|
| `LLM_ENABLED` | `true` (or `false` for rating-only fallback) |
| `LLM_PROVIDER` | `groq` |
| `LLM_MODEL` | `openai/gpt-oss-20b` (or your chosen Groq model) |
| `LLM_API_KEY` | *(secret — Groq key)* |
| `CORS_ORIGINS` | `https://<your-vercel-domain>` (+ preview URLs if needed) |
| `DATASET_CACHE_DIR` | `data/cache` |
| `MAX_CANDIDATES` | `20` |
| `DEFAULT_TOP_K` | `5` |
| `BUDGET_LOW_MAX` | `300` |
| `BUDGET_MEDIUM_MAX` | `500` |
| `PROMPT_VERSION` | `v1` |
| `SERVE_SPA` | `false` *(if implemented)* |

Generate a **public HTTPS domain** for the service (Railway Settings → Networking → Generate domain). Example:

```text
https://zomato-api-production.up.railway.app
```

### 4.4 Backend smoke checks

```bash
curl https://<railway-host>/health
curl https://<railway-host>/api/meta
```

Expect JSON with `status: ok` and a `locations` list. Then test recommend:

```bash
curl -X POST https://<railway-host>/api/recommend \
  -H "Content-Type: application/json" \
  -d "{\"location\":\"Banashankari\",\"budget\":\"medium\",\"min_rating\":4.0,\"cuisine\":\"Italian\"}"
```

---

## 5. Vercel — frontend deploy

### 5.1 Create project

1. Log in to Vercel → **Add New Project** → import the same GitHub repo.
2. Configure:

| Setting | Value |
|---|---|
| Root Directory | `web` |
| Framework Preset | Vite |
| Build Command | `npm run build` |
| Output Directory | `dist` |
| Install Command | `npm install` |

### 5.2 Environment variables (Vercel)

| Variable | Environment | Value |
|---|---|---|
| `VITE_API_BASE_URL` | Production | `https://<railway-host>` (no trailing slash) |
| `VITE_API_BASE_URL` | Preview | same Railway URL **or** a Railway staging URL |

Redeploy after changing `VITE_*` vars (they are baked in at build time).

### 5.3 Local frontend env (optional)

Create `web/.env.local` (gitignored):

```bash
# Leave empty to use Vite proxy in npm run dev, OR point at Railway:
# VITE_API_BASE_URL=https://<railway-host>
```

### 5.4 Frontend smoke checks

1. Open `https://<app>.vercel.app`.
2. Confirm LLM status chip loads (calls `/health` on Railway).
3. Confirm location dropdown fills (`/api/meta`).
4. Submit preferences → results / empty / error states work.
5. Browser DevTools → Network: requests go to Railway host, status 200, no CORS errors.

---

## 6. CORS & preview deployments

- Production Vercel URL must be listed in Railway `CORS_ORIGINS`.
- Vercel **preview** deployments use unique URLs (`*.vercel.app`). Options:
  - Add a pattern only if you implement regex/origin reflection carefully (prefer explicit list).
  - Or set `CORS_ORIGINS` to include known preview URLs during active PR work.
  - Simplest free approach: test against Production Vercel URL only.

Do **not** use `allow_origins=["*"]` with `allow_credentials=True`.

---

## 7. Deployment order (first time)

1. Implement §3 code changes (CORS env, `VITE_API_BASE_URL` client).
2. Prepare dataset cache for Railway (§3.5).
3. Deploy **Railway** → note public URL → verify `/health`.
4. Set Vercel `VITE_API_BASE_URL` to that URL.
5. Deploy **Vercel**.
6. Update Railway `CORS_ORIGINS` with the Vercel URL → redeploy Railway if needed.
7. End-to-end test on the Vercel URL.

Later pushes:

- Backend-only changes → Railway auto-deploy from `main`.
- Frontend-only changes → Vercel auto-deploy from `web/**`.

---

## 8. Post-deploy checklist

- [ ] `GET /health` on Railway returns `llm_api_key_set: true` when AI is enabled
- [ ] `GET /api/meta` returns locations
- [ ] Vercel UI loads without console CORS errors
- [ ] Recommend happy path returns `mode: ai` or `fallback`
- [ ] Empty filters show empty state
- [ ] Invalid payload shows error state
- [ ] Secrets not visible in Vercel client bundle (search built JS for `gsk_` / API keys)
- [ ] README / this doc updated with real production URLs

---

## 9. Rollback & ops

| Issue | Action |
|---|---|
| Bad frontend release | Vercel → Deployments → Promote previous |
| Bad backend release | Railway → Deployments → Rollback |
| Groq outage | Set `LLM_ENABLED=false` on Railway → rating fallback |
| CORS breakage after domain change | Update `CORS_ORIGINS`, redeploy Railway |
| Out of Railway credits | Service stops — upgrade plan or pause/redeploy when credits refresh |

---

## 10. Out of scope for this plan

- Custom domains / DNS (optional later on both hosts)
- CI GitHub Actions beyond Vercel/Railway native Git deploy
- Auth, rate limiting, paid Postgres
- Moving the LLM or dataset into Vercel serverless functions

---

## 11. Implementation todos (engineering)

Before the first successful production open:

1. [x] `CORS_ORIGINS` env support in FastAPI
2. [x] `VITE_API_BASE_URL` wiring in `web/src/api/client.ts`
3. [x] `web/.env.example` documenting the variable
4. [x] Railway start command using `$PORT` (`railway.toml` + `Dockerfile`)
5. [x] Dataset cache strategy: ship `data/cache/restaurants.jsonl` (+ meta); ignore raw CSV/HF (`SERVE_SPA=false` on Railway)
6. [ ] First Railway + Vercel deploy + E2E checklist (§8)

---

## 12. Quick reference URLs (fill after deploy)

| Item | URL |
|---|---|
| Frontend (Vercel) | `https://________.vercel.app` |
| Backend (Railway) | `https://________.up.railway.app` |
| Health | `https://________.up.railway.app/health` |
