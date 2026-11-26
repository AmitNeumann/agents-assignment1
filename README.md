# Amit Neumann – Personal Chat with Actor–Critic Loop

Assignment 1, AI Systems course (Dr. Paul Avrahami). Team: Amit Neumann, Oded Raban.

A Hebrew chat app (Gradio) that represents Amit Neumann based on her LinkedIn profile and a
personal summary. For every question, an **Actor** drafts an answer and a **Critic**
evaluates it with structured output (Pydantic). Rejected answers go back to the Actor with
feedback, for up to 3 attempts. Only approved answers are shown in the chat. Drafts and
feedback go to a JSON audit log.

Plain Python with no agent frameworks: OpenAI Python SDK → Gemini's OpenAI-compatible endpoint.

## Requirements
- Python **3.12**
- [uv](https://docs.astral.sh/uv/)
- A Google AI Studio API key (free tier works): https://aistudio.google.com/apikey

## Setup
```bash
uv sync                     # creates .venv and installs locked dependencies (uv.lock)
cp .env.example .env        # then put your key in .env:  GOOGLE_API_KEY=...
uv run python scripts/list_models.py   # optional: verifies the key and lists available models
```
The key is read only from the environment (`.env` is git-ignored and never logged).

## Run the chat
```bash
uv run python app.py
```
Open http://127.0.0.1:7860. Every question writes an audit log to `logs/`.

## Run the experiment scenarios (Part D)
```bash
uv run python scripts/run_scenarios.py
```
Runs the 5 scenarios through the same pipeline as the chat (with a 5-second pause between
questions for free-tier rate limits):
1. existing info · 2. follow-up (two turns) · 3. missing info ·
4. reject & improve (forced flawed first draft) · 5. max attempts (**mock critic, control-flow test**).

Results: one JSON log per question in `logs/`, and a written summary in `logs/summary.md`.

## Models and settings
All settings are in `config.py`.

| Role | Model | Temperature |
|---|---|---|
| Actor (generator) | `gemini-3.1-flash-lite` | 0.3 |
| Critic (evaluator) | `gemini-3.5-flash-lite` | 0.0 |

- `MAX_ATTEMPTS = 3` (generation attempts per question, including the first)
- Endpoint: `https://generativelanguage.googleapis.com/v1beta/openai/`
- Critic output: `chat.completions.parse(response_format=Evaluation)`, where `Evaluation` has the fields `is_acceptable: bool` and `feedback: str`

## Project structure
```
app.py                  Gradio chat UI (Hebrew, RTL); shows only final answers
pipeline.py             Generate–evaluate–revise loop, end states, JSON audit log
actor.py                Actor: system prompt + background + history + question → answer
critic.py               Critic: Evaluation (Pydantic), LLM Critic, MockCritic
context.py              Loads background sources and prompt files
config.py               Models, endpoint, temperatures, MAX_ATTEMPTS, paths
prompts/
  actor_system.md       Actor system prompt (role, grounding, missing info, style)
  critic_system.md      Critic system prompt (criteria A–D, feedback rules)
me/
  linkedin.txt          Background: LinkedIn profile (real, copied manually)
  summary.txt           Background: personal summary
scripts/
  list_models.py        Key check + list of available models
  run_scenarios.py      Runs the 5 Part D scenarios
logs/                   One JSON audit log per question + summary.md
docs/                   Architecture diagram and report
screenshots/            Chat and audit-process screenshots
```

## Audit log format
`logs/<timestamp>_<scenario_id>.json` (`scenario_id` is `ui` for chat questions):
```json
{
  "scenario_id": "scenario_4",
  "question": "...",
  "end_state": "approved | max_attempts | technical_error",
  "message_shown_to_user": "...",
  "actor_model": "gemini-3.1-flash-lite",
  "critic": "llm:gemini-3.5-flash-lite | control-flow test – mock critic",
  "attempts": [
    {"attempt": 1, "draft_source": "actor | forced_test_draft",
     "candidate_answer": "...", "decision": "approved | rejected | evaluation not completed",
     "feedback": "...", "error": null}
  ]
}
```
If an API call fails or the Critic's output can't be parsed or validated, the question ends
in `technical_error` with `"decision": "evaluation not completed"`. It is never treated as an
approval.
