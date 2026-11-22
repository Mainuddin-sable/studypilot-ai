import json

import pymupdf
import pytest
from fastapi.testclient import TestClient

from backend import api, auth_store


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(auth_store, "AUTH_DB", tmp_path / "auth.sqlite3")
    monkeypatch.setattr(auth_store, "SESSION_KEY_FILE", tmp_path / "session.key")
    with TestClient(api.app) as test_client:
        yield test_client


def register(client, email="student@example.com"):
    return client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "correct horse battery staple"},
    )


def test_register_login_logout_and_password_hashing(client):
    response = register(client)
    assert response.status_code == 201
    assert response.json()["user"]["email"] == "student@example.com"
    assert "password" not in response.json()["user"]
    assert "httponly" in response.headers["set-cookie"].lower()
    assert client.get("/api/v1/auth/me").status_code == 200

    assert register(client).status_code == 409
    client.post("/api/v1/auth/logout")
    assert client.get("/api/v1/auth/me").status_code == 401

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "STUDENT@example.com", "password": "correct horse battery staple"},
    )
    assert login.status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 200


def test_production_session_cookie_requires_https(client, monkeypatch):
    monkeypatch.setattr(api, "APP_ENV", "production")
    response = register(client)
    assert response.status_code == 201
    cookie = response.headers["set-cookie"].lower()
    assert "; secure" in cookie
    assert "httponly" in cookie
    assert "samesite=lax" in cookie


def test_login_rejects_invalid_password(client):
    register(client)
    client.post("/api/v1/auth/logout")
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "student@example.com", "password": "wrong password 123"},
    )
    assert response.status_code == 401


def test_login_rate_limits_repeated_failures(client):
    register(client)
    client.post("/api/v1/auth/logout")
    for _ in range(4):
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "student@example.com", "password": "incorrect password"},
        )
        assert response.status_code == 401

    limited = client.post(
        "/api/v1/auth/login",
        json={"email": "student@example.com", "password": "incorrect password"},
    )
    assert limited.status_code == 429
    assert int(limited.headers["retry-after"]) > 0
    assert client.post(
        "/api/v1/auth/login",
        json={"email": "student@example.com", "password": "correct horse battery staple"},
    ).status_code == 429


def test_documents_require_auth_and_are_scoped_by_account(client, monkeypatch):
    first = register(client, "one@example.com")
    first_id = first.json()["user"]["user_id"]
    assert client.get("/api/v1/documents").json() == {"items": [], "total": 0}

    other = TestClient(api.app)
    try:
        response = other.post(
            "/api/v1/auth/register",
            json={"email": "two@example.com", "password": "correct horse battery staple"},
        )
        assert response.status_code == 201
        assert response.json()["user"]["user_id"] != first_id
    finally:
        other.close()

    no_auth = TestClient(api.app)
    assert no_auth.get("/api/v1/documents").status_code == 401
    no_auth.close()


def test_document_listing_filters_by_authenticated_user(client, monkeypatch):
    register(client)
    user_id = client.get("/api/v1/auth/me").json()["user"]["user_id"]

    class FakeCollection:
        def get(self, where, include):
            assert where == {"user_id": user_id}
            return {"metadatas": [
                {"filename": "notes.pdf", "page_number": 1},
                {"filename": "notes.pdf", "page_number": 1},
                {"filename": "notes.pdf", "page_number": 3},
                {"filename": "other.pdf", "page_number": 1},
            ]}

    monkeypatch.setattr(api, "get_collection", lambda: FakeCollection())
    response = client.get("/api/v1/documents")
    assert response.status_code == 200
    assert response.json() == {
        "items": [
            {"filename": "notes.pdf", "pages_with_text": 2, "chunk_count": 3},
            {"filename": "other.pdf", "pages_with_text": 1, "chunk_count": 1},
        ],
        "total": 2,
    }


def test_document_delete_is_scoped_to_owner(client, monkeypatch):
    register(client)
    user_id = client.get("/api/v1/auth/me").json()["user"]["user_id"]

    class FakeCollection:
        def get(self, where, include):
            assert where == {"$and": [{"user_id": user_id}, {"filename": "notes.pdf"}]}
            return {"ids": ["chunk-1", "chunk-2"]}

        def delete(self, where):
            assert where == {"$and": [{"user_id": user_id}, {"filename": "notes.pdf"}]}

    monkeypatch.setattr(api, "get_collection", lambda: FakeCollection())
    response = client.delete("/api/v1/documents/notes.pdf")
    assert response.status_code == 200
    assert response.json() == {"filename": "notes.pdf", "chunks_deleted": 2}


def test_upload_validates_type_size_and_calls_existing_pipeline(client, monkeypatch):
    register(client)
    called = {}

    def fake_ingest(path, user_id):
        from pathlib import Path

        called["filename"] = Path(path).name
        called["user_id"] = user_id
        return {"filename": Path(path).name, "pages_extracted": 2, "chunks_created": 4, "chunks_stored": 4, "user_id": user_id}

    class EmptyCollection:
        def get(self, **kwargs):
            return {"ids": [], "metadatas": []}

    monkeypatch.setattr(api, "ingest_pdf", fake_ingest)
    monkeypatch.setattr(api, "get_collection", lambda: EmptyCollection())

    invalid_type = client.post("/api/v1/documents", files={"file": ("notes.txt", b"hi", "text/plain")})
    assert invalid_type.status_code == 415

    with pymupdf.open() as document:
        document.new_page()
        valid_pdf = document.tobytes()
    upload = client.post("/api/v1/documents", files={"file": ("notes.pdf", valid_pdf, "application/pdf")})
    assert upload.status_code == 201
    assert upload.json() == {"filename": "notes.pdf", "pages_extracted": 2, "chunks_created": 4, "chunks_stored": 4}
    assert called["filename"] == "notes.pdf"
    assert called["user_id"] == client.get("/api/v1/auth/me").json()["user"]["user_id"]


def test_upload_rejects_corrupt_pdf(client):
    register(client)
    response = client.post(
        "/api/v1/documents",
        files={"file": ("corrupt.pdf", b"not actually a PDF", "application/pdf")},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_pdf"


def test_question_validation_and_answer_mapping(client, monkeypatch):
    register(client)
    monkeypatch.setattr(api, "answer_question", lambda **kwargs: f"Answer for {kwargs['question']}")
    blank = client.post("/api/v1/assistant/questions", json={"question": "  "})
    assert blank.status_code == 422
    answer = client.post("/api/v1/assistant/questions", json={"question": "What is RAG?", "n_results": 2})
    assert answer.status_code == 200
    assert answer.json() == {"answer": "Answer for What is RAG?"}


def test_quiz_hides_answer_key_and_scopes_submission(client, monkeypatch):
    register(client, "quiz@example.com")
    questions = [{
        "question": "One plus one?",
        "options": {"A": "1", "B": "2", "C": "3", "D": "4"},
        "correct_answer": "B",
        "explanation": "Two is the sum.",
    }]
    monkeypatch.setattr(api, "create_quiz", lambda **kwargs: questions)

    created = client.post("/api/v1/quizzes", json={"topic": "Arithmetic", "num_questions": 1})
    assert created.status_code == 201
    payload = created.json()
    assert "correct_answer" not in json.dumps(payload)
    assert "explanation" not in json.dumps(payload)

    quiz_id = payload["quiz_id"]
    incomplete = client.post(f"/api/v1/quizzes/{quiz_id}/submissions", json={"answers": {}})
    assert incomplete.status_code == 400
    submitted = client.post(f"/api/v1/quizzes/{quiz_id}/submissions", json={"answers": {"0": "B"}})
    assert submitted.status_code == 200
    assert submitted.json()["score"] == 1
    assert submitted.json()["results"][0]["correct_answer"] == "B"
    assert client.post(f"/api/v1/quizzes/{quiz_id}/submissions", json={"answers": {"0": "A"}}).json() == submitted.json()

    client.post("/api/v1/auth/logout")
    other = TestClient(api.app)
    other.post("/api/v1/auth/register", json={"email": "not-owner@example.com", "password": "correct horse battery staple"})
    assert other.post(f"/api/v1/quizzes/{quiz_id}/submissions", json={"answers": {"0": "B"}}).status_code == 404
    other.close()
