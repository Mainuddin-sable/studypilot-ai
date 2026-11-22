import json

import pymupdf
from fastapi.testclient import TestClient

from backend import api, auth_store
from backend.database.vector_store import delete_user_documents
from backend.generation import answer_generator, quiz_generator


def test_authenticated_pdf_question_quiz_and_delete_journey(tmp_path, monkeypatch):
    monkeypatch.setattr(auth_store, "AUTH_DB", tmp_path / "journey.sqlite3")
    monkeypatch.setattr(auth_store, "SESSION_KEY_FILE", tmp_path / "journey-session.key")

    with pymupdf.open() as document:
        first_page = document.new_page()
        first_page.insert_text(
            (72, 72),
            "Mount Everest is the tallest mountain above sea level. "
            "Hiking requires preparation, weather checks and careful route planning.",
        )
        second_page = document.new_page()
        second_page.insert_text(
            (72, 72),
            "The secret study marker is the azure moonstone. "
            "This marker appears in the marine biology lesson and nowhere else.",
        )
        pdf_bytes = document.tobytes()

    first_user_id = None
    second_user_id = None
    with TestClient(api.app) as first_client, TestClient(api.app) as second_client:
        try:
            registration = first_client.post(
                "/api/v1/auth/register",
                json={"email": "journey@example.com", "password": "correct horse battery staple"},
            )
            assert registration.status_code == 201
            first_user_id = registration.json()["user"]["user_id"]
            assert first_client.get("/api/v1/auth/me").status_code == 200

            assert first_client.post("/api/v1/auth/logout").status_code == 204
            assert first_client.get("/api/v1/auth/me").status_code == 401
            login = first_client.post(
                "/api/v1/auth/login",
                json={"email": "journey@example.com", "password": "correct horse battery staple"},
            )
            assert login.status_code == 200

            second_registration = second_client.post(
                "/api/v1/auth/register",
                json={"email": "another-journey@example.com", "password": "correct horse battery staple"},
            )
            assert second_registration.status_code == 201
            second_user_id = second_registration.json()["user"]["user_id"]
            assert second_client.get("/api/v1/documents").json() == {"items": [], "total": 0}

            upload = first_client.post(
                "/api/v1/documents",
                files={"file": ("journey-notes.pdf", pdf_bytes, "application/pdf")},
            )
            assert upload.status_code == 201, upload.text
            assert upload.json()["pages_extracted"] == 2
            listed = first_client.get("/api/v1/documents").json()
            assert listed["total"] == 1
            assert listed["items"][0]["filename"] == "journey-notes.pdf"
            assert listed["items"][0]["pages_with_text"] == 2
            assert second_client.get("/api/v1/documents").json() == {"items": [], "total": 0}

            def fake_answer(prompt):
                assert "Document: journey-notes.pdf\nPage: 2" in prompt
                assert "azure moonstone" in prompt
                return "The study marker is the azure moonstone. [journey-notes.pdf, page 2]"

            monkeypatch.setattr(answer_generator, "generate_text", fake_answer)
            answer = first_client.post(
                "/api/v1/assistant/questions",
                json={"question": "What is the study marker in the marine biology lesson?"},
            )
            assert answer.status_code == 200, answer.text
            assert answer.json()["answer"] == "The study marker is the azure moonstone. [journey-notes.pdf, page 2]"

            generated_questions = [{
                "question": "Which study marker appears in the marine biology lesson?",
                "options": {
                    "A": "Azure moonstone",
                    "B": "Amber pinecone",
                    "C": "Silver mountain",
                    "D": "Violet river",
                },
                "correct_answer": "A",
                "explanation": "The PDF identifies the azure moonstone as the lesson's study marker.",
            }]

            def fake_quiz(prompt):
                assert "azure moonstone" in prompt
                return json.dumps({"questions": generated_questions})

            monkeypatch.setattr(quiz_generator, "generate_text", fake_quiz)
            quiz_response = first_client.post(
                "/api/v1/quizzes",
                json={"topic": "The marine biology study marker", "num_questions": 1},
            )
            assert quiz_response.status_code == 201, quiz_response.text
            quiz = quiz_response.json()
            assert "correct_answer" not in json.dumps(quiz)
            assert "explanation" not in json.dumps(quiz)

            foreign_quiz = second_client.post(
                f"/api/v1/quizzes/{quiz['quiz_id']}/submissions",
                json={"answers": {"0": "A"}},
            )
            assert foreign_quiz.status_code == 404

            submission = first_client.post(
                f"/api/v1/quizzes/{quiz['quiz_id']}/submissions",
                json={"answers": {"0": "A"}},
            )
            assert submission.status_code == 200
            assert submission.json()["score"] == 1
            assert submission.json()["percentage"] == 100.0
            assert submission.json()["results"][0]["explanation"] == generated_questions[0]["explanation"]

            deletion = first_client.delete("/api/v1/documents/journey-notes.pdf")
            assert deletion.status_code == 200
            assert deletion.json()["chunks_deleted"] > 0
            assert first_client.get("/api/v1/documents").json() == {"items": [], "total": 0}
            assert second_client.get("/api/v1/documents").json() == {"items": [], "total": 0}
            assert second_client.post(
                f"/api/v1/quizzes/{quiz['quiz_id']}/submissions",
                json={"answers": {"0": "A"}},
            ).status_code == 404
        finally:
            if first_user_id:
                delete_user_documents(first_user_id)
            if second_user_id:
                delete_user_documents(second_user_id)
