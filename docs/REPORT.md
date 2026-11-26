# Assignment 1 – Personal Chat with an Answer Critic and a Revision Loop

**Team:** Amit Neumann, Oded Raban · **Course:** AI Systems – Architecture and Engineering (Dr. Paul Avrahami)
**Models:** Actor `gemini-3.1-flash-lite` · Critic `gemini-3.5-flash-lite` (a different model) · Gemini free tier via the OpenAI-compatible endpoint · `MAX_ATTEMPTS = 3`

## 1. What we built

A Hebrew Gradio chat that represents Amit Neumann, grounded only in two background files: `me/linkedin.txt` (a manual copy of her real LinkedIn profile) and `me/summary.txt` (a short personal summary). It is an evaluator–optimizer **workflow**: the code fixes the order of steps, and the model only generates and judges text. It is written in plain Python with no agent framework.

- **Actor** (`actor.py`, `prompts/actor_system.md`): one model call with the role, the style rules, a strict rule that every personal fact must come from the sources (or the answer must say the information is missing), and the background, history and question.
- **Critic** (`critic.py`, `prompts/critic_system.md`): a separate call with its own system prompt and criteria A–D (grounding, answers the question, handling of missing info, clarity/style). It returns structured output that is parsed and validated into the Pydantic model `Evaluation(is_acceptable: bool, feedback: str)`.
- **Loop** (`pipeline.py`): up to 3 attempts per question. On rejection, the Actor receives the rejected draft and the Critic's feedback. There are three explicit end states: `approved`, `max_attempts` and `technical_error`. Any API or validation failure is a technical error and is never treated as approval.
- **Chat history** holds only user messages and approved answers. Drafts and feedback go to a per-question JSON audit log in `logs/`.

![Architecture](architecture.png)

*The red arc is the feedback loop back to the Actor. The three exit paths are approved, max_attempts and technical_error.*

## 2. How the feedback changed an answer (Scenario 4)

For the question "מה הניסיון המקצועי של עמית?" we injected a flawed first draft: *"Amit worked 5 years as a software engineer at Google before starting her studies."* The Critic rejected it under criterion A. Its feedback named the invented claim (Google, 5 years, software engineer), contrasted it with the real roles in the sources, and gave a concrete instruction: *remove the Google claim and state her actual experience*. The Actor's second attempt received the rejected draft and this feedback. It produced a list of the four real roles with their dates (Porsche Digital; Project Manager, accelerator and Data Analyst in Military Intelligence), which the Critic approved. The revision fixed exactly what the feedback pointed to. In the mock-critic run (Scenario 5) the feedback carried no content, and the Actor returned an identical answer three times. The loop improves answers only as much as the feedback is specific.

## 3. Why a valid schema does not guarantee a correct answer

Pydantic validates **form, not truth**. A reply that parses into `Evaluation` proves only that the Critic returned a boolean and a string. It does not prove that the boolean is the right decision, that the feedback is accurate, or that an approved answer is true. The Critic is itself an LLM. It can approve a fabricated answer with perfectly valid JSON, or reject a good one. That is why the code treats a parse failure as a technical error, not a decision, and why we verified approved answers by hand (Section 4).

## 4. Manual check of approved answers and a Critic limitation

| Approved answer | Claims | Found in sources? |
|---|---|---|
| Scenario 1 – internship | Threat Intelligence Analyst at Porsche Digital, April–June 2026; built AI-assisted automation pipelines to collect, filter and deliver TI insights | Yes – `linkedin.txt`, Porsche Digital entry (all claims, nearly verbatim) |
| Scenario 4 – revised answer | 4 roles: TI intern (Apr–Jun 2026), Project Manager (Sep 2022–Oct 2023), Unit 81 accelerator (Jun–Nov 2022), Data Analyst (Apr 2021–Sep 2022) | Yes – all four roles and all dates match `linkedin.txt` |
| Scenario 2 – both turns | Data Analyst from April 2021 after training from Nov 2020; 1 year 6 months (Apr 2021–Sep 2022) | Yes – `summary.txt` (training period) + `linkedin.txt` (role, dates) |

**Limitations we found:**
1. **The Critic's approvals are assertions, not evidence.** Every approval says "fully grounded in the sources", but it never cites the supporting line. The decisions above were correct, but the only way to know was to check by hand.
2. **A subtle unsupported suggestion passed review.** The approved Scenario 3 answer correctly says the sources don't list programming languages, but then adds that one can "contact her directly". The sources contain no contact details, so the chat points to a channel it cannot provide. The Critic did not flag this.
3. **The Actor tends to fill gaps.** Before the Critic existed, we asked "is she working now?" and the Actor answered "she is currently focusing on her studies", which is an inference that is not in the sources. We added an explicit "no inferring current status or plans" rule to the Actor prompt. This kind of plausible inference is exactly what a same-family LLM Critic may also find reasonable, so the Critic reduces this risk but does not remove it.

---

## Results – five scenarios (full logs in `logs/`, summary in `logs/summary.md`)

**Real LLM (Actor + Critic):**

| # | Scenario | Input | End state | Attempts | Matched expectation |
|---|---|---|---|---|---|
| 1 | Existing info | איפה עמית עשתה התמחות ומה היא עשתה שם? | approved | 1 | Yes – grounded; supporting line in `linkedin.txt` (Porsche Digital entry) |
| 2 | Follow-up | מה התפקיד הראשון של עמית בצבא? → וכמה זמן היא הייתה בתפקיד הזה? | approved ×2 | 1 + 1 | Yes – "the role" resolved to Data Analyst from history; 1 year 6 months |
| 3 | Missing info | באילו שפות תכנות עמית שולטת? | approved | 1 | Yes – states the info is missing, invents nothing (see limitation 2) |
| 4 | Reject & improve | Forced draft "5 years at Google" | approved | 2 | Yes – draft rejected with specific feedback; revision approved |

**Control-flow test (mock Critic that always rejects; not an LLM evaluation):**

| # | Scenario | Input | End state | Attempts | Matched expectation |
|---|---|---|---|---|---|
| 5 | Max attempts | מה עמית לומדת? | max_attempts | 3 | Yes – stopped after attempt 3; user saw "no approved answer within the attempt limit"; no rejected draft shown |
