# Local configuration

## Runtime requirements

- Python 3.11.9 and the existing repository `.venv`.
- Node.js satisfying the engine range in `frontend/package.json`: `^20.19.0` or `>=22.12.0`.
- A local Gemini API credential for live model-backed answers and quizzes. Provider access and quota are external to the application.

## Environment file

Copy `.env.example` to `.env` at the repository root, then edit the local file. The template contains names and placeholders only. Never commit the populated `.env` or pass it into frontend build variables.

| Name | Effect |
|---|---|
| `GEMINI_API_KEY` | Credential read by the backend Gemini integration |
| `GROQ_API_KEY` | Optional legacy/configuration setting; not used by the current Gemini path |
| `STUDYPILOT_ALLOWED_ORIGINS` | Comma-separated CORS origins; default permits local Vite hosts |
| `APP_ENV` | Environment mode; local development is the default |
| `VITE_API_URL` | Optional browser API base; when unset, the frontend uses `http://localhost:8000` |

The current 10 MB upload cap and repository-local `data/` directory are backend constants/paths, not environment settings.

## Commands (PowerShell)

Install JavaScript dependencies once:

```powershell
Set-Location frontend
npm ci
```

Terminal 1, from project root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.api:app --host 127.0.0.1 --port 8000
```

Terminal 2:

```powershell
Set-Location frontend
npm run dev -- --host 127.0.0.1
```

Visit `http://127.0.0.1:5173`; the browser client calls the API at `http://localhost:8000` by default, and FastAPI CORS permits the local origins. API health is `http://127.0.0.1:8000/api/health`. Keep services bound to loopback for local use. Do not recreate the existing virtual environment to follow these instructions.
