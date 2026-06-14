from typing import List, Optional
from pydantic import BaseModel, Field


class ChapterOutline(BaseModel):
    number: int
    title: str
    summary: str  # 2-3 sentences describing the chapter
    key_events: List[str] = Field(default_factory=list)  # must-happen plot points
    character_focus: List[str] = Field(default_factory=list)  # central characters
    tone: str = ""  # emotional tone for this chapter
    setting_details: str = ""  # where/when
    ends_with: str = ""  # hook, resolution, cliffhanger, revelation, etc.

    def as_prompt_block(self) -> str:
        lines = [
            f"CHAPTER {self.number}: {self.title}",
            f"Summary: {self.summary}",
        ]
        if self.setting_details:
            lines.append(f"Setting: {self.setting_details}")
        if self.tone:
            lines.append(f"Tone: {self.tone}")
        if self.key_events:
            lines.append("Key events that must happen:")
            for ev in self.key_events:
                lines.append(f"  - {ev}")
        if self.character_focus:
            lines.append(f"Central characters: {', '.join(self.character_focus)}")
        if self.ends_with:
            lines.append(f"Chapter ending type: {self.ends_with}")
        return "\n".join(lines)


class Critique(BaseModel):
    overall_score: float  # 1-10
    consistency_score: float  # adherence to story bible
    plot_score: float  # follows chapter outline
    character_score: float  # characters feel true to bible
    prose_score: float  # writing quality
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)
    passes: bool = False  # True when overall_score >= threshold

    def as_prompt_block(self) -> str:
        lines = [
            f"CRITIQUE (score: {self.overall_score}/10, passes: {self.passes})",
            f"Consistency: {self.consistency_score}/10 | Plot: {self.plot_score}/10 | "
            f"Characters: {self.character_score}/10 | Prose: {self.prose_score}/10",
        ]
        if self.weaknesses:
            lines.append("Weaknesses to fix:")
            for w in self.weaknesses:
                lines.append(f"  - {w}")
        if self.suggestions:
            lines.append("Concrete suggestions:")
            for s in self.suggestions:
                lines.append(f"  - {s}")
        return "\n".join(lines)


class Chapter(BaseModel):
    outline: ChapterOutline
    content: str = ""
    summary: str = ""  # 150-200 word compressed summary for future context
    critique: Optional[Critique] = None
    revision_count: int = 0
    final: bool = False
