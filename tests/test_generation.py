import json

import pytest

from backend.generation import answer_generator, gemini_provider, quiz_evaluator, quiz_generator


def test_answer_generator_uses_retrieved_context(monkeypatch):
    chunks = [{"text": "Photosynthesis uses light energy.", "filename": "biology.pdf", "page_number": 3}]
    observed = {}

    monkeypatch.setattr(answer_generator, "retrieve_relevant_chunks", lambda **kwargs: chunks)
    monkeypatch.setattr(answer_generator, "build_context", lambda received: "SOURCE: biology.pdf, page 3")

    def fake_generate_text(prompt):
        observed["prompt"] = prompt
        return "Plants use light energy. Sources: biology.pdf, page 3."

    monkeypatch.setattr(answer_generator, "generate_text", fake_generate_text)
    result = answer_generator.answer_question("user-1", "How does photosynthesis work?")

    assert result == "Plants use light energy. Sources: biology.pdf, page 3."
    assert "SOURCE: biology.pdf, page 3" in observed["prompt"]
    assert "How does photosynthesis work?" in observed["prompt"]


def test_answer_generator_handles_empty_retrieval(monkeypatch):
    monkeypatch.setattr(answer_generator, "retrieve_relevant_chunks", lambda **kwargs: [])
    result = answer_generator.answer_question("user-1", "A question about missing notes")
    assert "couldn't find relevant information" in result


def test_quiz_generator_builds_valid_questions_from_context(monkeypatch):
    questions = [{
        "question": "What captures light energy?",
        "options": {"A": "Chlorophyll", "B": "Glucose", "C": "Oxygen", "D": "Water"},
        "correct_answer": "A",
        "explanation": "Chlorophyll captures light energy.",
    }]
    observed = {}
    monkeypatch.setattr(quiz_generator, "retrieve_relevant_chunks", lambda **kwargs: [{"text": "Chlorophyll captures light energy.", "filename": "biology.pdf", "page_number": 3}])
    monkeypatch.setattr(quiz_generator, "build_context", lambda chunks: "Chlorophyll captures light energy.")

    def fake_generate_text(prompt):
        observed["prompt"] = prompt
        return json.dumps({"questions": questions})

    monkeypatch.setattr(quiz_generator, "generate_text", fake_generate_text)
    result = quiz_generator.generate_quiz("user-1", "Photosynthesis", 1)

    assert result == questions
    assert "Use ONLY the study material below" in observed["prompt"]
    assert "Photosynthesis" in observed["prompt"]


def test_quiz_generator_rejects_missing_context(monkeypatch):
    monkeypatch.setattr(quiz_generator, "retrieve_relevant_chunks", lambda **kwargs: [])
    with pytest.raises(ValueError, match="No relevant study material"):
        quiz_generator.generate_quiz("user-1", "Photosynthesis", 3)


def test_quiz_evaluator_returns_score_and_explanations():
    questions = [
        {"question": "One plus one?", "correct_answer": "B", "explanation": "It equals two."},
        {"question": "Two plus two?", "correct_answer": "D", "explanation": "It equals four."},
    ]
    result = quiz_evaluator.evaluate_quiz(questions, {"0": "B", "1": "A"})

    assert result["score"] == 1
    assert result["total_questions"] == 2
    assert result["percentage"] == 50
    assert result["results"][0]["is_correct"] is True
    assert result["results"][1]["is_correct"] is False
    assert result["results"][1]["explanation"] == "It equals four."


def test_gemini_provider_passes_prompt_to_configured_client(monkeypatch):
    class FakeModels:
        def generate_content(self, model, contents):
            assert model == gemini_provider.MODEL_NAME
            assert contents == "A grounded prompt"

            class Response:
                text = "Generated response"

            return Response()

    class FakeClient:
        models = FakeModels()

    monkeypatch.setattr(gemini_provider, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(gemini_provider, "get_gemini_client", lambda: FakeClient())
    assert gemini_provider.generate_text("A grounded prompt") == "Generated response"


def test_gemini_provider_requires_api_key(monkeypatch):
    monkeypatch.setattr(gemini_provider, "GEMINI_API_KEY", None)
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY is missing"):
        gemini_provider.get_gemini_client()
