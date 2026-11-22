# Production deployment preparation

This repository now includes a container deployment scaffold. It has **not** been deployed or validated by a clean Linux container build in this environment. Docker/Compose are not installed here. Treat the Linux image build as a required pre-deployment verification step.

## Topology

```mermaid
flowchart LR
  Learner[Browser] -->|HTTPS, VITE_API_URL| APIIngress[HTTPS API ingress]
  Learner -->|HTTPS| WebIngress[HTTPS web ingress]
  WebIngress --> Web[Static React / Nginx container]
  APIIngress --> API[FastAPI container, Python 3.11.9]
  API --> Data[(Persistent /app/data volume)]
  Data --> SQLite[SQLite accounts, sessions, quizzes]
  Data --> Chroma[ChromaDB embeddings and extracted chunks]
  API --> Model[Offline Sentence Transformer cache in image]
  API --> Gemini[Gemini API over outbound HTTPS]
```

Run one API instance with persistent storage. SQLite and the local ChromaDB are single-instance storage. Do not scale the API horizontally with separate local volumes. The frontend and API example domains are sibling HTTPS subdomains so the `SameSite=Lax` session cookie remains same-site while credentialed CORS allows only the frontend origin.

## Environment templates

- `deploy/backend.env.example` contains backend-only settings. Copy it to `deploy/.env.backend` on the deployment host. Keep that populated file out of Git. Provide `GEMINI_API_KEY` using the host's secret manager where available; the example is blank.
- `deploy/frontend.env.example` contains only the public `VITE_API_URL`. This value is compiled into JavaScript and is not a secret.
- Set `APP_ENV=production`. The current API sets the session cookie's `Secure` attribute whenever `APP_ENV` is not exactly `development`; production browsers therefore require HTTPS.
- Set `STUDYPILOT_ALLOWED_ORIGINS` to the exact HTTPS frontend origin, with no wildcard. For the example values, use `https://studypilot.example.com`.
- Set `FORWARDED_ALLOW_IPS` to the reverse proxy's trusted address/network as it is seen by the API container. The API startup command refuses to start if this is blank. Do not set it to `*`; untrusted clients must not be able to choose the IP used by login throttling.

The API key is injected only into the API container from its backend environment file or secret manager. It is not passed as a web build argument and is never prefixed with `VITE_`.

## Build and startup

The Docker Compose example binds both services to host loopback. A host-level HTTPS ingress must forward the web host to `127.0.0.1:8080` and the API host to `127.0.0.1:8000`. Keep the API port private. The ingress should forward request scheme and client IP only through trusted proxy configuration.

PowerShell example (replace the example domains with the actual HTTPS origins):

```powershell
Copy-Item deploy\backend.env.example deploy\.env.backend
# Set the secret and proxy IP in deploy\.env.backend using a protected editor/secret manager.
$env:VITE_API_URL = 'https://api.studypilot.example.com'
docker compose --env-file deploy\frontend.env.example -f deploy\compose.yaml build
docker compose --env-file deploy\frontend.env.example -f deploy\compose.yaml up -d
```

The API image starts with the equivalent of:

```sh
python -m uvicorn backend.api:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips "$FORWARDED_ALLOW_IPS"
```

The frontend production image runs Nginx serving the Vite build. `npm ci` and `npm run build` run in its build stage, using `VITE_API_URL` as a build argument. `npm run preview` is not used as the production server.

The external HTTPS ingress must permit requests slightly larger than 10 MB to allow multipart overhead, and allow enough response time for PDF processing and model generation. The application itself caps PDFs at 10 MB.

## Persistent storage and document retention

Compose mounts the named volume `studypilot-data` at `/app/data`. This is the path the current code uses for:

- `studypilot_auth.sqlite3`: accounts, sessions, login throttling, and quiz state.
- `chroma_db/`: extracted chunk text, embeddings, owner IDs, filenames, and page metadata.
- `studypilot_session.key`: signing key for browser sessions. Keep it stable across restarts and back it up securely with the database.

Protect and back up this volume as sensitive personal data. Restoring SQLite or ChromaDB without the matching session key can invalidate sessions; replacing the volume with an empty one loses accounts and indexed documents.

**The application does not retain uploaded source PDFs.** The API writes each upload to a temporary directory for ingestion, then removes it. It needs writable temporary space during the request, but no persistent PDF directory is currently used. ChromaDB retains extracted text until the user deletes the indexed document. If original PDF retention is a product requirement, that needs a separate storage design and application change.

The first Compose start creates a new named volume; it does not import the existing local `data/` directory. Plan and verify any migration separately before using existing accounts or documents. No data migration is performed by this configuration.

## Offline embedding model

`deploy/Dockerfile.api` downloads `sentence-transformers/all-MiniLM-L6-v2` at revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` during image build and stores it under `HF_HOME`. The image then sets `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`, matching the application's `local_files_only=True` loader. The model snapshot was present in the local cache at implementation time (11 files, about 91.6 MB). A clean image build still needs build-time access to the model host; runtime embedding does not.

Gemini generation still needs outbound network access and a valid backend key. Offline mode applies only to the embedding model download/runtime lookup, not Gemini.

## Python dependency lock

`requirements-deploy.lock` pins the installed packages from the existing Python 3.11.9 `.venv` using a read-only `pip freeze`; the existing `requirements.txt` and virtual environment were not changed. This lock includes the current legacy/test packages as well as API dependencies and does not contain wheel hashes. It pins package versions, but a Linux clean-image install was not verified here. Before public deployment, validate the lock on the target Linux architecture and consider replacing this environment snapshot with a minimal, target-platform-generated lock.

The API image uses `python:3.11.9-slim`. Pin the base image digest during the release build if byte-for-byte image reproducibility is required.

## Health checks and verification

- API liveness: `GET https://api.studypilot.example.com/api/health` (via the API ingress). The response reports API process status only; it does not test Gemini, model loading, or persistent-volume writability.
- Web container health: `GET /healthz` on the web service.
- API interactive schema: `/api/docs`; protect or disable it if the public deployment does not need it.

Before opening the service to users, build both images from a clean checkout, verify backend startup and volume writes, make an authenticated request over HTTPS and confirm the cookie has `Secure; HttpOnly; SameSite=Lax`, confirm exact-origin CORS, run upload/retrieval/quiz smoke tests, and test backup/restore. No production deployment or live Gemini request was made while adding this scaffold.

## Deployment files

- `deploy/compose.yaml`: API/web services and persistent named volume.
- `deploy/Dockerfile.api`: Python version, dependency installation, offline model cache, health check, and API command.
- `deploy/Dockerfile.web`: locked Node install and Vite production build.
- `deploy/nginx-site.conf`: static SPA hosting and web health endpoint.
- `.dockerignore`: keeps secrets, user data, local environments, and local artifacts out of image build contexts.
