import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from .chapter import Chapter, ChapterOutline
from .story_bible import StoryBible


class StoryProject(BaseModel):
    bible: StoryBible
    chapter_outlines: List[ChapterOutline] = Field(default_factory=list)
    chapters: List[Chapter] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    # -------------------------------------------------------------------------
    # Persistence
    # -------------------------------------------------------------------------

    def save(self, path: str | Path) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.model_dump(), f, indent=2, ensure_ascii=False)

    @classmethod
    def load(cls, path: str | Path) -> "StoryProject":
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return cls.model_validate(data)

    # -------------------------------------------------------------------------
    # Context helpers
    # -------------------------------------------------------------------------

    def get_bible_summary(self) -> str:
        return self.bible.compact_summary()

    def get_previous_summaries(self, before_chapter: int, token_budget: int) -> str:
        """Return summaries of chapters that precede `before_chapter`, newest-first
        trimmed to fit within `token_budget` estimated tokens."""
        relevant = [
            ch for ch in self.chapters
            if ch.outline.number < before_chapter and ch.summary
        ]
        # Include newest summaries first (more relevant), trim to budget
        relevant.sort(key=lambda c: c.outline.number, reverse=True)
        parts: List[str] = []
        used = 0
        for ch in relevant:
            block = f"[Chapter {ch.outline.number} — {ch.outline.title}]\n{ch.summary}"
            cost = len(block) // 4  # ~4 chars per token estimate
            if used + cost > token_budget:
                break
            parts.append(block)
            used += cost
        # Return in chronological order
        parts.reverse()
        return "\n\n".join(parts) if parts else ""

    def get_last_chapter_ending(self, before_chapter: int) -> str:
        """Return the last ~400 words of the preceding chapter for continuity."""
        preceding = [
            ch for ch in self.chapters
            if ch.outline.number == before_chapter - 1 and ch.content
        ]
        if not preceding:
            return ""
        content = preceding[0].content
        words = content.split()
        tail = " ".join(words[-400:]) if len(words) > 400 else content
        return f"[End of previous chapter]\n{tail}"

    def next_chapter_to_write(self) -> Optional[ChapterOutline]:
        """Return the first outline that doesn't yet have a final chapter."""
        written_final = {ch.outline.number for ch in self.chapters if ch.final}
        for outline in self.chapter_outlines:
            if outline.number not in written_final:
                return outline
        return None

    def is_complete(self) -> bool:
        if not self.chapter_outlines:
            return False
        outline_numbers = {o.number for o in self.chapter_outlines}
        final_numbers = {ch.outline.number for ch in self.chapters if ch.final}
        return outline_numbers == final_numbers
