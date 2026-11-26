"""Central configuration: model names, endpoint and loop limits.

Every module imports settings from here, so changing a model is a one-line edit.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # reads .env into the environment; the key is never printed or logged

PROJECT_ROOT = Path(__file__).parent

# --- LLM access (OpenAI SDK -> Gemini's OpenAI-compatible endpoint) ---------
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
API_KEY_ENV_VAR = "GOOGLE_API_KEY"

# --- Models (verified with scripts/list_models.py) --------------------------
ACTOR_MODEL = "gemini-3.1-flash-lite"   # generates candidate answers
CRITIC_MODEL = "gemini-3.5-flash-lite"  # evaluates answers (used from Part B on)

# --- Generation settings ----------------------------------------------------
ACTOR_TEMPERATURE = 0.3  # low: we want grounded, consistent answers, not creativity
CRITIC_TEMPERATURE = 0.0  # deterministic judging

# --- Generate-evaluate-revise loop (Part C) ---------------------------------
MAX_ATTEMPTS = 3  # max generation attempts per user question, including the first

# --- Paths ------------------------------------------------------------------
BACKGROUND_DIR = PROJECT_ROOT / "me"
PROMPTS_DIR = PROJECT_ROOT / "prompts"
LOGS_DIR = PROJECT_ROOT / "logs"


def get_api_key() -> str:
    """Return the API key from the environment, or fail with a clear message."""
    key = os.getenv(API_KEY_ENV_VAR)
    if not key:
        raise RuntimeError(
            f"{API_KEY_ENV_VAR} is not set. Copy .env.example to .env and add your key."
        )
    return key
