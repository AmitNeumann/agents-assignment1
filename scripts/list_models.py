"""Sanity check for the Gemini API key.

1. Lists the models available to GOOGLE_API_KEY through Gemini's
   OpenAI-compatible endpoint.
2. Makes one tiny chat completion so we know the key actually works.

Usage:
    uv run python scripts/list_models.py                 # test call with default model
    uv run python scripts/list_models.py gemini-X-Y      # test call with a specific model

The API key is read from the environment (or .env) and is never printed.
"""

import os
import sys

from dotenv import load_dotenv
from openai import OpenAI

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
DEFAULT_TEST_MODEL = "gemini-2.5-flash-lite"


def main() -> int:
    load_dotenv()
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("ERROR: GOOGLE_API_KEY is not set (check your .env file).")
        return 1

    client = OpenAI(api_key=api_key, base_url=GEMINI_BASE_URL)

    # --- 1. List models -----------------------------------------------------
    print("Available models (filtered to 'gemini'):")
    try:
        models = sorted(m.id for m in client.models.list())
    except Exception as exc:  # report and stop: without a model list the key is likely bad
        print(f"ERROR listing models: {type(exc).__name__}: {exc}")
        return 1
    for model_id in models:
        if "gemini" in model_id:
            print(f"  {model_id}")
    print(f"({len(models)} models total)\n")

    # --- 2. One tiny test call ---------------------------------------------
    test_model = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_TEST_MODEL
    print(f"Test call with model: {test_model}")
    try:
        response = client.chat.completions.create(
            model=test_model,
            messages=[{"role": "user", "content": "Reply with exactly: OK"}],
            max_tokens=10,
        )
    except Exception as exc:
        print(f"ERROR in test call: {type(exc).__name__}: {exc}")
        return 1
    print(f"  Response: {response.choices[0].message.content!r}")
    if response.usage:
        print(f"  Tokens: prompt={response.usage.prompt_tokens}, "
              f"completion={response.usage.completion_tokens}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
