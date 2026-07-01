"""Unit tests for Pydantic models."""
import json
import tempfile
from pathlib import Path

import pytest

from models.story_bible import Character, StoryBible, WorldDetail
from models.chapter import Chapter, ChapterOutline, Critique
from models.project import StoryProject


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def make_bible() -> StoryBible:
    return StoryBible(
        title="The Glass Archive",
        logline="A disgraced archivist must recover stolen memories before the empire erases all history.",
        genre="Fantasy",
        tone="dark",
        setting="A vast crystalline city built on the bones of forgotten civilisations.",
        world_details=[
            WorldDetail(name="Memory Crystals", description="Emotions can be stored in crystal shards."),
            WorldDetail(name="The Archive", description="A forbidden library beneath the city."),
        ],
        characters=[
            Character(
                name="Mira",
                role="protagonist",
                description="A sharp-eyed woman with ink-stained hands.",
                motivation="Recover her erased memories.",
                arc="Learns that forgetting can be a choice, not a punishment.",
                voice_notes="Clipped sentences, distrusts flowery language.",
            ),
            Character(
                name="The Overseer",
                role="antagonist",
                description="A tall figure who never shows their face.",
                motivation="Maintain the empire's curated version of history.",
                arc="Revealed to be a former archivist who chose to forget.",
                voice_notes="Formal, uses passive voice, never says 'I'.",
            ),
        ],
        central_conflict="Mira must break into the forbidden archive to recover stolen memories before the Overseer destroys them.",
        stakes="If she fails, an entire generation's history is permanently erased.",
        themes=["Memory and identity", "The cost of truth"],
        story_structure="three-act",
        chapter_count=10,
        act_breakdown=[
            "Mira discovers her memories were stolen.",
            "She infiltrates the Archive, facing allies and traps.",
            "Confrontation with the Overseer; the truth about the forgetting.",
        ],
    )


def make_outline(n: int = 1) -> ChapterOutline:
    return ChapterOutline(
        number=n,
        title="The Missing Hours",
        summary="Mira wakes with a gap in her memory and begins investigating.",
        key_events=["Mira notices the gap", "She finds a crystal shard", "She meets her contact"],
        character_focus=["Mira"],
        tone="unsettling",
        setting_details="Mira's apartment in the Lower Quarter, dawn.",
        ends_with="cliffhanger",
    )


def make_critique(passes: bool = True) -> Critique:
    return Critique(
        overall_score=7.5 if passes else 5.0,
        consistency_score=8.0,
        plot_score=7.0,
        character_score=8.0,
        prose_score=7.0,
        strengths=["Strong atmosphere", "Clear character voice"],
        weaknesses=[] if passes else ["Missing key event: crystal shard not introduced"],
        suggestions=[] if passes else ["Add the crystal shard discovery in the opening scene"],
        passes=passes,
    )


# ---------------------------------------------------------------------------
# StoryBible tests
# ---------------------------------------------------------------------------

class TestStoryBible:
    def test_compact_summary_contains_title(self):
        bible = make_bible()
        summary = bible.compact_summary()
        assert "The Glass Archive" in summary

    def test_compact_summary_contains_characters(self):
        bible = make_bible()
        summary = bible.compact_summary()
        assert "Mira" in summary
        assert "The Overseer" in summary

    def test_compact_summary_contains_world_details(self):
        bible = make_bible()
        summary = bible.compact_summary()
        assert "Memory Crystals" in summary

    def test_compact_summary_contains_themes(self):
        bible = make_bible()
        summary = bible.compact_summary()
        assert "Memory and identity" in summary

    def test_serialise_roundtrip(self):
        bible = make_bible()
        data = bible.model_dump()
        restored = StoryBible.model_validate(data)
        assert restored.title == bible.title
        assert len(restored.characters) == 2
        assert len(restored.world_details) == 2


# ---------------------------------------------------------------------------
# ChapterOutline tests
# ---------------------------------------------------------------------------

class TestChapterOutline:
    def test_as_prompt_block_has_chapter_number(self):
        outline = make_outline(3)
        block = outline.as_prompt_block()
        assert "CHAPTER 3" in block

    def test_as_prompt_block_has_key_events(self):
        outline = make_outline()
        block = outline.as_prompt_block()
        assert "crystal shard" in block.lower()

    def test_serialise_roundtrip(self):
        outline = make_outline()
        data = outline.model_dump()
        restored = ChapterOutline.model_validate(data)
        assert restored.number == outline.number
        assert restored.key_events == outline.key_events


# ---------------------------------------------------------------------------
# Critique tests
# ---------------------------------------------------------------------------

class TestCritique:
    def test_passes_when_score_high(self):
        c = make_critique(passes=True)
        assert c.passes is True
        assert c.overall_score >= 7.0

    def test_fails_when_score_low(self):
        c = make_critique(passes=False)
        assert c.passes is False

    def test_as_prompt_block_contains_score(self):
        c = make_critique(passes=True)
        block = c.as_prompt_block()
        assert "7.5" in block

    def test_as_prompt_block_contains_weaknesses(self):
        c = make_critique(passes=False)
        block = c.as_prompt_block()
        assert "crystal shard" in block.lower()


# ---------------------------------------------------------------------------
# Chapter tests
# ---------------------------------------------------------------------------

class TestChapter:
    def test_default_not_final(self):
        ch = Chapter(outline=make_outline())
        assert ch.final is False
        assert ch.content == ""
        assert ch.revision_count == 0

    def test_serialise_with_critique(self):
        ch = Chapter(
            outline=make_outline(),
            content="The morning light fell grey through cracked glass.",
            summary="Mira discovers her memories are missing.",
            critique=make_critique(),
            revision_count=1,
            final=True,
        )
        data = ch.model_dump()
        restored = Chapter.model_validate(data)
        assert restored.final is True
        assert restored.critique is not None
        assert restored.critique.overall_score == 7.5


# ---------------------------------------------------------------------------
# StoryProject tests
# ---------------------------------------------------------------------------

class TestStoryProject:
    def _make_project(self) -> StoryProject:
        bible = make_bible()
        outlines = [make_outline(i) for i in range(1, 4)]
        chapters = []
        for i, o in enumerate(outlines[:2]):
            chapters.append(Chapter(
                outline=o,
                content=f"Chapter {i+1} prose.",
                summary=f"Summary of chapter {i+1}.",
                final=True,
            ))
        return StoryProject(bible=bible, chapter_outlines=outlines, chapters=chapters)

    def test_next_chapter_to_write(self):
        project = self._make_project()
        nxt = project.next_chapter_to_write()
        assert nxt is not None
        assert nxt.number == 3

    def test_is_not_complete_with_missing_chapters(self):
        project = self._make_project()
        assert not project.is_complete()

    def test_is_complete_when_all_written(self):
        project = self._make_project()
        outline = project.chapter_outlines[2]
        project.chapters.append(Chapter(outline=outline, content="...", summary="...", final=True))
        assert project.is_complete()

    def test_get_previous_summaries_ordering(self):
        project = self._make_project()
        summaries = project.get_previous_summaries(before_chapter=3, token_budget=10_000)
        assert "Summary of chapter 1" in summaries
        assert "Summary of chapter 2" in summaries

    def test_get_previous_summaries_budget_respected(self):
        project = self._make_project()
        # Very tight budget — should get fewer summaries
        summaries = project.get_previous_summaries(before_chapter=3, token_budget=10)
        # At most one short entry should fit
        assert len(summaries) < 1000

    def test_get_last_chapter_ending(self):
        project = self._make_project()
        project.chapters[0].content = " ".join(["word"] * 500)
        ending = project.get_last_chapter_ending(before_chapter=2)
        words = ending.split()
        assert len(words) <= 410  # 400 words + header line words

    def test_save_and_load(self):
        project = self._make_project()
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "project.json"
            project.save(path)
            assert path.exists()
            loaded = StoryProject.load(path)
            assert loaded.bible.title == project.bible.title
            assert len(loaded.chapters) == len(project.chapters)
            assert len(loaded.chapter_outlines) == len(project.chapter_outlines)

    def test_get_bible_summary(self):
        project = self._make_project()
        summary = project.get_bible_summary()
        assert "The Glass Archive" in summary
