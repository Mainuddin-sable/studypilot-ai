# PDF ingestion and retrieval-augmented answers

## Ingestion pipeline

```mermaid
flowchart TD
  Upload[Multipart PDF upload] --> Auth[Validate session and owner]
  Auth --> FileCheck[Check extension, size, PDF signature, encryption]
  FileCheck --> Temp[Write temporary file]
  Temp --> Extract[PyMuPDF extracts text per page]
  Extract --> Chunk[Paragraph-aware chunks with page metadata]
  Chunk --> Embed[all-MiniLM-L6-v2 embeddings]
  Embed --> Store[(ChromaDB: chunk text + user, filename, page)]
  Store --> Cleanup[Remove temporary PDF]
```

The current upload limit defaults to 10 MB. Encrypted, malformed, non-PDF, or textless documents are rejected or produce no searchable content as appropriate. Empty pages are skipped. Text is chunked at roughly 1,000 characters with 200 characters of overlap by default. Each stored chunk retains its source page number so retrieval can return page-aware context. The original PDF is not retained after ingestion.

## Question answering

```mermaid
flowchart LR
  Q[Question and result count] --> EmbedQ[Embed question]
  EmbedQ --> Search[Chroma similarity search filtered by user]
  Search --> Rerank[Lexical overlap rerank and page de-duplication]
  Rerank --> Context[Bounded context, up to 6,000 characters]
  Context --> Prompt[Grounding instructions + question]
  Prompt --> Gemini[Gemini generation]
  Gemini --> Answer[Answer text with generated page references]
  Context -. source page metadata .-> Answer
```

The retrieval layer requests candidate chunks from the authenticated user's namespace/filter, applies a lexical-overlap rerank, and limits repeated pages. The context builder bounds the material sent to the model. The generation prompt asks the model to answer from those excerpts and cite pages.

## Citation and retrieval limits

Page metadata is attached to retrieved chunks, but the citation in the final answer is generated as ordinary text. The application does not independently prove that each citation or claim is supported by the cited page. Verify important claims against the source document. Scanned/image-only pages have no OCR pipeline. Retrieval behavior can vary with chunking and document structure; the evaluation question set exists, but no retrieval accuracy score is claimed here.

The source PDF is processed as a temporary upload and deleted after ingestion. ChromaDB keeps extracted chunk text and metadata until the user deletes the document's indexed chunks. This distinction matters when managing privacy and backups.
