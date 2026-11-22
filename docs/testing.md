# Test record

Results below are only the commands actually observed during the documentation review/implementation history. They are not a guarantee for every machine or external Gemini request.

## Backend suite

On 2026-11-22, the existing Python 3.11.9 `.venv` ran the full pytest suite with local model cache forced offline:

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
.\.venv\Scripts\python.exe -m pytest -q
```

**Result: 47 passed in 14.75s.** Coverage includes API/auth, PDF loading, chunking, embedding integration boundaries, ingestion, retrieval, vector storage, generation services, and user journey. No failure was reported in that run.

## Frontend build

The Vite production build completed successfully in the preceding implementation work (Vite 7.3.8, 30 modules transformed). This build result is from that run; it was not rerun solely to write documentation.

```powershell
Set-Location frontend
npm run build
```

## Live provider behavior

A prior live website workflow returned HTTP 200 for a real question and included a page 1 reference from an existing local PDF. That confirms one observed request path at that time only; it is not a repeatable test fixture or a guarantee that Gemini/network/quota remains available. No live quiz-provider result is claimed here. The API credential is never included in this document.

## Not run / not claimed

- Retrieval evaluation runner and accuracy metrics.
- A hosted/deployment test.
- The full screenshot journey across registration, dashboard, library, assistant, quiz, and quiz results.
- Permanent external provider uptime or quota validation.
