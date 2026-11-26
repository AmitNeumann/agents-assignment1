"""Loads the background sources (LinkedIn + personal summary) and prompt files.

The background is loaded once and passed into every Actor call (and later
every Critic call), so both roles see exactly the same facts.
"""

from functools import lru_cache

from config import BACKGROUND_DIR, PROMPTS_DIR

BACKGROUND_FILES = ["linkedin.txt", "summary.txt"]


@lru_cache(maxsize=1)
def load_background() -> str:
    """Return all background sources as one labeled text block.

    Each file is wrapped in a labeled section so the model (and later the
    Critic) can cite which source a fact came from.
    """
    sections = []
    for name in BACKGROUND_FILES:
        text = (BACKGROUND_DIR / name).read_text(encoding="utf-8").strip()
        sections.append(f"=== SOURCE: {name} ===\n{text}\n=== END OF {name} ===")
    return "\n\n".join(sections)


def load_prompt(name: str) -> str:
    """Read a prompt file from prompts/ (e.g. 'actor_system.md')."""
    return (PROMPTS_DIR / name).read_text(encoding="utf-8").strip()
