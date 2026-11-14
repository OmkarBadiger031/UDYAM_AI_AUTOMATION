"""Tests for the AI extractor (offline, no API key required)."""

from ai.extractor import Extractor, _safe_parse_json


def test_safe_parse_json_valid():
    result = _safe_parse_json('{"a": 1, "b": "x"}')
    assert result == {"a": 1, "b": "x"}


def test_safe_parse_json_with_markdown():
    text = "```json\n{\"a\": 1}\n```"
    result = _safe_parse_json(text)
    assert result == {"a": 1}


def test_safe_parse_json_invalid():
    result = _safe_parse_json("not json at all")
    assert result is None


def test_safe_parse_json_none():
    assert _safe_parse_json(None) is None


def test_safe_parse_json_extra_prose():
    text = "Here is the result: {\"name\": \"Test\", \"value\": 42} end."
    result = _safe_parse_json(text)
    assert result == {"name": "Test", "value": 42}


def test_extractor_empty_text():
    extractor = Extractor()
    result = extractor.extract("")
    assert result.success is False
    assert result.error is not None


def test_extractor_whitespace_text():
    extractor = Extractor()
    result = extractor.extract("   \n  \n")
    assert result.success is False

def test_extractor_sends_only_redacted_text_to_gemini():
    class FakeGeminiClient:
        def __init__(self):
            self.received_prompt = None

        def is_available(self):
            return True

        def generate_text(self, prompt):
            self.received_prompt = prompt
            return "{}"

    client = FakeGeminiClient()
    extractor = Extractor(client=client)

    result = extractor.extract(
        "PAN: ABCDE1234F. Aadhaar: 1234 5678 9012."
    )

    assert result.success is True
    assert client.received_prompt is not None
    assert "ABCDE1234F" not in client.received_prompt
    assert "1234 5678 9012" not in client.received_prompt
    assert "PAN_REDACTED" in client.received_prompt
    assert "AADHAAR_REDACTED" in client.received_prompt
