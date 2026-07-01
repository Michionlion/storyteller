import json
import re
import time
from typing import Any, Optional

from openai import OpenAI


class AIClient:
    """Thin wrapper around the OpenAI-compatible API with robust JSON extraction."""

    def __init__(
        self,
        model: str,
        base_url: str = "http://localhost:8080/v1",
        api_key: str = "local",
        temperature: float = 0.8,
        context_limit: int = 24_000,
    ):
        self.model = model
        self.temperature = temperature
        self.context_limit = context_limit
        self._client = OpenAI(api_key=api_key, base_url=base_url)

    # -------------------------------------------------------------------------
    # Public API
    # -------------------------------------------------------------------------

    def generate(
        self,
        system: str,
        user: str,
        max_tokens: int = 4096,
        expect_json: bool = True,
    ) -> Any:
        """Call the LLM and return parsed JSON (dict or list) or raw text (str).

        If `expect_json` is True, attempts JSON extraction from the response.
        Returns a dict or list on success, or raises ValueError if JSON is
        expected but cannot be parsed after all retries.
        If `expect_json` is False, returns raw string content.
        """
        content = self._call_with_retry(system, user, max_tokens)
        if not expect_json:
            return content
        return self._extract_json(content)

    def estimate_tokens(self, text: str) -> int:
        """Rough token count: ~4 characters per token."""
        return max(1, len(text) // 4)

    # -------------------------------------------------------------------------
    # Internal helpers
    # -------------------------------------------------------------------------

    def _call_with_retry(self, system: str, user: str, max_tokens: int) -> str:
        last_exc: Optional[Exception] = None
        for attempt in range(3):
            try:
                resp = self._client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    max_tokens=max_tokens,
                    temperature=self.temperature,
                )
                content = resp.choices[0].message.content or ""
                return content
            except Exception as exc:
                last_exc = exc
                if attempt < 2:
                    time.sleep(2 ** attempt)  # 1s, 2s
        raise RuntimeError(f"LLM call failed after 3 attempts: {last_exc}") from last_exc

    def _extract_json(self, content: str) -> Any:
        # 1. Prefer fenced ```json ... ``` blocks
        m = re.search(r"```json\s*(.*?)\s*```", content, re.DOTALL)
        if m:
            candidate = m.group(1)
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                pass

        # 2. Strip any <think>...</think> or reasoning blocks then retry
        stripped = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL)
        m = re.search(r"```json\s*(.*?)\s*```", stripped, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(1))
            except json.JSONDecodeError:
                pass

        # 3. Any fenced block (``` ... ```)
        m = re.search(r"```\s*(.*?)\s*```", stripped, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(1))
            except json.JSONDecodeError:
                pass

        # 4. Scan for raw JSON objects/arrays by trying raw_decode from each
        #    opening bracket position — more robust than greedy regex which can
        #    over-match across multiple JSON-looking segments.
        decoder = json.JSONDecoder()
        for start_char in ("[", "{"):
            idx = 0
            while True:
                pos = stripped.find(start_char, idx)
                if pos == -1:
                    break
                try:
                    obj, _ = decoder.raw_decode(stripped, pos)
                    return obj
                except json.JSONDecodeError:
                    idx = pos + 1

        raise ValueError(f"Could not extract JSON from response:\n{content[:500]}")
