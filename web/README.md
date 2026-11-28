# Zomato Recommender UI

Vite + React + TypeScript SPA for the recommendation form and results.

## Scripts

```bash
npm install
npm run dev      # http://127.0.0.1:5173 — proxies /api and /health to :8000
npm run build    # output → dist/
npm run preview  # preview the production build
```

Start FastAPI separately:

```bash
uvicorn app.api:app --reload --app-dir src --host 127.0.0.1 --port 8000
```

## API base URL

| Env | `VITE_API_BASE_URL` |
|---|---|
| Local `npm run dev` | leave empty (Vite proxy) |
| Vercel / production | Railway HTTPS origin, no trailing slash |

See [`.env.example`](./.env.example) and [Docs/deployment-plan.md](../Docs/deployment-plan.md).
