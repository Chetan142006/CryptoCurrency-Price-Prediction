# Local Development Foundation

## Current layout

| Location | Purpose |
| --- | --- |
| `src/` | Existing research, data, feature, model, and training modules. |
| `api/` | Existing prototype FastAPI application. It remains untouched while migration is staged. |
| `dashboard/` | Existing Streamlit prototype. It remains available until Step 12. |
| `backend/app/` | New web-application backend foundation. |
| `frontend/` | Reserved for the React/Next.js website. |
| `docs/` | Architecture, standards, acceptance checks, and local instructions. |
| `scripts/` | Explicit operational commands added in later steps. |

## Local configuration

1. Copy `.env.example` to `.env`.
2. Keep `.env` private; it is ignored by version control.
3. Use development defaults until PostgreSQL is added in Step 3.
4. Do not put credentials or session secrets in source code.

## Startup check

The new backend foundation has a health endpoint and does not require a database
yet:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload
```

Open `http://127.0.0.1:8000/health`. Expected response:

```json
{"status":"ok","environment":"development"}
```

## Transition rule

The existing research modules remain the source of truth for model work until a
later step replaces an equivalent part with tests. Do not delete or silently
move legacy code during the transition.
