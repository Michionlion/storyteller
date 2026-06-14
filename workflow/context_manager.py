from pathlib import Path
from typing import Optional

from models.story_bible import StoryBible
from models.chapter import ChapterOutline
from models.project import StoryProject
from workflow.ai_client import AIClient


def _load_prompt(name: str) -> str:
    path = Path(__file__).parent.parent / "prompts" / f"{name}.md"
    return path.read_text(encoding="utf-8").strip()


class ContextManager:
    """Assembles LLM prompt payloads that stay within the token budget."""

    def __init__(self, client: AIClient, context_limit: int = 24_000):
        self.client = client
        self.context_limit = context_limit
        # Reserve headroom for the model's output
        self._output_reserve = 6_000  # tokens reserved for generation
        self._input_budget = context_limit - self._output_reserve

    # -------------------------------------------------------------------------
    # Budget helpers
    # -------------------------------------------------------------------------

    def available_for_summaries(
        self,
        system: str,
        instruction: str,
        bible_block: str,
        outline_block: str,
        extra: str = "",
    ) -> int:
        """Estimate how many tokens are left for rolling chapter summaries."""
        fixed_cost = sum(
            self.client.estimate_tokens(t)
            for t in (system, instruction, bible_block, outline_block, extra)
        )
        return max(0, self._input_budget - fixed_cost)

    # -------------------------------------------------------------------------
    # Prompt builders
    # -------------------------------------------------------------------------

    def build_writing_prompt(
        self,
        project: StoryProject,
        outline: ChapterOutline,
        prompt_template: str,
    ) -> tuple[str, str]:
        """Return (system, user) for a chapter-writing call."""
        bible_block = project.get_bible_summary()
        outline_block = outline.as_prompt_block()
        ending_block = project.get_last_chapter_ending(outline.number)

        summary_budget = self.available_for_summaries(
            system="",
            instruction=prompt_template,
            bible_block=bible_block,
            outline_block=outline_block,
            extra=ending_block,
        )

        summaries_block = project.get_previous_summaries(outline.number, summary_budget)

        system = (
            "You are a skilled fiction writer. Write immersive, detailed prose. "
            "Follow the story bible and chapter outline exactly. "
            "Do not add a chapter heading or number — begin with the prose directly."
        )

        user_parts = [
            "=== STORY BIBLE ===",
            bible_block,
            "",
            "=== PREVIOUS CHAPTER SUMMARIES ===",
            summaries_block if summaries_block else "(This is the first chapter.)",
        ]
        if ending_block:
            user_parts += ["", "=== END OF PREVIOUS CHAPTER ===", ending_block]
        user_parts += [
            "",
            "=== THIS CHAPTER'S OUTLINE ===",
            outline_block,
            "",
            "=== INSTRUCTIONS ===",
            prompt_template,
        ]
        return system, "\n".join(user_parts)

    def build_critique_prompt(
        self,
        chapter_content: str,
        project: StoryProject,
        outline: ChapterOutline,
        prompt_template: str,
    ) -> tuple[str, str]:
        """Return (system, user) for a chapter-critique call."""
        system = (
            "You are a rigorous story editor. Evaluate the chapter against the "
            "story bible and the chapter outline. Be specific and constructive."
        )
        user_parts = [
            "=== STORY BIBLE ===",
            project.get_bible_summary(),
            "",
            "=== CHAPTER OUTLINE ===",
            outline.as_prompt_block(),
            "",
            "=== CHAPTER TEXT ===",
            chapter_content,
            "",
            "=== INSTRUCTIONS ===",
            prompt_template,
        ]
        return system, "\n".join(user_parts)

    def build_rewrite_prompt(
        self,
        chapter_content: str,
        critique_block: str,
        project: StoryProject,
        outline: ChapterOutline,
        prompt_template: str,
    ) -> tuple[str, str]:
        """Return (system, user) for a chapter-rewrite call."""
        bible_block = project.get_bible_summary()
        outline_block = outline.as_prompt_block()
        ending_block = project.get_last_chapter_ending(outline.number)

        summary_budget = self.available_for_summaries(
            system="",
            instruction=prompt_template,
            bible_block=bible_block,
            outline_block=outline_block,
            extra=chapter_content + critique_block + ending_block,
        )
        summaries_block = project.get_previous_summaries(outline.number, summary_budget)

        system = (
            "You are a skilled fiction writer revising a chapter. "
            "Address every weakness and suggestion from the critique. "
            "Keep what the critique praised. Stay true to the story bible and outline."
        )
        user_parts = [
            "=== STORY BIBLE ===",
            bible_block,
            "",
            "=== PREVIOUS CHAPTER SUMMARIES ===",
            summaries_block if summaries_block else "(This is the first chapter.)",
        ]
        if ending_block:
            user_parts += ["", "=== END OF PREVIOUS CHAPTER ===", ending_block]
        user_parts += [
            "",
            "=== CHAPTER OUTLINE ===",
            outline_block,
            "",
            "=== ORIGINAL CHAPTER (needs revision) ===",
            chapter_content,
            "",
            "=== CRITIQUE ===",
            critique_block,
            "",
            "=== INSTRUCTIONS ===",
            prompt_template,
        ]
        return system, "\n".join(user_parts)

    def build_summary_prompt(self, chapter_content: str, outline: ChapterOutline) -> tuple[str, str]:
        system = (
            "You are a story editor. Write a concise summary of the chapter provided. "
            "The summary will be used as context for writing later chapters."
        )
        user = (
            f"Summarize chapter {outline.number} '{outline.title}' in 150-200 words. "
            "Capture: what happened, how characters changed, what plot threads advanced or resolved, "
            "and how the chapter ended. Write in third-person past tense. "
            "Return ONLY the summary text, no labels or headings.\n\n"
            f"CHAPTER TEXT:\n{chapter_content}"
        )
        return system, user
