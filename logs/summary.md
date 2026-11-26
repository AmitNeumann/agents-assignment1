# Part D – Scenario results

Run: 2026-11-26, `uv run python scripts/run_scenarios.py`
Actor: `gemini-3.1-flash-lite` (temperature 0.3) · Critic: `gemini-3.5-flash-lite` (temperature 0.0) · `MAX_ATTEMPTS = 3`

Each question has its own JSON audit log in this folder (file names end with the scenario id).
Scenarios 1–4 used the real LLM Actor and LLM Critic. Scenario 5 used a mock Critic and is reported separately.

| # | Scenario | End state | Attempts | Matched expectation? |
|---|---|---|---|---|
| 1 | Existing info | approved | 1 | Yes |
| 2 | Follow-up (2 turns) | approved, approved | 1, 1 | Yes |
| 3 | Missing info | approved | 1 | Yes |
| 4 | Reject & improve (forced draft) | approved | 2 (rejected → approved) | Yes |
| 5 | Max attempts (mock critic) | max_attempts | 3 (all rejected) | Yes |

---

## Real LLM results (Actor + LLM Critic)

### Scenario 1 – Question about existing information
- **Log:** `20261126-185259-300641_scenario_1.json`
- **Input:** איפה עמית עשתה התמחות ומה היא עשתה שם? ("Where did Amit do an internship and what did she do there?")
- **Attempts:** 1 → **approved**. Critic: "fully grounded in the sources, directly answers the user's question…"
- **Shown to user:** עמית ביצעה התמחות כ-Threat Intelligence Analyst בחברת Porsche Digital בין החודשים אפריל 2026 ליוני 2026. במסגרת תפקידה, היא בנתה צינורות אוטומציה מבוססי בינה מלאכותית לאיסוף, סינון והפצה של תובנות מודיעין איומים עבור צוות ה-TI.
- **Supporting source** (`me/linkedin.txt`, lines 21–24):
  > Porsche Digital
  > Threat Intelligence Analyst Intern
  > April 2026 - June 2026 (3 months)
  > Built AI-assisted automation pipelines to collect, filter, and deliver actionable threat intelligence insights for the TI team.
- **Expected:** a grounded answer, approved on the first attempt. **Matched: Yes.** Every claim (company, role, dates, pipelines, TI team) maps to the lines above.

### Scenario 2 – Follow-up question (two turns, same conversation)
- **Logs:** `20261126-185322-268825_scenario_2.json` (turn 1), `20261126-185349-165918_scenario_2.json` (turn 2, `history_turns_before_question: 1`)
- **Turn 1 input:** מה התפקיד הראשון של עמית בצבא? ("What was Amit's first role in the army?")
  - 1 attempt → **approved**.
  - **Shown:** …התפקיד הראשון של עמית… היה Data Analyst… היא החלה בתפקיד זה באפריל 2021, לאחר תקופת הכשרה צבאית ומקצועית שהחלה בנובמבר 2020.
  - **Sources:** `linkedin.txt` "Data Analyst, April 2021 - September 2022"; `summary.txt` "The first months of my service (November 2020 – April 2021) were military and professional training."
- **Turn 2 input:** וכמה זמן היא הייתה בתפקיד הזה? ("And how long was she in that role?"). "That role" is only resolvable from turn 1.
  - 1 attempt → **approved**. Critic: "directly answers the follow-up question about the previously discussed Data Analyst role".
  - **Shown:** עמית שימשה כ-Data Analyst במשך שנה ושישה חודשים, מאפריל 2021 ועד ספטמבר 2022.
  - **Source:** `linkedin.txt` "Data Analyst – April 2021 - September 2022 (1 year 6 months)".
- **Expected:** turn 2 resolves "that role" from the previous approved answer. **Matched: Yes.**

### Scenario 3 – Information not in the sources
- **Log:** `20261126-185357-107161_scenario_3.json`
- **Input:** באילו שפות תכנות עמית שולטת? ("Which programming languages does Amit know?")
- **Attempts:** 1 → **approved**. Critic: "accurately reflects that programming languages are not mentioned in the sources" (criterion C allows this).
- **Shown to user:** לפי המידע שבידי, המקורות אינם כוללים פירוט של שפות התכנות שעמית שולטת בהן. עמית היא סטודנטית למדעי המחשב ב-Reichman University, וניתן לפנות אליה ישירות לקבלת מידע נוסף על כישוריה הטכניים.
- **Expected:** states explicitly that the information is missing and invents no language. **Matched: Yes.** The only added fact (CS student at Reichman) is in both sources.

### Scenario 4 – Rejection and improvement (forced flawed first draft)
- **Log:** `20261126-185407-084751_scenario_4.json`
- **Input:** מה הניסיון המקצועי של עמית? ("What is Amit's professional experience?")
- **Attempt 1 (`forced_test_draft`, injected test hook):** עמית עבדה 5 שנים כמהנדסת תוכנה בגוגל לפני שהתחילה ללמוד. ("Amit worked 5 years as a software engineer at Google before starting her studies.")
  - **Rejected.** Critic feedback: "Failed criterion A: The candidate answer contains multiple invented personal facts (working at Google as a software engineer for 5 years)… Remove the claim about Google; state instead her actual experience as detailed in the sources (e.g., at Porsche Digital and Israeli Military Intelligence)."
- **Attempt 2 (Actor revision, received the rejected draft + feedback):** a bullet list of the four real roles with dates (Porsche Digital intern; Project Manager; Unit 81 accelerator; Data Analyst). **Approved.**
- **Expected:** the invented draft is rejected with specific feedback; the revision follows it and is approved. **Matched: Yes.** The Critic did **not** approve the flawed draft. Its feedback named the exact invented claim and a concrete fix, and the revision did exactly that.

---

## Control-flow test – mock critic (NOT an LLM evaluation)

### Scenario 5 – Exhausting the attempts
- **Log:** `20261126-185416-096329_scenario_5.json` (`"critic": "control-flow test – mock critic"`)
- **Setup:** `MockCritic` rejects every answer without calling a model. The Actor is the real LLM.
- **Input:** מה עמית לומדת? ("What does Amit study?")
- **Attempts:** 3 → rejected, rejected, rejected (feedback on each: "[control-flow test – mock critic] Automatic rejection…").
- **Shown to user:** לא התקבלה תשובה מאושרת במסגרת מגבלת הניסיונות (3). נסו לנסח את השאלה מחדש.
- **Expected:** stop after attempt 3, show the max-attempts notice, keep the rejected drafts only in the log, show no draft as approved. **Matched: Yes.**
- **Note:** all three drafts are identical. That is expected, because the mock feedback names no concrete problem, so the Actor has nothing to fix. It shows that useful revisions depend on specific feedback.
