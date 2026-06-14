from pathlib import Path
from typing import Tuple

from models.chapter import Chapter, ChapterOutline, Critique
from models.project import StoryProject
from workflow.ai_client import AIClient
from workflow.context_manager import ContextManager


def _load_prompt(name: str) -> str:
    return (Path(__file__).parent.parent / "prompts" / f"{name}.md").read_text(encoding="utf-8").strip()


class ChapterCritic:
    """Stage 4: critique a chapter and optionally trigger a rewrite."""

    def __init__(self, client: AIClient, context_manager: ContextManager, min_score: float = 7.0):
        self.client = client
        self.ctx = context_manager
        self.min_score = min_score
        self._critique_prompt = _load_prompt("chapter_critique")
        self._rewrite_prompt = _load_prompt("chapter_rewrite")
        # Patch the threshold into the critique prompt so the model knows it
        self._critique_prompt = self._critique_prompt.replace(
            "PASS_THRESHOLD", str(self.min_score)
        )

    def critique(self, content: str, project: StoryProject, outline: ChapterOutline) -> Critique:
        """Run critique and return a Critique object."""
        system, user = self.ctx.build_critique_prompt(content, project, outline, self._critique_prompt)
        raw = self.client.generate(system=system, user=user, max_tokens=1024, expect_json=True)
        return _parse_critique(raw, self.min_score)

    def rewrite(self, content: str, critique: Critique, project: StoryProject, outline: ChapterOutline) -> str:
        """Rewrite a chapter based on critique feedback."""
        critique_block = critique.as_prompt_block()
        system, user = self.ctx.build_rewrite_prompt(
            content, critique_block, project, outline, self._rewrite_prompt
        )
        new_content = self.client.generate(
            system=system,
            user=user,
            max_tokens=4096,
            expect_json=False,
        )
        return str(new_content).strip()


def _parse_critique(data: dict, min_score: float) -> Critique:
    overall = float(data.get("overall_score", 5.0))
    return Critique(
        overall_score=overall,
        consistency_score=float(data.get("consistency_score", 5.0)),
        plot_score=float(data.get("plot_score", 5.0)),
        character_score=float(data.get("character_score", 5.0)),
        prose_score=float(data.get("prose_score", 5.0)),
        strengths=list(data.get("strengths", [])),
        weaknesses=list(data.get("weaknesses", [])),
        suggestions=list(data.get("suggestions", [])),
        passes=overall >= min_score,
    )
