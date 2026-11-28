# STATE — resume-assistant

Type: project
Status: active
Last touched: 2026-11-28

<!-- Machine-maintained by /save-session Step 6b. Do not hand-edit rows or dates. -->

## What

FastAPI + Anthropic backend for "Fragen an meinen Lebenslauf" on sumanthreddy.de: answers recruiters from a fixed corpus plus one read-only GitHub tool.

## Doing

- Nothing in progress. Question log collects real visitor questions (on since 2026-11-27).

## Resume here

- Around 2026-12-05: review the question log (`question-log-review`), then one full 30-case eval on prompt `5e93e43`, hand-graded; check `frontend` and `data-engineer` end without the e-mail. One live eval at a time. Handoff: harness/sessions/resume-assistant/2026-11-28-rule3-email-pointers-session.tmp

## Pipeline

- See BACKLOG.md.

## Landmines

- The Rostock entry is never added to the corpus (user's explicit exception).
- A corpus pushed after a restart loads only after the 1-hour TTL or another restart.

## Done

- 2026-11-28 — start-en language hint (`70dbdac`), document-attribution and e-mail auto-flags, CV→Lebenslauf rename (`a44b6fd`), rule 3 (`55faa74`); run -4 + rerun 28 OK, 1 partial, 0 FAIL (`ed5156b`, `a60d9c5`); `document-mentions-and-email-pointers` closed, frontend known partial (`091b0ce`).
- 2026-11-28 — full run on `55faa74` 28 OK, 1 partial, 0 FAIL (`6d3b47e`); rule-14 fit example `5e93e43` deployed, subset 4 OK (`621547e`); held-out `data-engineer` case (`119ad94`), first run OK (`1b19bf2`); `german-mother-tongue-invented` closed (no recurrence in runs -4, -5).
- 2026-11-28 — previous Resume here (full eval checking `364896d`, close `document-mentions-and-email-pointers`) done: runs -4/-5 and `091b0ce`.
- 2026-11-28 — colleague tone (`e461864`), date-aware periods, source-line rewrite (`9c5906e`), answer-language hint (`70dbdac`), question log on; full run 24 OK, 5 partial, 0 FAIL (`84f50e7`); prompt `364896d` deployed.
