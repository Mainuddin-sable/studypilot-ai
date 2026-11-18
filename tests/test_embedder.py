
from backend.embeddings import embedder


def test_generate_embeddings_rejects_empty_list():
    try:
        embedder.generate_embeddings([])
        assert False, "Expected ValueError"
    except ValueError as error:
        assert "cannot be empty" in str(error)


def test_generate_embeddings_rejects_invalid_text():
    invalid_inputs = [
        [""],
        ["   "],
        [None],
        [123]
    ]

    for texts in invalid_inputs:
        try:
            embedder.generate_embeddings(texts)
            assert False, "Expected ValueError"
        except ValueError as error:
            assert "non-empty string" in str(error)


def test_generate_embeddings_returns_vectors(monkeypatch):

    class FakeModel:
        def encode(self, texts, **kwargs):
            assert texts == ["Machine learning"]
            assert kwargs["normalize_embeddings"] is True
            assert kwargs["convert_to_numpy"] is True

            return FakeArray()

    class FakeArray:
        def tolist(self):
            return [[0.1, 0.2, 0.3]]

    monkeypatch.setattr(
        embedder,
        "get_embedding_model",
        lambda: FakeModel()
    )

    result = embedder.generate_embeddings(
        ["Machine learning"]
    )

    assert result == [[0.1, 0.2, 0.3]]
