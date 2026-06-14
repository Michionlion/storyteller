from pathlib import Path

from models.chapter import Chapter, ChapterOutline
from models.project import StoryProject
from workflow.ai_client import AIClient
from workflow.context_manager import ContextManager


def _load_prompt(name: str) -> str:
    return (Path(__file__).parent.parent / "prompts" / f"{name}.md").read_text(encoding="utf-8").strip()


class ChapterWriter:
    """Stage 3: write the prose for a single chapter."""

    def __init__(self, client: AIClient, context_manager: ContextManager):
        self.client = client
        self.ctx = context_manager
        self._write_prompt = _load_prompt("chapter_writing")

    def write(self, project: StoryProject, outline: ChapterOutline) -> str:
        """Generate chapter prose. Returns the raw text."""
        system, user = self.ctx.build_writing_prompt(project, outline, self._write_prompt)
        content = self.client.generate(
            system=system,
            user=user,
            max_tokens=4096,
            expect_json=False,
        )
        return str(content).strip()

    def summarize(self, project: StoryProject, outline: ChapterOutline, content: str) -> str:
        """Generate a compressed summary of a finished chapter."""
        system, user = self.ctx.build_summary_prompt(content, outline)
        summary = self.client.generate(
            system=system,
            user=user,
            max_tokens=512,
            expect_json=False,
        )
        return str(summary).strip()
