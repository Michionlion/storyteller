"""Integration test — requires a live local LLM server.

Run with: STORYTELLER_INTEGRATION=1 pytest tests/test_integration.py -v -s

Configure the endpoint via environment variables:
  STORYTELLER_BASE_URL   (default: http://localhost:8080/v1)
  STORYTELLER_MODEL      (default: local)
  STORYTELLER_API_KEY    (default: local)
"""
import os
import pytest

from models.story_bible import StoryBible
from workflow.ai_client import AIClient
from workflow.idea_generator import IdeaGenerator


BASE_URL = os.environ.get("STORYTELLER_BASE_URL", "http://localhost:8080/v1")
MODEL = os.environ.get("STORYTELLER_MODEL", "local")
API_KEY = os.environ.get("STORYTELLER_API_KEY", "local")

# Skip unless STORYTELLER_INTEGRATION is explicitly set to a non-zero value
pytestmark = pytest.mark.skipif(
    os.environ.get("STORYTELLER_INTEGRATION", "0").strip().lower() in ("0", "", "false", "no"),
    reason="Set STORYTELLER_INTEGRATION=1 to run integration tests",
)


@pytest.fixture(scope="module")
def client():
    return AIClient(model=MODEL, base_url=BASE_URL, api_key=API_KEY, temperature=0.7)


def test_ai_client_basic_call(client):
    """Verify the API endpoint responds."""
    result = client.generate(
        system="You are a helpful assistant.",
        user="Say 'hello' and nothing else.",
        max_tokens=20,
        expect_json=False,
    )
    assert isinstance(result, str)
    assert len(result) > 0


def test_idea_generator_returns_three_bibles(client):
    """Verify IdeaGenerator produces 3 valid StoryBible objects."""
    generator = IdeaGenerator(client=client)
    bibles = generator.generate(seed="a detective story in a haunted city")
    assert len(bibles) == 3
    for bible in bibles:
        assert isinstance(bible, StoryBible)
        assert len(bible.title) > 0
        assert len(bible.logline) > 0
        assert len(bible.characters) >= 2
        assert 8 <= bible.chapter_count <= 12
