"""The Critic: evaluates a candidate answer and returns a validated Evaluation.

Structured output: we pass the Pydantic model as `response_format`, the SDK
sends its JSON schema to the model and validates the reply back into an
`Evaluation`. The loop only ever reads the validated `is_acceptable` bool;
we never search the feedback text for words like "approved".

Any failure (API error, unparseable JSON, missing field, refusal) raises
CriticError. A failed evaluation is a technical error, NEVER an approval.
"""

from pydantic import BaseModel, Field

from actor import Message, get_client
from config import CRITIC_MODEL, CRITIC_TEMPERATURE
from context import load_background, load_prompt


class Evaluation(BaseModel):
    """Structured result of one evaluation (both fields are required)."""

    is_acceptable: bool = Field(description="True only if the answer passes all criteria.")
    feedback: str = Field(
        description="Short reason. On rejection: the failed criterion, the specific "
        "problem, and a concrete instruction for fixing it."
    )


class CriticError(Exception):
    """The evaluation could not be completed (technical failure, not a content decision)."""


def format_history(history: list[Message]) -> str:
    """Render the conversation history as readable text for the Critic."""
    if not history:
        return "(no previous turns)"
    return "\n".join(f"{m['role'].upper()}: {m['content']}" for m in history)


def build_user_evaluator_message(question: str, answer: str, history: list[Message]) -> str:
    """The 'User Evaluator' message: everything the Critic needs to judge the answer."""
    return (
        f"# BACKGROUND SOURCES\n\n{load_background()}\n\n"
        f"# ACTOR INSTRUCTIONS\n\n{load_prompt('actor_system.md')}\n\n"
        f"# CONVERSATION HISTORY\n\n{format_history(history)}\n\n"
        f"# USER QUESTION\n\n{question}\n\n"
        f"# CANDIDATE ANSWER\n\n{answer}\n\n"
        "Evaluate the candidate answer against criteria A-D and return the JSON evaluation."
    )


class Critic:
    """LLM-based Critic (real model call)."""

    name = f"llm:{CRITIC_MODEL}"

    def evaluate(self, question: str, answer: str, history: list[Message]) -> Evaluation:
        try:
            response = get_client().chat.completions.parse(
                model=CRITIC_MODEL,
                messages=[
                    {"role": "system", "content": load_prompt("critic_system.md")},
                    {"role": "user", "content": build_user_evaluator_message(question, answer, history)},
                ],
                response_format=Evaluation,
                temperature=CRITIC_TEMPERATURE,
            )
        except Exception as exc:  # API error or JSON/schema validation failure inside the SDK
            raise CriticError(f"{type(exc).__name__}: {exc}") from exc

        message = response.choices[0].message
        if message.parsed is None:  # refusal or empty output: no validated decision exists
            raise CriticError(f"No parsed evaluation (refusal={message.refusal!r}).")
        return message.parsed


class MockCritic:
    """Control-flow test only: rejects every answer without calling a model.

    Used for scenario 5 (exhausting all attempts). Results produced with this
    critic are labeled in the audit log and are NOT real LLM evaluations.
    """

    name = "control-flow test – mock critic"

    def evaluate(self, question: str, answer: str, history: list[Message]) -> Evaluation:
        return Evaluation(
            is_acceptable=False,
            feedback="[control-flow test – mock critic] Automatic rejection to test the "
            "max-attempts exit path. This is not a content evaluation.",
        )
