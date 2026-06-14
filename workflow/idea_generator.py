from pathlib import Path
from typing import List, Optional

from models.story_bible import Character, StoryBible, WorldDetail
from workflow.ai_client import AIClient


def _load_prompt(name: str) -> str:
    return (Path(__file__).parent.parent / "prompts" / f"{name}.md").read_text(encoding="utf-8").strip()


class IdeaGenerator:
    """Stage 1: generate 3 story bibles from an optional seed."""

    def __init__(self, client: AIClient):
        self.client = client
        self._prompt = _load_prompt("idea_generation")

    def generate(self, seed: Optional[str] = None) -> List[StoryBible]:
        system = (
            "You are a creative story concept designer. "
            "Generate rich, distinct story ideas as structured JSON. "
            "Always wrap JSON in ```json ... ``` fences."
        )
        user_parts = [self._prompt]
        if seed:
            user_parts.insert(0, f"Use this as inspiration (don't copy it literally): {seed}\n")
        user = "\n".join(user_parts)

        raw = self.client.generate(system=system, user=user, max_tokens=4096, expect_json=True)

        # raw should be a list of dicts
        if isinstance(raw, dict):
            # Some models wrap the array: {"stories": [...]}
            for key in ("stories", "ideas", "bibles", "items"):
                if key in raw and isinstance(raw[key], list):
                    raw = raw[key]
                    break
            else:
                raise ValueError(f"Expected a JSON array of story ideas, got dict with keys: {list(raw.keys())}")

        if not isinstance(raw, list):
            raise ValueError(f"Expected a JSON array, got: {type(raw)}")

        bibles: List[StoryBible] = []
        for item in raw[:3]:  # take at most 3
            bibles.append(_parse_bible(item))

        if len(bibles) < 3:
            raise ValueError(f"Expected 3 story ideas, got {len(bibles)}")

        return bibles


def _parse_bible(data: dict) -> StoryBible:
    characters = [
        Character(
            name=c.get("name", "Unknown"),
            role=c.get("role", "supporting"),
            description=c.get("description", ""),
            motivation=c.get("motivation", ""),
            arc=c.get("arc", ""),
            voice_notes=c.get("voice_notes", ""),
        )
        for c in data.get("characters", [])
    ]
    world_details = [
        WorldDetail(
            name=wd.get("name", ""),
            description=wd.get("description", ""),
        )
        for wd in data.get("world_details", [])
    ]
    return StoryBible(
        title=data.get("title", "Untitled"),
        logline=data.get("logline", ""),
        genre=data.get("genre", ""),
        tone=data.get("tone", ""),
        setting=data.get("setting", ""),
        world_details=world_details,
        characters=characters,
        central_conflict=data.get("central_conflict", ""),
        stakes=data.get("stakes", ""),
        themes=data.get("themes", []),
        story_structure=data.get("story_structure", "three-act"),
        chapter_count=int(data.get("chapter_count", 10)),
        act_breakdown=data.get("act_breakdown", []),
    )
