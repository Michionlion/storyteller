"""Tests for AIClient JSON extraction logic."""
import pytest
from unittest.mock import MagicMock, patch

from workflow.ai_client import AIClient


def make_client() -> AIClient:
    return AIClient(model="test-model", base_url="http://localhost:8080/v1", api_key="test")


class TestJsonExtraction:
    def _extract(self, content: str):
        client = make_client()
        return client._extract_json(content)

    def test_fenced_json_block(self):
        content = 'Here is the result:\n```json\n{"key": "value"}\n```'
        result = self._extract(content)
        assert result == {"key": "value"}

    def test_fenced_json_array(self):
        content = '```json\n[{"a": 1}, {"a": 2}]\n```'
        result = self._extract(content)
        assert isinstance(result, list)
        assert len(result) == 2

    def test_raw_json_object(self):
        content = 'Some preamble.\n{"foo": "bar"}\nSome postamble.'
        result = self._extract(content)
        assert result == {"foo": "bar"}

    def test_raw_json_array(self):
        content = 'Result: [1, 2, 3]'
        result = self._extract(content)
        assert result == [1, 2, 3]

    def test_reasoning_block_stripped(self):
        content = '<think>Let me think about this...</think>\n```json\n{"answer": 42}\n```'
        result = self._extract(content)
        assert result == {"answer": 42}

    def test_plain_fenced_block(self):
        content = '```\n{"plain": true}\n```'
        result = self._extract(content)
        assert result == {"plain": True}

    def test_raises_on_no_json(self):
        content = "This is just plain text with no JSON."
        with pytest.raises(ValueError, match="Could not extract JSON"):
            self._extract(content)

    def test_raises_on_invalid_json(self):
        content = '```json\n{invalid json here\n```'
        with pytest.raises(ValueError, match="Could not extract JSON"):
            self._extract(content)

    def test_nested_json(self):
        content = '```json\n{"outer": {"inner": [1, 2, 3]}}\n```'
        result = self._extract(content)
        assert result["outer"]["inner"] == [1, 2, 3]


class TestTokenEstimate:
    def test_estimate_returns_positive(self):
        client = make_client()
        assert client.estimate_tokens("Hello world") > 0

    def test_empty_string_returns_one(self):
        client = make_client()
        assert client.estimate_tokens("") == 1

    def test_longer_text_higher_estimate(self):
        client = make_client()
        short = client.estimate_tokens("Hi")
        long = client.estimate_tokens("Hello world, this is a much longer piece of text " * 10)
        assert long > short


class TestGenerateRetry:
    def test_retries_on_exception(self):
        client = make_client()
        call_count = 0

        def fake_create(**kwargs):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ConnectionError("network error")
            mock_resp = MagicMock()
            mock_resp.choices[0].message.content = '```json\n{"ok": true}\n```'
            return mock_resp

        with patch.object(client._client.chat.completions, "create", side_effect=fake_create):
            result = client.generate(system="sys", user="usr", expect_json=True)
        assert result == {"ok": True}
        assert call_count == 3

    def test_raises_after_three_failures(self):
        client = make_client()

        def always_fail(**kwargs):
            raise ConnectionError("always fails")

        with patch.object(client._client.chat.completions, "create", side_effect=always_fail):
            with pytest.raises(RuntimeError, match="failed after 3 attempts"):
                client.generate(system="sys", user="usr")

    def test_non_json_mode_returns_string(self):
        client = make_client()
        mock_resp = MagicMock()
        mock_resp.choices[0].message.content = "Plain text response."

        with patch.object(client._client.chat.completions, "create", return_value=mock_resp):
            result = client.generate(system="sys", user="usr", expect_json=False)
        assert result == "Plain text response."
