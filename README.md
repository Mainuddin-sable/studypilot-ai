# StudyPilot

An AI-powered personal study copilot that transforms students' own documents into a tutor, quiz generator, flashcard system and study planner.

## Project objectives

- Document-grounded question answering using RAG.
- PDF processing with page-level citations.
- Evidence-based answers and insufficient-evidence detection.
- Quiz and flashcard generation.
- Weak-topic tracking and adaptive revision.
- Personalized study planning.
- Privacy-conscious document management.

## Technology stack

- Python 3.11
- Streamlit
- PyMuPDF
- Sentence Transformers
- ChromaDB
- SQLite
- Gemini or Groq API

## Architecture

The project uses modular backend components and a Streamlit frontend.

## Privacy

Students' documents must remain isolated between users. API keys must never be committed to GitHub. External LLM providers may receive document excerpts when answering questions.

## Development status

Currently in initial setup and development.

## Running locally

Setup and execution instructions will be added as components are implemented and tested.

## Development

### Run tests

Run this command in the terminal:

    python -m pytest tests/ -v

This project uses Git for version control.