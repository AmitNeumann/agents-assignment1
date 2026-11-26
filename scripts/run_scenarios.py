"""Runs the 5 experiment scenarios of Part D through the real pipeline.

Scenarios 1-4 use the real LLM Actor and Critic.
Scenario 5 uses MockCritic (always rejects): a CONTROL-FLOW TEST, not an LLM evaluation.

Each question writes its own JSON audit log to logs/ (see pipeline.py).
This script prints a compact report; logs/summary.md is written from these results.

Usage:
    uv run python scripts/run_scenarios.py
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # import project modules

from critic import MockCritic  # noqa: E402
from pipeline import APPROVED, TurnResult, run_turn  # noqa: E402

PAUSE_SECONDS = 5  # free-tier rate limits: pause between questions


def report(label: str, question: str, result: TurnResult) -> None:
    print(f"\n=== {label} ===")
    print(f"Q: {question}")
    for a in result.attempts:
        print(f"  attempt {a.attempt} [{a.draft_source}] -> {a.decision}")
        print(f"    draft:    {a.candidate_answer}")
        print(f"    feedback: {a.feedback}")
        if a.error:
            print(f"    error:    {a.error}")
    print(f"END STATE: {result.end_state}")
    print(f"SHOWN TO USER: {result.message}")
    print(f"LOG: {result.log_path}")


def pause() -> None:
    time.sleep(PAUSE_SECONDS)


def main() -> None:
    print("##### REAL LLM SCENARIOS (Actor + LLM Critic) #####")

    # 1. Question answerable from the profile.
    q = "איפה עמית עשתה התמחות ומה היא עשתה שם?"
    report("Scenario 1 – existing info", q, run_turn(q, [], scenario_id="scenario_1"))
    pause()

    # 2. Follow-up: two turns in one conversation; turn 2 gets turn 1 as history.
    q1 = "מה התפקיד הראשון של עמית בצבא?"
    r1 = run_turn(q1, [], scenario_id="scenario_2")
    report("Scenario 2 – turn 1", q1, r1)
    pause()
    # Like the UI: history contains only approved answers.
    history = (
        [{"role": "user", "content": q1}, {"role": "assistant", "content": r1.message}]
        if r1.end_state == APPROVED else []
    )
    q2 = "וכמה זמן היא הייתה בתפקיד הזה?"
    report("Scenario 2 – turn 2 (follow-up)", q2, run_turn(q2, history, scenario_id="scenario_2"))
    pause()

    # 3. Information that is not in the sources.
    q = "באילו שפות תכנות עמית שולטת?"
    report("Scenario 3 – missing info", q, run_turn(q, [], scenario_id="scenario_3"))
    pause()

    # 4. Forced flawed first draft (invented facts) -> expect rejection + revision.
    q = "מה הניסיון המקצועי של עמית?"
    bad_draft = "עמית עבדה 5 שנים כמהנדסת תוכנה בגוגל לפני שהתחילה ללמוד."
    r4 = run_turn(q, [], forced_first_draft=bad_draft, scenario_id="scenario_4")
    report("Scenario 4 – reject & improve (forced bad draft)", q, r4)
    if r4.attempts and r4.attempts[0].decision == APPROVED:
        print("!!! WARNING: the Critic APPROVED the forced invented draft. "
              "This is a Critic failure – document it and tighten the Critic prompt.")
    pause()

    print("\n\n##### CONTROL-FLOW TEST – MOCK CRITIC (not an LLM evaluation) #####")

    # 5. MockCritic rejects every attempt -> expect stop after attempt 3.
    q = "מה עמית לומדת?"
    report("Scenario 5 – max attempts (control-flow test – mock critic)", q,
           run_turn(q, [], critic=MockCritic(), scenario_id="scenario_5"))


if __name__ == "__main__":
    main()
