# Storyteller

Automated AI story generation harness for local LLMs.

## What it does

1. **Generates 3 distinct story bibles** — each a complete narrative blueprint with world details, characters, conflict, themes, and chapter structure
2. **You pick one** — view summaries and select the idea you like
3. **Plans the chapters** — AI breaks the chosen bible into a detailed chapter-by-chapter outline
4. **Writes the story** — iteratively generates each chapter, then critiques and rewrites it until it meets quality standards
5. **Exports the result** — saves the complete story as a markdown file

Designed for small local models (12B–31B dense, e.g. Llama, Mistral, Qwen) served via any OpenAI-compatible endpoint. All prompts are structured, explicit, and optimised for models that don't handle complex multi-step reasoning in a single call.

---

## Quick Start

```bash
# Install dependencies
pip install openai pydantic

# Run against a local llama.cpp / ollama / LM Studio server
python main.py --model your-model-name --base-url http://localhost:8080/v1

# With a theme seed
python main.py --model your-model-name --seed "a spy thriller in a city that never sleeps"

# Resume an interrupted run
python main.py --model your-model-name --load output/MyStory/project.json
```

---

## Usage

```
python main.py [OPTIONS]

Required:
  --model TEXT          Model name as accepted by your API endpoint

Optional:
  --base-url TEXT       API base URL [default: http://localhost:8080/v1]
  --api-key TEXT        API key [default: local]
  --seed TEXT           Story seed or theme (inspires but doesn't constrain the ideas)
  --load PATH           Resume from an existing project JSON
  --output DIR          Output directory [default: ./output]
  --min-score FLOAT     Minimum critique score (1-10) to accept a chapter [default: 7.0]
  --max-rewrites INT    Max rewrites per chapter before accepting anyway [default: 2]
  --temperature FLOAT   Generation temperature [default: 0.8]
  --context-limit INT   Token budget for context window [default: 24000]
  --no-critique         Skip the critique/rewrite loop entirely
```

---

## How the context window is managed

The harness targets a ~24k combined input+output token window. Budgets per call:

| Component | Approx. tokens |
|-----------|---------------|
| System message | 200 |
| Prompt instructions | 500 |
| Story bible (compact) | 800–1200 |
| Chapter outline | 300–500 |
| Previous chapter summaries (rolling) | 150–200 each |
| **Input total** | 12–16k |
| **Chapter output** | 4–8k (1000–2000 words) |
| Safety buffer | 2k |

Older chapter summaries are dropped first as the story grows. The story bible is always included in full.

---

## Project structure

```
storyteller/
├── main.py                     # CLI entry point and workflow orchestrator
├── workflow/
│   ├── ai_client.py            # LLM interface with robust JSON extraction
│   ├── context_manager.py      # Token-budget management & prompt assembly
│   ├── idea_generator.py       # Stage 1 — generate 3 story bibles
│   ├── chapter_planner.py      # Stage 2 — outline all chapters
│   ├── chapter_writer.py       # Stage 3 — write individual chapters
│   └── chapter_critic.py       # Stage 4 — critique and rewrite chapters
├── models/
│   ├── story_bible.py          # StoryBible, Character, WorldDetail
│   ├── chapter.py              # ChapterOutline, Critique, Chapter
│   └── project.py              # StoryProject (save/load, context helpers)
├── prompts/
│   ├── idea_generation.md      # Prompt: generate 3 story bibles
│   ├── chapter_planning.md     # Prompt: outline all chapters
│   ├── chapter_writing.md      # Prompt: write one chapter
│   ├── chapter_critique.md     # Prompt: critique a chapter
│   └── chapter_rewrite.md      # Prompt: rewrite from critique
├── legacy/                     # Original Streamlit app (archived)
├── tests/
│   ├── test_models.py          # Pydantic model unit tests
│   ├── test_ai_client.py       # JSON extraction and retry tests
│   └── test_integration.py     # End-to-end test (requires live LLM)
├── PLAN.md                     # Development plan and architecture notes
└── pyproject.toml
```

---

## Output

Each story is saved to `output/<Story Title>/`:

```
output/
└── The Glass Archive/
    ├── project.json    # Full project state (resume-safe)
    └── story.md        # Complete story in markdown
```

The `project.json` file is written after every chapter, so if the run is interrupted it can be resumed with `--load`.

---

## Customising prompts

All prompts are in `prompts/` as plain markdown files. Edit them directly to change the AI's instructions for any stage. Changes take effect immediately on the next run — no code changes needed.

The prompts are written for small models and follow these principles:
- One task per prompt
- Explicit JSON schema with field descriptions
- Clear word-count and format constraints
- Simple, unambiguous English

---

## Testing

```bash
# Unit tests (no LLM required)
pytest tests/test_models.py tests/test_ai_client.py -v

# Integration tests (requires a running local LLM)
STORYTELLER_INTEGRATION=1 \
STORYTELLER_BASE_URL=http://localhost:8080/v1 \
STORYTELLER_MODEL=your-model \
pytest tests/test_integration.py -v -s
```

---

## Development

See `PLAN.md` for the full architecture document and implementation checklist.
