#!/usr/bin/env python3
"""
Storyteller — automated story generation harness.

Workflow:
  1. Generate 3 story bibles
  2. User selects one
  3. Generate chapter-by-chapter outline
  4. Iteratively write + critique + rewrite each chapter
  5. Export finished story as markdown
"""

import argparse
import sys
import textwrap
from pathlib import Path

from models.project import StoryProject
from models.story_bible import StoryBible
from workflow.ai_client import AIClient
from workflow.chapter_critic import ChapterCritic
from workflow.chapter_planner import ChapterPlanner
from workflow.chapter_writer import ChapterWriter
from workflow.context_manager import ContextManager
from workflow.idea_generator import IdeaGenerator


# ---------------------------------------------------------------------------
# CLI helpers
# ---------------------------------------------------------------------------

def _print_divider(char: str = "─", width: int = 70) -> None:
    print(char * width)


def _print_bible_summary(idx: int, bible: StoryBible) -> None:
    _print_divider()
    print(f"  [{idx}] {bible.title}")
    print(f"      Genre: {bible.genre} | Tone: {bible.tone}")
    print(f"      {bible.logline}")
    print(f"      Setting: {bible.setting[:120]}{'...' if len(bible.setting) > 120 else ''}")
    chars = ", ".join(c.name for c in bible.characters)
    print(f"      Characters: {chars}")
    print(f"      {bible.chapter_count} chapters")


def _ask_selection(prompt: str, valid: set) -> str:
    while True:
        try:
            answer = input(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            print("\nAborted.")
            sys.exit(0)
        if answer in valid:
            return answer
        print(f"  Please enter one of: {', '.join(sorted(valid))}")


def _wrap(text: str, width: int = 70, indent: str = "  ") -> str:
    return textwrap.fill(text, width=width, initial_indent=indent, subsequent_indent=indent)


# ---------------------------------------------------------------------------
# Workflow stages
# ---------------------------------------------------------------------------

def stage_generate_ideas(
    generator: IdeaGenerator,
    project_path: Path,
    seed: str | None,
) -> StoryBible:
    print("\n[Stage 1] Generating 3 story ideas …")
    bibles = generator.generate(seed=seed)
    print("\n  Here are your 3 story ideas:\n")
    for i, bible in enumerate(bibles, 1):
        _print_bible_summary(i, bible)
    _print_divider()

    choice = _ask_selection("\nSelect a story idea [1/2/3]: ", {"1", "2", "3"})
    chosen = bibles[int(choice) - 1]

    print(f"\n  Selected: {chosen.title}")
    print(_wrap(chosen.logline))

    # Persist so we can resume if planning crashes
    project = StoryProject(bible=chosen)
    project.save(project_path)
    return chosen


def stage_plan_chapters(
    planner: ChapterPlanner,
    project: StoryProject,
    project_path: Path,
) -> None:
    print(f"\n[Stage 2] Planning {project.bible.chapter_count} chapters …")
    outlines = planner.plan(project.bible)
    project.chapter_outlines = outlines
    # Reconcile so is_complete() checks against the actual outline count
    if len(outlines) != project.bible.chapter_count:
        print(
            f"  Note: model returned {len(outlines)} chapters "
            f"(bible specified {project.bible.chapter_count}). "
            "Using actual count."
        )
        project.bible.chapter_count = len(outlines)

    print(f"\n  Chapter outline ({len(outlines)} chapters):")
    for o in outlines:
        print(f"    Ch {o.number:>2}: {o.title}")
        print(f"          {o.summary[:100]}{'…' if len(o.summary) > 100 else ''}")

    project.save(project_path)
    print("  Outline saved.")


def stage_write_chapters(
    writer: ChapterWriter,
    critic: ChapterCritic,
    project: StoryProject,
    project_path: Path,
    max_rewrites: int,
    skip_critique: bool,
) -> None:
    total = len(project.chapter_outlines)
    print(f"\n[Stage 3] Writing {total} chapters …")

    while True:
        outline = project.next_chapter_to_write()
        if outline is None:
            break

        print(f"\n  ── Chapter {outline.number}/{total}: {outline.title} ──")

        # --- Write ---
        print("  Writing …", end=" ", flush=True)
        content = writer.write(project, outline)
        word_count = len(content.split())
        print(f"{word_count} words")

        revision_count = 0
        final_content = content
        last_critique = None

        if not skip_critique:
            # --- Critique loop ---
            for attempt in range(max_rewrites + 1):
                print(f"  Critiquing (attempt {attempt + 1}) …", end=" ", flush=True)
                critique = critic.critique(final_content, project, outline)
                last_critique = critique
                print(
                    f"score {critique.overall_score:.1f}/10 "
                    f"(consistency {critique.consistency_score:.1f}, "
                    f"plot {critique.plot_score:.1f}, "
                    f"chars {critique.character_score:.1f}, "
                    f"prose {critique.prose_score:.1f})"
                )

                if critique.passes:
                    print("  ✓ Passes quality threshold.")
                    break

                if attempt == max_rewrites:
                    print(
                        f"  ⚠ Max rewrites ({max_rewrites}) reached. "
                        "Accepting chapter as-is."
                    )
                    break

                print("  Rewriting …", end=" ", flush=True)
                final_content = critic.rewrite(final_content, critique, project, outline)
                revision_count += 1
                word_count = len(final_content.split())
                print(f"{word_count} words")

        # --- Summary ---
        print("  Summarising …", end=" ", flush=True)
        summary = writer.summarize(project, outline, final_content)
        print(f"{len(summary.split())} words")

        # --- Store chapter ---
        from models.chapter import Chapter
        chapter = Chapter(
            outline=outline,
            content=final_content,
            summary=summary,
            critique=last_critique,
            revision_count=revision_count,
            final=True,
        )
        # Replace any existing entry for this outline number (resume-safe)
        project.chapters = [ch for ch in project.chapters if ch.outline.number != outline.number]
        project.chapters.append(chapter)
        project.save(project_path)
        print(f"  Saved chapter {outline.number}.")

    print(f"\n  All {total} chapters written.")


def stage_export(project: StoryProject, output_dir: Path) -> Path:
    print("\n[Stage 4] Exporting story …")
    bible = project.bible
    safe_title = "".join(c if c.isalnum() or c in " _-" else "_" for c in bible.title).strip() or "untitled_story"
    story_dir = output_dir / safe_title
    story_dir.mkdir(parents=True, exist_ok=True)
    story_path = story_dir / "story.md"

    lines = [
        f"# {bible.title}",
        f"",
        f"*{bible.logline}*",
        f"",
        f"**Genre:** {bible.genre}  ",
        f"**Tone:** {bible.tone}  ",
        f"**Setting:** {bible.setting}",
        f"",
        "---",
        "",
    ]
    for chapter in sorted(project.chapters, key=lambda c: c.outline.number):
        lines.append(f"## Chapter {chapter.outline.number}: {chapter.outline.title}")
        lines.append("")
        lines.append(chapter.content)
        lines.append("")
        lines.append("---")
        lines.append("")

    story_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"  Story exported to: {story_path}")
    return story_path


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="storyteller",
        description="Automated AI story generation harness",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""
            Examples:
              python main.py --model mistral-7b --base-url http://localhost:8080/v1
              python main.py --model llama3 --seed "a detective in a haunted city"
              python main.py --model llama3 --load output/MyStory/project.json
        """),
    )
    p.add_argument("--model", required=True, help="Model name (as accepted by the API endpoint)")
    p.add_argument("--base-url", default="http://localhost:8080/v1", help="OpenAI-compatible API base URL")
    p.add_argument("--api-key", default="local", help="API key (default: 'local')")
    p.add_argument("--seed", default=None, help="Optional story seed or theme")
    p.add_argument("--load", default=None, metavar="PATH", help="Resume from an existing project JSON")
    p.add_argument("--output", default="./output", metavar="DIR", help="Output directory")
    p.add_argument("--min-score", type=float, default=7.0, metavar="N", help="Minimum critique score [default: 7.0]")
    p.add_argument("--max-rewrites", type=int, default=2, metavar="N", help="Max rewrites per chapter [default: 2]")
    p.add_argument("--temperature", type=float, default=0.8, help="Generation temperature [default: 0.8]")
    p.add_argument("--context-limit", type=int, default=24_000, metavar="N", help="Context window token limit [default: 24000]")
    p.add_argument("--no-critique", action="store_true", help="Skip critique/rewrite loop entirely")
    return p


def main() -> None:
    args = build_parser().parse_args()

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Set up AI infrastructure
    client = AIClient(
        model=args.model,
        base_url=args.base_url,
        api_key=args.api_key,
        temperature=args.temperature,
        context_limit=args.context_limit,
    )
    ctx_mgr = ContextManager(client=client, context_limit=args.context_limit)

    generator = IdeaGenerator(client=client)
    planner = ChapterPlanner(client=client)
    writer = ChapterWriter(client=client, context_manager=ctx_mgr)
    critic = ChapterCritic(client=client, context_manager=ctx_mgr, min_score=args.min_score)

    print("=" * 70)
    print(" Storyteller — Automated Story Generation Harness")
    print("=" * 70)
    print(f"  Model   : {args.model}")
    print(f"  API URL : {args.base_url}")
    if args.seed:
        print(f"  Seed    : {args.seed}")
    print(f"  Output  : {output_dir.resolve()}")
    print(f"  Min score     : {args.min_score}  | Max rewrites: {args.max_rewrites}")
    print(f"  Context limit : {args.context_limit} tokens")
    print(f"  Critique      : {'off' if args.no_critique else 'on'}")

    # -------------------------------------------------------------------------
    # Load or start project
    # -------------------------------------------------------------------------
    if args.load:
        project = StoryProject.load(args.load)
        project_path = Path(args.load)
        print(f"\n  Resuming project: {project.bible.title}")
        print(f"  {len(project.chapters)}/{len(project.chapter_outlines)} chapters done")
    else:
        project = None
        project_path = None

    # -------------------------------------------------------------------------
    # Stage 1 — Idea generation (skip if resuming with a bible)
    # -------------------------------------------------------------------------
    if project is None:
        bible = stage_generate_ideas(generator, output_dir / "_pending_project.json", args.seed)
        project = StoryProject(bible=bible)
        safe_title = "".join(c if c.isalnum() or c in " _-" else "_" for c in bible.title).strip() or "untitled_story"
        story_dir = output_dir / safe_title
        story_dir.mkdir(parents=True, exist_ok=True)
        project_path = story_dir / "project.json"
        project.save(project_path)

    # -------------------------------------------------------------------------
    # Stage 2 — Chapter planning (skip if outlines already exist)
    # -------------------------------------------------------------------------
    if not project.chapter_outlines:
        stage_plan_chapters(planner, project, project_path)

    # -------------------------------------------------------------------------
    # Stage 3 — Chapter writing loop
    # -------------------------------------------------------------------------
    if not project.is_complete():
        stage_write_chapters(
            writer=writer,
            critic=critic,
            project=project,
            project_path=project_path,
            max_rewrites=args.max_rewrites,
            skip_critique=args.no_critique,
        )
    else:
        print("\n  All chapters already complete — skipping to export.")

    # -------------------------------------------------------------------------
    # Stage 4 — Export
    # -------------------------------------------------------------------------
    stage_export(project, output_dir)

    print("\n  Done!")


if __name__ == "__main__":
    main()
