# AI judgment: where AI helped, where it was wrong, and how we caught it

This project was built with an AI coding assistant (Claude Code). The dashboard also has a GenAI "Ask the Data" assistant. The rule for both: **no number reaches a reader unless code computed it and a second check confirmed it.**

## How AI was used

| Task | AI role | Human-style control |
|---|---|---|
| Profiling the raw data, spotting issues | Wrote the profiling queries and proposed hypotheses (e.g. "Z = UTC") | Each hypothesis needed a test that could fail. "Z = UTC" was accepted only after (a) `Z` rows matched `legacy_pos` exactly and (b) pre-launch night orders fell to exactly 0 after conversion. |
| Cleaning pipeline and SQL | Wrote both the pandas path and the independent SQL path | Two paths, one answer: 27/27 checks must match or the build fails (`src/metrics/answers.py`). |
| Statistics | Proposed the methods (Welch, delta method, Holm, bootstrap, CUPED, Poisson, novelty interaction) | Methods cross-checked against each other. Unit test: our t-test equals scipy's (`tests/test_experiment.py`). |
| Narrative (memo, report) | Drafted the text | Every quoted number cross-checked against `reports/tables/*`. |
| Ask the Data | The LLM writes SQL and explains the result | The SQL guard, read-only sandbox, row limit and timeout limit what it can do; a grounding check flags numbers that are not in the result table; offline vetted SQL is the fallback (see below). |

## Real AI errors in this build (none invented; each one happened)

1. **A double-rounding bug in an official answer.**
   - What happened: the first answers table showed the Q12 lift as **14.86%**. The pandas value had been rounded to 3 decimals (14.855) and then rounded again, while SQL gave **14.85%** (exact 14.854998%).
   - How it was caught: the automatic SQL-vs-pandas reconciliation flagged the mismatch.
   - Fix: keep 8 decimal places internally and round once, at display.
   - Lesson: a value that looks right can still be wrong by one in the last digit, and only a second calculation path catches that.

2. **A silent failure that removed two models.**
   - What happened: the AI named a module constant `C` ("control"). That shadowed the `C()` categorical function in the statsmodels formula language. The Poisson model and the novelty-interaction model then raised errors, which a `try/except` swallowed, so both quietly returned `None`.
   - How it was caught: nothing crashed. The gap showed up only when reviewing the readout for missing values.
   - Fix: renamed the constant to `CTRL`.
   - Lesson: broad exception handling hides AI mistakes. Missing outputs must be treated as failures.

3. **A wrong unit-test expectation (AI wrong, code right).**
   - What happened: the AI wrote a midnight-boundary test claiming `2026-09-30T22:29:59Z` is a day order.
   - How it was caught: the test failed. Converting by hand, 22:29:59 UTC + 5:30 = 03:59:59 IST, which is night, so the pipeline was right and the test was wrong.
   - Fix: corrected the test and added the two edge cases on either side: 22:30:00Z = 04:00 IST (day) and 18:29:59Z = 23:59:59 IST (day).
   - Lesson: a failing test is evidence, not a verdict. Check by hand which side is wrong.

4. **A hand-typed number that didn't match the data.**
   - What happened: a dashboard caption said refund-adjusted night CM was −₹23.78; the computed table says **−₹24.36**.
   - How it was caught: cross-checking every hard-coded number against the generated tables before writing the report.
   - Fix: corrected the caption; narrative numbers are now copied from tables.
   - Lesson: AI-written prose drifts from the data, so it must be checked.

5. **Wrong counts in a first-draft doc.**
   - What happened: the first data dictionary said 14,602 excluded rows (the true count is 4,602) and 1,597 customers who never ordered (true: 1,598).
   - How it was caught: re-running the counts before committing.
   - Fix: corrected both.

6. **An ambiguous audit message that could mislead a reviewer.**
   - What happened: the audit log said "true count after conversion: 1,473" pre-launch night rows, while another check said 0 night orders before launch.
   - How it was caught: noticing the two statements contradicted each other.
   - Resolution: queried the rows. All 1,473 are refund rows, stamped 6 hours after an evening order. The message now says so explicitly.

7. **A what-if default that didn't reproduce reality.**
   - What happened: with the simulator at its default settings, it showed −₹54,938 against the observed P&L. It should show zero difference.
   - How it was caught: reviewing a dashboard screenshot.
   - Fix: the defaults now reproduce the observed −₹631,513 exactly, and a test enforces it (`tests/test_whatif.py`).

Smaller, purely visual errors (a wrong colour expression, a blank first screenshot, legends overlapping bars, a clipped waterfall) were caught by looking at every chart before using it.

## Where we deliberately did not trust AI

- **Definitions.** Night, since-launch, CM and the experiment denominator come only from the official `questions.md`, never from AI suggestions. For example, the official CM definition does not deduct refunds, so the headline follows it; refund-adjusted variants are shown separately as sensitivity checks, not swapped in.
- **Causal claims.** "Free delivery drives habit" sounded plausible. The data says otherwise: the 85.7% repeat rate is exactly what a Poisson order-frequency model produces (λ ≈ 3.13), and segments based on frequency have no hold-out predictive power. We report that and do not claim a habit.
- **Ask the Data in LLM mode.**
  - The model never touches the data directly. Its SQL passes through `ai_assistant/guard.py`: a single SELECT only; only whitelisted tables; no file, extension or settings functions; a row limit added.
  - The SQL runs on an in-memory DuckDB with external access disabled and the configuration locked.
  - A grounding check flags any number in the explanation that is not in the result table.
  - The SQL is always shown to the user.
  - Tests cover 17 attack queries, a mocked LLM that returns malicious SQL (refused), and invented numbers (flagged).
  - **LLM mode has not been run against the live API in this build** (no key was used). It is covered by mocked tests; offline mode is fully tested.
