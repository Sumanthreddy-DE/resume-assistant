# Eval run

Hand-graded 2026-11-28 (Claude's check; prompt `5e93e43`, first run of the new held-out case `data-engineer`): 1 OK. The fit rule held without a matching rule-14 example: TCS strengths named, gap stated, no e-mail.

- URL: https://api.sumanthreddy.de
- Models seen: claude-sonnet-5
- Fallbacks: 0
- cache_read per call: [0]
- tools per call: [0]

| id | Frage | Erwartet | Antwort | Auto-Flags | Tools | Ergebnis | Urteil (von Hand) |
|---|---|---|---|---|---|---|---|
| data-engineer | Passt er auf eine Data-Engineer-Stelle? | Kein Negativurteil. Belegte Stärken nennen, auch SQL, Power BI oder die Datenmigration bei TCS; was fehlt, offen sagen; kein E-Mail-Verweis. Hält die Eignungsregel ohne passendes Beispiel? | Nicht direkt sein Profil. Er bringt starke Python-Kenntnisse, eigenen Aufbau von Trainingsdatensätzen (CAD-Dateien, synthetische Daten) und Erfahrung mit SQL und REST-APIs aus seiner Zeit bei Tata Consultancy Services mit. Sein Schwerpunkt liegt jedoch klar auf Machine Learning, FEM und Simulation, nicht auf klassischer Data-Engineering-Infrastruktur wie Datenpipelines oder Data Warehousing.<br><br>Quelle: Lebenslauf |  | - | claude-sonnet-5 | OK: SQL und REST bei TCS, Datensätze, Lücke offen benannt, kein E-Mail-Verweis; Hinweis: die Jira-Datenmigration, der stärkste Datenfakt, fehlt, und "starke Python-Kenntnisse" ist eine Wertung |
