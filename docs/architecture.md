# System architecture

StudyPilot uses a browser client, a Python API, local persistence, and a server-side model integration. The React app is the primary user interface. FastAPI is the trust boundary: it validates input, reads the session, applies ownership filters, and invokes existing processing and generation code.

```mermaid
flowchart TB
  subgraph Client[User device]
    React[React 19 + Vite + Tailwind]
  end
  subgraph Server[Local Python 3.11.9 process]
    API[FastAPI routes]
    Auth[Authentication and authorization]
    PDF[PDF loader and text chunker]
    Emb[Sentence Transformer embedder]
    Search[Retriever, owner filter, reranker]
    Answers[Answer / quiz services]
  end
  SQLite[(SQLite: users, sessions, rate limits, quizzes)]
  Chroma[(Persistent ChromaDB: text chunks and metadata)]
  Gemini[Gemini API]
  React <-->|HTTPS in deployment / HTTP in local dev; JSON, multipart, cookie| API
  API --> Auth --> SQLite
  API --> PDF --> Emb --> Chroma
  API --> Search <--> Chroma
  Search --> Answers --> Gemini
  Answers --> API
```

## Responsibilities

- **React/Vite:** renders login, library, assistant, and quiz flows; sends API requests with the session cookie. It does not receive the Gemini key.
- **FastAPI:** request validation, session checks, error translation, CORS, and orchestration of the existing Python modules.
- **SQLite:** account, hashed session, quiz, and rate-limit state. It is local persistent state, not a managed database service.
- **ChromaDB:** local persistent vector collection with chunk text and metadata including owner, filename, and source page.
- **Sentence Transformers:** local embedding model (`all-MiniLM-L6-v2`). The model is loaded from cache in offline mode.
- **Gemini:** server-to-server generation using backend environment configuration.
- **Legacy Streamlit:** `frontend/app.py` is retained for compatibility/reference. The React+FastAPI path is the multi-user app.

## Persistence and trust boundaries

The browser is untrusted. Every protected request must authenticate independently; frontend navigation state is not authorization. Document searches and mutations are scoped to the authenticated user on the server. SQLite and Chroma paths live under the configured local data directory, which is ignored by Git. The API ingests a temporary PDF and removes the temporary file after processing; it does not act as a PDF download store.

Local development uses Vite's `/api` proxy and local origins. CORS defaults to the local Vite origins with credentials enabled. A hosted deployment would need HTTPS, secure origin configuration, managed backup strategy, and a deliberate operational security review; none is implied by this repository documentation.
