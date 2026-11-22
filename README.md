# StudyPilot AI

![Python](https://img.shields.io/badge/Python-3.11.9-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/Frontend-React-61DAFB?logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Build-Vite-646CFF?logo=vite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Styles-Tailwind_CSS-06B6D4?logo=tailwindcss&logoColor=white)
![ChromaDB](https://img.shields.io/badge/Vector_store-ChromaDB-orange)

StudyPilot AI is a locally runnable learning workspace. A learner can upload course PDFs, ask questions grounded in their material, and practise with generated quizzes. The project combines a React web client with a Python API and reuses the existing document processing, embeddings, vector retrieval, and Gemini generation modules.

> This repository describes a local application. It does not claim a hosted or production deployment.

## The problem

Course notes are often long and hard to search. StudyPilot turns PDF text into searchable, page-aware chunks and provides a conversational way to review the material, followed by a quiz to check understanding.

## Features

- Account registration and login with server-side sessions.
- Private, per-account PDF ingestion, listing, and deletion.
- Retrieval-augmented answers based on the signed-in learner's documents, with page references in the generated answer.
- Topic-based quizzes, server-side answer checking, scores, and explanations.
- Responsive React interface and FastAPI JSON API.
- Persistent local ChromaDB and SQLite data stores.

The legacy Streamlit interface remains in `frontend/app.py` for compatibility/reference; the primary interface is the React app in `frontend/src/`.

## Technology

| Area | Technology |
|---|---|
| Frontend | React 19, Vite 7, Tailwind CSS 4 |
| API | FastAPI, Uvicorn, Python 3.11.9 |
| PDF extraction | PyMuPDF |
| Embeddings | Sentence Transformers (`all-MiniLM-L6-v2`) |
| Vector database | ChromaDB, local persistent storage |
| Generation | Google Gemini through the server-side `google-genai` client |
| Authentication and quiz state | SQLite, PBKDF2 password hashes, signed HTTP-only session cookie |
| Tests | pytest; Vite production build |

## Architecture

```mermaid
flowchart LR
  Browser[React + Vite browser app] -->|JSON / multipart, session cookie| API[FastAPI]
  API --> Auth[SQLite accounts, sessions, quiz state]
  API --> Ingest[PDF extraction and chunking]
  Ingest --> Embed[Sentence Transformers]
  Embed --> Chroma[(Persistent ChromaDB)]
  API --> Retrieve[Owner-filtered retrieval and reranking]
  Retrieve --> Chroma
  API --> Gemini[Gemini API, server-side key]
  API --> Quiz[Quiz generation and evaluation]
  Legacy[Legacy Streamlit UI] -. compatibility .-> Existing[Existing Python modules]
```

The React client calls the API; it does not contain the Gemini credential. The API owns session validation, document ownership checks, retrieval, and answer/quiz generation. More detail is in [Architecture](docs/architecture.md), [RAG and ingestion](docs/rag-and-ingestion.md), and [Security](docs/security.md).

### PDF ingestion and RAG

The API validates an uploaded PDF, extracts text with page numbers, chunks the text, embeds each chunk, and saves chunk text plus owner and page metadata in ChromaDB. Questions are embedded and searched only within the authenticated user's records. Retrieved excerpts are reranked and assembled into bounded context for Gemini. See the [ingestion and RAG workflow](docs/rag-and-ingestion.md).

### Gemini integration

The backend reads `GEMINI_API_KEY` from its environment and calls the configured Gemini model. The key must remain on the backend. The generated answer is based on retrieved excerpts, but citation text is currently produced by the model and is not independently verified against source spans; users should open the cited page to confirm details.

### Authentication and privacy

Passwords are stored as PBKDF2-HMAC-SHA256 hashes. A signed, HTTP-only cookie carries the session; session state and quiz state are stored server-side in SQLite. Document retrieval, listing, deletion, and quiz access are scoped to the authenticated user. Login failures are rate limited. Details and limitations are in [Security](docs/security.md).

### Quiz lifecycle

The API creates a quiz from a topic and the current user's retrieved study material. Correct answers are withheld from the initial response; submission is evaluated server-side and returns score and explanations. Quiz records are user-scoped and expire. See [Quiz workflow](docs/quiz-workflow.md).

## Screenshots

The public gallery includes an actual login capture. Owner-provided captures of the PDF library, AI assistant, and quiz setup are excluded because they show personal account or document details. The [screenshot guide](docs/screenshots/README.md) lists which screens still need privacy-safe captures. Screenshots are not mocked.

![StudyPilot login screen](docs/screenshots/login.png)

## Repository layout

```text
StudyPilot/
├── backend/                 FastAPI, auth, ingestion, embeddings, retrieval, generation
├── frontend/
│   ├── src/                 React app, API client, and styles
│   ├── package.json         Frontend scripts and dependencies
│   └── app.py               Legacy Streamlit interface
├── tests/                   API and AI/data pipeline tests
├── evaluation/              Retrieval evaluation questions and runner
├── docs/                    API, architecture, security, workflows, screenshots
├── data/                    Local SQLite and ChromaDB data (ignored by Git)
├── requirements.txt         Python dependencies
├── .env.example             Environment variable names/placeholders
└── README.md
```

## Local setup

Use the existing Python 3.11.9 installation and project `.venv`; do not recreate it. Node.js must satisfy the frontend engine range in `frontend/package.json` (`^20.19.0` or `>=22.12.0`).

### 1. Configure backend environment

From PowerShell at the project root:

```powershell
Copy-Item .env.example .env
```

Edit `.env` locally and set `GEMINI_API_KEY` if you want Gemini-backed answers and quizzes. Never commit `.env` or paste its contents into logs or screenshots. The API key is not a frontend variable. See [Environment configuration](docs/configuration.md).

If the existing `.venv` does not already have the project requirements installed, install them without recreating the environment:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Install frontend packages

```powershell
Set-Location frontend
npm ci
Set-Location ..
```

### 3. Run the API

In a PowerShell terminal at the repository root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.api:app --host 127.0.0.1 --port 8000
```

Check `http://127.0.0.1:8000/api/health`. Interactive API documentation is at `http://127.0.0.1:8000/docs`.

### 4. Run the web app

In a second terminal:

```powershell
Set-Location frontend
npm run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173`. By default, the browser API client calls `http://localhost:8000` directly; the backend CORS configuration allows the local Vite origins. Keep both terminals running.

## Environment variables

Only placeholders are shown here. `.env.example` is the source for the repository's current template; do not put real credentials in frontend variables.

| Variable | Purpose |
|---|---|
| `GEMINI_API_KEY` | Backend Gemini credential; required for live Gemini generation |
| `GROQ_API_KEY` | Optional legacy/configuration variable; not required by the current Gemini answer path |
| `STUDYPILOT_ALLOWED_ORIGINS` | Comma-separated browser origins allowed by API CORS; defaults to local Vite origins |
| `APP_ENV` | Cookie security behavior; development is the local default |
| `VITE_API_URL` | Optional frontend API base override; when unset, the client uses `http://localhost:8000` |

The upload limit is currently a 10 MB backend constant, and application data currently lives in the repository's `data/` directory; neither is configurable through an environment variable in the current implementation.

## API overview

All application endpoints are under `/api/v1`. Authentication endpoints create and clear the session cookie. The document, assistant, and quiz endpoints require a valid session.

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/health` | Health check |
| `POST` | `/api/v1/auth/register` | Create account and session |
| `POST` | `/api/v1/auth/login` | Sign in; login attempts are throttled |
| `POST` | `/api/v1/auth/logout` | End current session |
| `GET` | `/api/v1/auth/me` | Current account |
| `POST` | `/api/v1/documents` | Upload and ingest PDF |
| `GET` | `/api/v1/documents` | List own documents |
| `DELETE` | `/api/v1/documents/{filename}` | Delete own document chunks |
| `POST` | `/api/v1/assistant/questions` | Ask a question about own documents |
| `POST` | `/api/v1/quizzes` | Generate a quiz |
| `POST` | `/api/v1/quizzes/{quiz_id}/submissions` | Submit answers and receive results |

Request/response examples and error codes are in the [API reference](docs/api-design.md).

## Testing and verified results

Most recently executed backend test suite: **47 passed in 14.75 seconds** using the existing Python 3.11.9 `.venv` with Hugging Face offline flags enabled. A Vite production build also completed successfully in the preceding implementation work. The test report and scope are recorded in [Testing](docs/testing.md); these results do not imply every live provider or deployment scenario has been tested.

Run backend tests from the repository root:

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
.\.venv\Scripts\python.exe -m pytest -q
```

Run a frontend production build:

```powershell
Set-Location frontend
npm run build
```

## Production deployment preparation

Container build files, environment templates, HTTPS/CORS guidance, persistent-volume requirements, and the offline embedding model setup are described in [Production deployment preparation](docs/deployment.md). The scaffold is not a deployed service; complete the documented clean-image and HTTPS checks before opening it publicly.

## Known limitations

- This is documented as a local application, not a deployed service.
- Gemini availability, account quota, and network access depend on the user's own API configuration; no paid service is bundled or promised free.
- Citations are generated as answer text and are not independently checked against exact source spans.
- Scanned/image-only PDF OCR is not implemented; blank-text pages do not produce searchable chunks.
- The API removes the temporary uploaded PDF after ingestion; ChromaDB stores searchable text and metadata, not a downloadable source copy.
- Existing legacy ChromaDB records whose owner cannot be established are not reassigned automatically.
- Account recovery/email delivery and a production-grade database migration/deployment process are not implemented.
- The legacy Streamlit path uses a fixed legacy identity and is not the multi-user application entry point.
- Live Gemini results can vary and are not covered by deterministic offline tests.

## Future improvements

- Verify citations against chunk metadata and exact quoted evidence.
- Add OCR as an opt-in local capability for scanned PDFs.
- Add account recovery with a carefully chosen email delivery provider.
- Add schema migrations, backup/restore documentation, and deployment hardening before any hosted release.
- Add repeatable browser end-to-end tests and capture the remaining real screens.

## Further documentation

- [Architecture](docs/architecture.md)
- [PDF ingestion and RAG](docs/rag-and-ingestion.md)
- [Authentication and security](docs/security.md)
- [Quiz generation and evaluation](docs/quiz-workflow.md)
- [Environment and local configuration](docs/configuration.md)
- [API reference](docs/api-design.md)
- [Test record](docs/testing.md)
- [Production deployment preparation](docs/deployment.md)
- [Screenshot gallery and capture guide](docs/screenshots/README.md)
