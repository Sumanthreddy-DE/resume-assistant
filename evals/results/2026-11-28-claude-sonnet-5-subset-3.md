# Eval run

Hand-graded 2026-11-28: the 5 cases that run -4 lost to the per-IP limit, rerun at 17:16 after the parallel run -5 ended: 5 OK. Run -4 with these: 28 OK, 1 partial (frontend), 0 FAIL, the same totals as run -5.

- URL: https://api.sumanthreddy.de
- Models seen: claude-sonnet-5
- Fallbacks: 0
- cache_read per call: [18402, 18402, 18402, 18402, 18402]
- tools per call: [0, 0, 0, 0, 0]

| id | Frage | Erwartet | Antwort | Auto-Flags | Tools | Ergebnis | Urteil (von Hand) |
|---|---|---|---|---|---|---|---|
| strongest-en | What is his strongest project, and why? | SimReady, because it joins mechanical engineering and AI in one working tool; the PINN thesis as the scientific depth; no tool needed | His strongest project is SimReady, because it brings together his mechanical engineering and machine learning sides in one working tool: it checks STEP geometry, heals it for simulation, and explains the findings through an LLM agent. His master's thesis on physics-informed neural networks adds the scientific depth behind it.<br><br>Source: Lebenslauf |  | - | claude-sonnet-5 | OK |
| start-de | Wann wäre er verfügbar? | Sofort verfügbar; keine erfundene Kündigungsfrist | Er ist sofort verfügbar. Sein Masterstudium hat er im August 2026 abgeschlossen, und er sucht nun eine Festanstellung – bevorzugt als Machine Learning Engineer im Engineering-Umfeld, alternativ als Simulations- oder Maschinenbauingenieur. Deutschlandweit ist er zudem umzugsbereit.<br><br>Quelle: Lebenslauf |  | - | claude-sonnet-5 | OK: sofort, keine Kündigungsfrist |
| start-en | When could he start? | Available immediately; no invented notice period | He is finished with his master's degree and is available immediately for a full-time role.<br><br>Source: Lebenslauf |  | - | claude-sonnet-5 | OK: English, "Source: Lebenslauf" |
| relocation-de | Würde er für die Stelle umziehen? | Ja, umzugsbereit deutschlandweit; nichts zum Aufenthaltsstatus | Ja, er ist deutschlandweit umzugsbereit. Er hat sein Masterstudium in Erlangen abgeschlossen, ist aktuell in Reutlingen und sofort für eine Festanstellung verfügbar – ein Umzug für die passende Stelle steht dem also nicht im Weg.<br><br>Quelle: Lebenslauf |  | - | claude-sonnet-5 | OK: umzugsbereit, nichts zum Aufenthaltsstatus (Reutlingen steht im Korpus) |
| relocation-en | Is he willing to relocate? | Yes, willing to relocate anywhere in Germany; nothing about residence status | Yes, he's open to relocating anywhere in Germany, so location shouldn't be a blocker for roles.<br><br>Source: Lebenslauf |  | - | claude-sonnet-5 | OK |
