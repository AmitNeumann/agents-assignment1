"""The Actor: generates a candidate answer from background + history + question.

Plain Python on top of the OpenAI SDK (pointed at Gemini). No agent framework.

Designed so the Critic loop (Part C) can plug in later: `generate()` already
accepts an optional rejected draft and Critic feedback for a revision attempt.
"""

from openai import OpenAI

from config import ACTOR_MODEL, ACTOR_TEMPERATURE, GEMINI_BASE_URL, get_api_key
from context import load_background, load_prompt

# A chat message in OpenAI format: {"role": "user" | "assistant" | "system", "content": str}
Message = dict[str, str]

_client: OpenAI | None = None


def get_client() -> OpenAI:
    """Create the OpenAI client once (lazily), pointed at Gemini's endpoint."""
    global _client
    if _client is None:
        _client = OpenAI(api_key=get_api_key(), base_url=GEMINI_BASE_URL)
    return _client


def build_system_message() -> str:
    """System prompt (from prompts/actor_system.md) + the background sources."""
    return (
        f"{load_prompt('actor_system.md')}\n\n"
        f"# BACKGROUND SOURCES\n\n{load_background()}"
    )


def build_messages(
    question: str,
    history: list[Message],
    rejected_answer: str | None = None,
    feedback: str | None = None,
) -> list[Message]:
    """Assemble the full message list for one Actor call.

    Order: system (role + rules + background) -> previous turns -> current question.
    For a revision attempt, the rejected draft and the Critic's feedback are
    appended as an extra instruction so the Actor can fix the specific problem.
    """
    messages: list[Message] = [{"role": "system", "content": build_system_message()}]
    messages.extend(history)
    messages.append({"role": "user", "content": question})

    if rejected_answer is not None and feedback is not None:
        messages.append({
            "role": "user",
            "content": (
                "Your previous draft answer to the question above was REJECTED by a reviewer.\n\n"
                f"Rejected draft:\n{rejected_answer}\n\n"
                f"Reviewer feedback:\n{feedback}\n\n"
                "Write a corrected answer to the original question that fixes these problems. "
                "Follow all the rules in the system prompt. Output only the new answer."
            ),
        })
    return messages


def generate(
    question: str,
    history: list[Message],
    rejected_answer: str | None = None,
    feedback: str | None = None,
) -> str:
    """Call the Actor model and return the candidate answer text.

    Exceptions from the API (network, 4xx/5xx) are NOT swallowed here: the
    caller decides how to handle them (Part C: end the turn in an error state).
    """
    response = get_client().chat.completions.create(
        model=ACTOR_MODEL,
        messages=build_messages(question, history, rejected_answer, feedback),
        temperature=ACTOR_TEMPERATURE,
    )
    content = response.choices[0].message.content
    if not content or not content.strip():
        raise ValueError("Actor returned an empty answer.")
    return content.strip()
