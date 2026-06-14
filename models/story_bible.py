from typing import List
from pydantic import BaseModel, Field


class Character(BaseModel):
    name: str
    role: str  # protagonist, antagonist, supporting
    description: str
    motivation: str
    arc: str  # how they change over the course of the story
    voice_notes: str = ""  # speech patterns, quirks, speech style


class WorldDetail(BaseModel):
    name: str  # e.g. "Magic System", "Political Structure"
    description: str


class StoryBible(BaseModel):
    title: str
    logline: str  # one-sentence premise
    genre: str
    tone: str  # dark, hopeful, gritty, comedic, epic, intimate, etc.
    setting: str  # time period and world overview
    world_details: List[WorldDetail] = Field(default_factory=list)
    characters: List[Character] = Field(default_factory=list)
    central_conflict: str
    stakes: str  # what happens if the protagonist fails
    themes: List[str] = Field(default_factory=list)
    story_structure: str  # 3-act, hero's journey, in medias res, etc.
    chapter_count: int = 10
    act_breakdown: List[str] = Field(default_factory=list)

    def compact_summary(self) -> str:
        """Return a terse text representation for use inside prompts."""
        lines = [
            f"TITLE: {self.title}",
            f"LOGLINE: {self.logline}",
            f"GENRE: {self.genre} | TONE: {self.tone}",
            f"SETTING: {self.setting}",
        ]
        if self.world_details:
            lines.append("WORLD DETAILS:")
            for wd in self.world_details:
                lines.append(f"  - {wd.name}: {wd.description}")
        if self.characters:
            lines.append("CHARACTERS:")
            for ch in self.characters:
                lines.append(
                    f"  - {ch.name} ({ch.role}): {ch.description} | "
                    f"Motivation: {ch.motivation} | Arc: {ch.arc}"
                )
                if ch.voice_notes:
                    lines.append(f"    Voice: {ch.voice_notes}")
        lines.append(f"CENTRAL CONFLICT: {self.central_conflict}")
        lines.append(f"STAKES: {self.stakes}")
        if self.themes:
            lines.append(f"THEMES: {', '.join(self.themes)}")
        lines.append(f"STRUCTURE: {self.story_structure} ({self.chapter_count} chapters)")
        if self.act_breakdown:
            lines.append("ACT BREAKDOWN:")
            for i, act in enumerate(self.act_breakdown, 1):
                lines.append(f"  Act {i}: {act}")
        return "\n".join(lines)
