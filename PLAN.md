# Storyteller — Automated Story Generation Harness

## Vision

Transform the original interactive Streamlit app into a fully automated
CLI-driven prompt workflow that:

1. Generates **3 distinct story bibles** (complete narrative blueprints)
2. Presents them to the user for selection
3. Breaks the chosen bible into a **chapter-by-chapter outline**
4. **Iteratively writes** each chapter, keeping inside a ~24k-token context window
5. **Critiques and rewrites** each chapter until it meets quality/consistency standards
6. Exports the finished story as a markdown file

The target LLM is a small local model (12B–31B dense) served via an
OpenAI-compatible API endpoint (e.g. llama.cpp, ollama, LM Studio).
All prompts are therefore designed to be explicit, structured, and
unambiguous — no complex multi-step reasoning is assumed.

---

## Architecture

```
storyteller/
├── main.py                     # CLI entry point & workflow orchestrator
├── workflow/
│   ├── __init__.py
│   ├── ai_client.py            # LLM interface with robust JSON extraction
│   ├── context_manager.py      # Token-budget management & context assembly
│   ├── idea_generator.py       # Stage 1 — generate 3 story bibles
│   ├── chapter_planner.py      # Stage 2 — break bible into chapter outlines
│   ├── chapter_writer.py       # Stage 3 — write individual chapters
│   └── chapter_critic.py       # Stage 4 — critique & rewrite chapters
├── models/
│   ├── __init__.py
│   ├── story_bible.py          # StoryBible, Character, WorldDetail
│   ├── chapter.py              # ChapterOutline, Critique, Chapter
│   └── project.py              # StoryProject (full persistent state)
├── prompts/
│   ├── idea_generation.md      # Prompt: generate 3 story bibles
│   ├── chapter_planning.md     # Prompt: outline all chapters
│   ├── chapter_writing.md      # Prompt: write one chapter
│   ├── chapter_critique.md     # Prompt: critique a chapter
│   └── chapter_rewrite.md      # Prompt: rewrite from critique
├── legacy/
│   ├── storyteller.py          # Original Streamlit app (archived)
│   └── prompts/                # Original prompts (archived)
├── tests/
│   ├── test_models.py          # Pydantic model unit tests
│   ├── test_ai_client.py       # JSON extraction & AI client tests
│   └── test_integration.py     # End-to-end integration test
├── PLAN.md                     # This file — living development plan
└── README.md                   # Usage documentation
```

---

## Data Models

### `StoryBible`
Full narrative blueprint for one story idea.

| Field | Type | Description |
|-------|------|-------------|
| `title` | str | Story title |
| `logline` | str | One-sentence premise |
| `genre` | str | Primary genre |
| `tone` | str | Emotional register (dark, hopeful, gritty, etc.) |
| `setting` | str | Time period and world description |
| `world_details` | List[WorldDetail] | Unique world elements (magic, tech, culture) |
| `characters` | List[Character] | Main cast (2–4 characters) |
| `central_conflict` | str | The driving conflict |
| `stakes` | str | Consequences of failure |
| `themes` | List[str] | 2–3 thematic threads |
| `story_structure` | str | Narrative structure (3-act, hero's journey, etc.) |
| `chapter_count` | int | Recommended chapter count (8–12) |
| `act_breakdown` | List[str] | Brief description of each act |

### `ChapterOutline`
Plan for a single chapter.

| Field | Type | Description |
|-------|------|-------------|
| `number` | int | Chapter number (1-based) |
| `title` | str | Chapter title |
| `summary` | str | 2–3 sentences of what happens |
| `key_events` | List[str] | 3–5 plot events that must occur |
| `character_focus` | List[str] | Which characters are central |
| `tone` | str | Emotional tone of this chapter |
| `setting_details` | str | Where/when the chapter takes place |
| `ends_with` | str | How the chapter ends (hook, resolution, cliffhanger) |

### `Critique`
Structured feedback on a chapter.

| Field | Type | Description |
|-------|------|-------------|
| `overall_score` | float | 1–10 composite score |
| `consistency_score` | float | Adherence to story bible |
| `plot_score` | float | Follows chapter outline |
| `character_score` | float | Characters feel true to bible |
| `prose_score` | float | Writing quality |
| `strengths` | List[str] | What works well |
| `weaknesses` | List[str] | What needs improvement |
| `suggestions` | List[str] | Concrete actionable fixes |
| `passes` | bool | overall_score >= threshold |

### `Chapter`
A fully-written and finalized chapter.

| Field | Type | Description |
|-------|------|-------------|
| `outline` | ChapterOutline | The plan this chapter follows |
| `content` | str | Full prose text |
| `summary` | str | 150–200 word compressed summary for future context |
| `critique` | Optional[Critique] | Last critique result |
| `revision_count` | int | How many rewrites happened |
| `final` | bool | Marked done (passed critique or exhausted rewrites) |

---

## Context Window Strategy (~24k tokens)

The 24k limit covers **input + output** combined. Budgets are approximate:

| Component | Tokens |
|-----------|--------|
| System message | ~200 |
| Prompt instructions | ~500 |
| Story bible (compact) | ~800–1200 |
| Chapter outline | ~300–500 |
| Previous summaries (rolling) | ~150–200 each |
| **Input total target** | ~12–16k |
| **Output (chapter prose)** | ~4–8k (1000–2000 words) |
| Safety buffer | ~2k |

**Rolling summary window**: As chapters accumulate, older summaries are
dropped from context first, keeping only the most recent N that fit
within the input budget. The story bible is always included.

Token counting uses a simple character-based estimator (1 token ≈ 4 chars)
so no extra dependencies are needed for local model compatibility.

---

## Workflow Stages

### Stage 0 — Configuration
- Parse CLI args: model name, base URL, API key, seed text, output dir
- Load existing project (if `--load` is passed) to resume

### Stage 1 — Idea Generation
- Send single prompt to generate 3 distinct story bibles as JSON
- Display numbered summaries (title + logline + genre) to user
- User picks 1, 2, or 3
- Save chosen bible to project JSON

### Stage 2 — Chapter Planning  
- Send story bible + outline prompt
- Receive list of `ChapterOutline` objects
- Validate chapter count matches bible's `chapter_count`
- Save outlines to project JSON

### Stage 3 — Chapter Writing Loop
For each chapter (in order):
1. Build context = bible summary + rolling previous summaries + current outline
2. Send to chapter writing prompt → receive chapter prose
3. Send chapter + bible + outline to critique prompt → receive `Critique`
4. If `critique.passes` → generate compressed summary → mark final
5. If not passing AND rewrites < max_rewrites:
   - Send original + critique to rewrite prompt → receive new prose
   - Re-critique the rewrite
   - Repeat until passes or max_rewrites reached
6. If max_rewrites exhausted, mark final anyway (log warning)
7. Save chapter to project JSON after each step (resume-safe)

### Stage 4 — Export
- Concatenate all chapter content into a single markdown file
- Include title page from story bible
- Save to `output/<title>/story.md`

---

## Prompt Design Principles (Small Model Compatibility)

1. **One task per prompt** — no compound asks
2. **Explicit JSON schema** — always show the exact field names and types
3. **Worked example** — include a short example in each prompt
4. **Hard constraints** — state word count targets, format requirements
5. **Simple English** — no idioms, no assumed context, direct imperatives
6. **JSON fencing** — instruct model to wrap JSON in ` ```json ``` ` blocks

---

## CLI Interface

```
python main.py [OPTIONS]

  --model TEXT          Model name (required unless env STORYTELLER_MODEL set)
  --base-url TEXT       API base URL [default: http://localhost:8080/v1]
  --api-key TEXT        API key [default: local]
  --seed TEXT           Optional story seed or theme
  --load PATH           Resume from an existing project JSON file
  --output PATH         Output directory [default: ./output]
  --min-score FLOAT     Minimum critique score to accept chapter [default: 7.0]
  --max-rewrites INT    Maximum rewrites per chapter [default: 2]
  --temperature FLOAT   Generation temperature [default: 0.8]
  --context-limit INT   Context window token limit [default: 24000]
  --no-critique         Skip critique/rewrite loop entirely
  --help                Show help
```

---

## Development Checklist

### Foundation
- [x] Write PLAN.md
- [x] Create directory structure (workflow/, models/, prompts/, legacy/, tests/)
- [x] Move old files to legacy/

### Models
- [x] `models/story_bible.py` — StoryBible, Character, WorldDetail
- [x] `models/chapter.py` — ChapterOutline, Critique, Chapter
- [x] `models/project.py` — StoryProject with save/load and context helpers

### AI Infrastructure
- [x] `workflow/ai_client.py` — AIClient with robust JSON extraction
- [x] `workflow/context_manager.py` — ContextManager with token budgeting

### Prompts
- [x] `prompts/idea_generation.md`
- [x] `prompts/chapter_planning.md`
- [x] `prompts/chapter_writing.md`
- [x] `prompts/chapter_critique.md`
- [x] `prompts/chapter_rewrite.md`

### Workflow Stages
- [x] `workflow/idea_generator.py`
- [x] `workflow/chapter_planner.py`
- [x] `workflow/chapter_writer.py`
- [x] `workflow/chapter_critic.py`

### CLI & Orchestration
- [x] `main.py` — full CLI workflow

### Tests
- [x] `tests/test_models.py` — 22 unit tests, all passing
- [x] `tests/test_ai_client.py` — 15 unit tests, all passing
- [x] `tests/test_integration.py` (updated for new architecture)

### Documentation
- [x] Update `README.md`
- [x] Update `pyproject.toml` dependencies

---

## Progress Log

| Date | What was done |
|------|---------------|
| 2026-06-14 | Initial plan written; full refactor completed — 37 tests passing, CLI verified |
