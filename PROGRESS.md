# Progress record
## 2026-12-01 — Initial implementation
Codex prepared the [proposal](docs/proposal.md) in ac84dcb, implemented the generator, baseline, parser and optimization in 717656b and added the editor and archive in f0d5a3f. The [evaluation](docs/evaluation.md) records nine scenarios and eighteen planner runs. All seven automated tests passed. A weekly capacity diagnostic was added to explain when individual day caps make total coverage impossible.
 
Team members and named contributions are pending. At each weekly review append the date, actual contributors, completed work, experiment results, obstacles, decisions and commit or issue links. Suggested next experiment: test unfamiliar instructions with managers and measure the clarification rate.

## 2026-12-30 — ScheduleFlow Pro upgrade (AI-assisted)
- Refactored the domain, language, optimization and storage into independently testable modules. Added day-specific staffing, cross-training, neutral preferences, strict extraction validation, optional Gemini JSON extraction with mocked transport and an explicit human-review step.
- Improved the Streamlit planner, calendar, revision comparison, workload visualization, provenance archive and export. Added a consistent theme, launch script and CI configuration.
- Expanded evaluation to five seeds and six scenario types (60 planner runs), 26 hand-labeled offline extraction examples and 25 fairness experiments. All 15 positive scenarios returned verified schedules; all 15 negative scenarios were identified. See docs/evaluation.md for the fairness trade-off and limitations.
- Updated proposal, technical report, demo/viva guide and requirements traceability. The previous presentation remains historical. This update was performed with AI assistance; named team contributions and actual team weekly records must be completed from evidence, not fabricated.
- Next: each member reviews code and contributes genuine improvements; run the live Gemini benchmark with an authorized API key; verify live GitHub and rehearse a presentation on the team's laptop.
