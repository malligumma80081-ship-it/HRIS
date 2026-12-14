
import pytest

from backend.services.llm_service import OllamaService


def test_json_parser():
    result = OllamaService.parse_json(
        '{"summary": "Test summary", "findings": []}'
    )

    assert result["summary"] == "Test summary"


def test_invalid_json():
    with pytest.raises(ValueError):
        OllamaService.parse_json(
            "This is not JSON"
        )


def test_non_object_json():
    with pytest.raises(ValueError):
        OllamaService.parse_json(
            '["not", "an", "object"]'
        )


@pytest.mark.integration
def test_ollama_connection():
    service = OllamaService()

    result = service.generate(
        "Reply with exactly the word HEALTHY."
    )

    assert isinstance(result, str)
    assert len(result) > 0
