"""Prompt file resolution — checks both the source-checkout location and the
installed wheel's shared-data location so the tool works whether run directly
or via pip install."""

import sys
from pathlib import Path

# Source-checkout path: <repo>/prompts/
_SOURCE_PROMPT_DIR = Path(__file__).parent.parent / "prompts"

# Wheel shared-data path: sys.prefix/share/storyteller/prompts/
_INSTALLED_PROMPT_DIR = Path(sys.prefix) / "share" / "storyteller" / "prompts"


def load_prompt(name: str) -> str:
    """Load a prompt template by name, searching source and installed paths."""
    for directory in (_SOURCE_PROMPT_DIR, _INSTALLED_PROMPT_DIR):
        path = directory / f"{name}.md"
        if path.exists():
            return path.read_text(encoding="utf-8").strip()
    raise FileNotFoundError(
        f"Prompt '{name}.md' not found in:\n"
        f"  {_SOURCE_PROMPT_DIR}\n"
        f"  {_INSTALLED_PROMPT_DIR}"
    )
