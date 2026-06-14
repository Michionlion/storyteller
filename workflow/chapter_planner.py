from pathlib import Path
from typing import List

from models.chapter import ChapterOutline
from models.story_bible import StoryBible
from workflow.ai_client import AIClient


def _load_prompt(name: str) -> str:
    return (Path(__file__).parent.parent / "prompts" / f"{name}.md").read_text(encoding="utf-8").strip()


class ChapterPlanner:
    """Stage 2: break a story bible into a chapter-by-chapter outline."""

    def __init__(self, client: AIClient):
        self.client = client
        self._prompt = _load_prompt("chapter_planning")

    def plan(self, bible: StoryBible) -> List[ChapterOutline]:
        system = (
            "You are a story structure expert. Create a detailed chapter outline. "
            "Always wrap JSON in ```json ... ``` fences."
        )
        user = (
            f"{bible.compact_summary()}\n\n"
            f"=== INSTRUCTIONS ===\n{self._prompt}"
        )

        raw = self.client.generate(system=system, user=user, max_tokens=4096, expect_json=True)

        # Unwrap if nested
        if isinstance(raw, dict):
            for key in ("chapters", "outline", "items"):
                if key in raw and isinstance(raw[key], list):
                    raw = raw[key]
                    break
            else:
                raise ValueError(f"Expected a JSON array of chapters, got dict with keys: {list(raw.keys())}")

        if not isinstance(raw, list):
            raise ValueError(f"Expected a JSON array, got: {type(raw)}")

        outlines: List[ChapterOutline] = []
        for i, item in enumerate(raw, 1):
            outlines.append(_parse_outline(item, default_number=i))

        # Reject wildly wrong counts; callers should reconcile small differences
        expected = bible.chapter_count
        if abs(len(outlines) - expected) > 3:
            raise ValueError(
                f"Got {len(outlines)} chapters but bible specifies {expected}. "
                "Try regenerating."
            )

        return outlines


def _parse_outline(data: dict, default_number: int = 1) -> ChapterOutline:
    return ChapterOutline(
        number=int(data.get("number", default_number)),
        title=data.get("title", f"Chapter {default_number}"),
        summary=data.get("summary", ""),
        key_events=data.get("key_events", []),
        character_focus=data.get("character_focus", []),
        tone=data.get("tone", ""),
        setting_details=data.get("setting_details", ""),
        ends_with=data.get("ends_with", ""),
    )
