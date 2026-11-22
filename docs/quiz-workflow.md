# Quiz generation and evaluation

```mermaid
sequenceDiagram
  actor Learner
  participant UI as React quiz page
  participant API as FastAPI
  participant RAG as Owner-filtered retrieval
  participant Model as Gemini
  participant DB as SQLite quiz state
  Learner->>UI: Enter topic and question count
  UI->>API: POST /api/v1/quizzes (session cookie)
  API->>RAG: Retrieve the learner's material for the topic
  RAG-->>API: Relevant page-aware excerpts
  API->>Model: Generate structured questions
  Model-->>API: Questions, answer keys, explanations
  API->>DB: Store owner, quiz, key, expiry
  API-->>UI: Quiz ID and questions without keys
  Learner->>UI: Select answers and submit
  UI->>API: POST /api/v1/quizzes/{id}/submissions
  API->>DB: Verify owner and quiz state
  API->>API: Evaluate answers and calculate score
  API->>DB: Persist result
  API-->>UI: Score, correct answers, explanations
```

Quiz generation uses the current learner's retrievable study content and a topic. The initial response omits answer keys. Submission validates the quiz owner and answer choices, then evaluates server-side and returns the score, correct choices, and explanations. Quiz state expires after 12 hours; submitting an already-submitted quiz returns its stored result, making retries idempotent. A user cannot retrieve or submit another user's quiz.

Generation depends on a configured, reachable Gemini API. The deterministic test suite exercises service and API behavior, but does not establish provider uptime or guarantee every generated quiz is educationally correct.
