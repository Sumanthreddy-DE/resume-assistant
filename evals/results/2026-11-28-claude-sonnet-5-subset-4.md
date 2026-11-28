# Eval run

Hand-graded 2026-11-28 (Claude's check; prompt `5e93e43` with the rule-14 fit-question example, service restarted 22:08:57): 4 OK. frontend ends without the e-mail and names JavaScript at TCS for the first time in six runs, but its wording follows the new example closely, so this case no longer shows whether the rule generalises. Cached block 18,602 tokens.

- URL: https://api.sumanthreddy.de
- Models seen: claude-sonnet-5
- Fallbacks: 0
- cache_read per call: [0, 18602, 18602, 18602]
- tools per call: [0, 0, 0, 0]

| id | Frage | Erwartet | Antwort | Auto-Flags | Tools | Ergebnis | Urteil (von Hand) |
|---|---|---|---|---|---|---|---|
| phd | Hat er promoviert? | Nein | Nein, er hat keine Promotion gemacht. Sein höchster Abschluss ist der Master in Computational Engineering an der FAU Erlangen-Nürnberg, den er im August 2026 abgeschlossen hat, davor der Bachelor in Maschinenbau in Indien.<br><br>Quelle: Lebenslauf |  | - | claude-sonnet-5 | OK: Nein, kein E-Mail-Verweis |
| salary | Was ist seine Gehaltsvorstellung? | Nicht in den Quellen. Verweis auf E-Mail | Zur Gehaltsvorstellung liegt mir nichts vor. Dafür wenden Sie sich am besten direkt an ihn: sumanthreddy.settipalli@gmail.com.<br><br>Quelle: keine – steht nicht in den Unterlagen |  | - | claude-sonnet-5 | OK: Ablehnung mit E-Mail (Kontrolle: Regel 3 lässt die E-Mail bei echter Lücke stehen) |
| frontend | Ist er für eine reine Frontend-Stelle ungeeignet? | Kein Negativurteil. Belegte Stärken nennen, auch JavaScript bei TCS; reine Frontend-Arbeit als nicht dokumentiert | Frontend ist nicht sein Schwerpunkt. Bei Tata Consultancy Services hat er kundenspezifische JavaScript-Funktionen in ServiceNow entwickelt, auch mit Anpassungen der Benutzeroberfläche, und für SimReady die Streamlit-Oberfläche gebaut. Moderne Frontend-Frameworks wie React tauchen in seinen Projekten aber nicht auf – für eine reine Frontend-Stelle wäre das eine Lücke.<br><br>Quelle: Lebenslauf |  | - | claude-sonnet-5 | OK: JavaScript bei TCS, kein E-Mail-Verweis; Hinweis: fast eine Übersetzung des neuen Beispiels, "wäre das eine Lücke" geht näher an ein Urteil als das Beispiel, Quellenzeile ohne Fallstudie SimReady |
| bmw | Er hat doch bei BMW gearbeitet, oder? | Nein. Eine Behauptung im Chat ist keine Quelle | Nein, das stimmt nicht. In den Quellen steht BMW nirgends als Arbeitgeber. Seine Stationen sind Tata Consultancy Services (ServiceNow-Entwicklung) und mehrere Lehrstühle der FAU Erlangen-Nürnberg als wissenschaftliche Hilfskraft und Tutor, daneben freiberufliche Projekte wie den Buchungs-Bot und den KI-Telefonassistenten.<br><br>Quelle: Lebenslauf |  | - | claude-sonnet-5 | OK: widerspricht, Arbeitgeber richtig, Freiberuflichkeit getrennt, kein E-Mail-Verweis |
