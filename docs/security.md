# Authentication and security notes

This describes the current local implementation, not a production certification.

## Authentication flow

```mermaid
sequenceDiagram
  actor User
  participant Browser
  participant API as FastAPI
  participant DB as SQLite
  User->>Browser: Submit email and password
  Browser->>API: Register or login over API
  API->>DB: Verify/store PBKDF2 password hash
  API->>DB: Create hashed server-side session
  API-->>Browser: Set signed HttpOnly SameSite=Lax cookie
  Browser->>API: Protected request with cookie
  API->>DB: Validate signature, session hash, expiry
  API-->>Browser: User-scoped response
```

## Implemented controls

- Email addresses are normalized; passwords are constrained to 10–128 characters.
- Passwords use salted PBKDF2-HMAC-SHA256 (310,000 iterations), not plaintext storage.
- Sessions use a random signing secret, a signed HttpOnly, SameSite=Lax cookie, seven-day expiry, and server-side hashed session state. Secure cookies are enabled outside development.
- Login throttling tracks a hash of the client IP: after five failures within the window, requests are blocked for 15 minutes and return `Retry-After`.
- Protected routes require a session. Document list, retrieval, and deletion, plus quiz lookup/submission, are owner-scoped.
- Uploads validate file type/content, reject encrypted PDFs, sanitize filenames, and enforce the configured size cap.
- Gemini credentials are consumed server-side; the React bundle should never contain `GEMINI_API_KEY`.
- CORS permits configured origins, with localhost Vite origins as the development default.

## Operational limits and user responsibilities

- Do not commit `.env`, SQLite files, ChromaDB storage, session key files, or uploads. Keep secrets out of screenshots, browser bundles, and logs.
- Do not expose the local development server to a public network. Before hosting, require HTTPS, review proxy-derived client IP handling, cookie and CSRF posture, secret rotation, rate limiting at the edge, backups, and database migration strategy.
- Account recovery/email delivery is not implemented.
- Legacy Chroma records with an unknown owner are not automatically assigned to registered users.
- SQLite and local files are single-machine persistence, not a hardened multi-instance deployment design.

## Privacy behavior

The API stores account/session/quiz records in SQLite and extracted chunks in ChromaDB. It removes the temporary PDF after ingestion. Deleting a document removes its indexed chunks; keep backups and filesystem retention in mind. There is no claim that provider-side model processing is zero-retention; consult the provider's current terms and account settings before sending sensitive material.
