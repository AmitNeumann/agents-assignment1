"""The generate-evaluate-revise loop (Part C) and the audit log.

One call to `run_turn()` handles one user question:

    attempt 1: Actor drafts (or a forced test draft is used)
    Critic evaluates -> validated Evaluation
      approved            -> exit "approved", show the answer
      rejected, attempts left -> Actor revises using the rejected draft + feedback
      rejected on attempt 3   -> exit "max_attempts", show a Hebrew notice
    any API / validation failure -> exit "technical_error", show a Hebrew notice

The attempt counter is local to `run_turn`, so it resets for every question.
Every question writes one JSON file to logs/ (drafts and feedback live there,
never in the chat history).
"""

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime

import actor
from actor import Message
from config import ACTOR_MODEL, LOGS_DIR, MAX_ATTEMPTS
from critic import Critic, CriticError

# End states
APPROVED = "approved"
MAX_ATTEMPTS_REACHED = "max_attempts"
TECHNICAL_ERROR = "technical_error"

# Messages shown to the user when no approved answer exists.
# app.py uses these constants to keep failed turns out of the Actor's history.
MAX_ATTEMPTS_MESSAGE = (
    f"לא התקבלה תשובה מאושרת במסגרת מגבלת הניסיונות ({MAX_ATTEMPTS}). "
    "נסו לנסח את השאלה מחדש."
)
TECHNICAL_ERROR_MESSAGE = "אירעה שגיאה טכנית והטיפול בשאלה הופסק. נסו שוב בעוד רגע."
NON_APPROVED_MESSAGES = {MAX_ATTEMPTS_MESSAGE, TECHNICAL_ERROR_MESSAGE}

EVALUATION_NOT_COMPLETED = "evaluation not completed"


@dataclass
class Attempt:
    attempt: int
    draft_source: str            # "actor" or "forced_test_draft"
    candidate_answer: str | None  # None if the Actor call itself failed
    decision: str                # "approved" | "rejected" | "evaluation not completed"
    feedback: str | None
    error: str | None = None


@dataclass
class TurnResult:
    end_state: str
    message: str   # what the user sees
    log_path: str
    attempts: list[Attempt] = field(default_factory=list)


def run_turn(
    question: str,
    history: list[Message],
    critic=None,
    forced_first_draft: str | None = None,
    scenario_id: str = "ui",
) -> TurnResult:
    """Run the full loop for one question and write its audit log.

    Test hooks:
      critic             - pass MockCritic() for the control-flow test (scenario 5).
      forced_first_draft - used as attempt 1 instead of calling the Actor (scenario 4).
    """
    critic = critic or Critic()
    attempts: list[Attempt] = []
    rejected_answer: str | None = None
    feedback: str | None = None

    for n in range(1, MAX_ATTEMPTS + 1):
        # --- 1. Generate (or revise) ----------------------------------------
        use_forced = n == 1 and forced_first_draft is not None
        source = "forced_test_draft" if use_forced else "actor"
        try:
            candidate = forced_first_draft if use_forced else actor.generate(
                question, history, rejected_answer, feedback
            )
        except Exception as exc:
            attempts.append(Attempt(n, source, None, EVALUATION_NOT_COMPLETED, None,
                                    error=f"Actor call failed: {type(exc).__name__}: {exc}"))
            return _finish(TECHNICAL_ERROR, TECHNICAL_ERROR_MESSAGE, question, history,
                           attempts, critic, scenario_id)

        # --- 2. Evaluate ----------------------------------------------------
        try:
            evaluation = critic.evaluate(question, candidate, history)
        except CriticError as exc:
            attempts.append(Attempt(n, source, candidate, EVALUATION_NOT_COMPLETED, None,
                                    error=f"Critic failed: {exc}"))
            return _finish(TECHNICAL_ERROR, TECHNICAL_ERROR_MESSAGE, question, history,
                           attempts, critic, scenario_id)

        # --- 3. Decide using the validated bool only --------------------------
        decision = APPROVED if evaluation.is_acceptable else "rejected"
        attempts.append(Attempt(n, source, candidate, decision, evaluation.feedback))
        if evaluation.is_acceptable:
            return _finish(APPROVED, candidate, question, history, attempts, critic, scenario_id)

        # --- 4. Rejected: feed the draft + feedback into the next attempt -------
        rejected_answer, feedback = candidate, evaluation.feedback

    # --- 5. All attempts rejected ----------------------------------------------
    return _finish(MAX_ATTEMPTS_REACHED, MAX_ATTEMPTS_MESSAGE, question, history,
                   attempts, critic, scenario_id)


def _finish(end_state, message, question, history, attempts, critic, scenario_id) -> TurnResult:
    """Write the audit log for this question and build the result."""
    log_path = write_audit_log(end_state, message, question, history, attempts, critic, scenario_id)
    return TurnResult(end_state, message, str(log_path), attempts)


def write_audit_log(end_state, message, question, history, attempts, critic, scenario_id):
    """One JSON file per question, so each run is easy to inspect and submit."""
    LOGS_DIR.mkdir(exist_ok=True)
    now = datetime.now()
    record = {
        "scenario_id": scenario_id,
        "timestamp": now.isoformat(timespec="seconds"),
        "question": question,
        "end_state": end_state,
        "message_shown_to_user": message,
        "actor_model": ACTOR_MODEL,
        "critic": critic.name,
        "history_turns_before_question": len(history) // 2,
        "attempts": [asdict(a) for a in attempts],
    }
    path = LOGS_DIR / f"{now:%Y%m%d-%H%M%S-%f}_{scenario_id}.json"
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    return path
