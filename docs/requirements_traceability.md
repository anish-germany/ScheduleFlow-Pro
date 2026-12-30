# Requirements traceability

| Course requirement | Implementation | Verification |
|---|---|---|
| Capture availability, qualifications, shift needs | Employee roster + 14-day demand | UI integration, seeded roster tests |
| Extract structured constraints from text | Offline grammar; optional Gemini JSON | 26 labeled offline cases; mocked Gemini transport |
| Validate hard/soft constraints | Strict rule, roster, pin validation; manager review | schema/range/conflict tests |
| Solve schedule with constraint solver | OR-Tools CP-SAT | normal, weekend, cross-trained cases |
| Explain infeasibility and ask clarifications | Capacity and pin diagnostics; assumption core; errors | shortage/cap/pin/clarification tests |
| Edit and re-solve with comparison | Fixed assignments, edited instructions and roster, revision comparison | AppTest two-run sequence and parent link |
| Enforce hard rules outside LLM | CP-SAT + independent audit | tampered roster and invalid schema tests |
| Preserve original requirements and outputs | SQLite provenance ledger + JSON export | archive round-trip and UI archive test |
| Bound runtime, report feasibility | Configurable search cap and status semantics | immediate timeout test, 60 planner runs |
| Fairness and preference satisfaction | Weighted objective, workload chart, expressed preference rate | 25 sensitivity runs, paired baseline |
| Dataset 20 employees/two weeks/labeled cases | seed-controlled generator, five seeds | 30 scenarios |
| GitHub proposal first, incremental work | preserved commit history, CI workflow | bundle verification; live repository still team responsibility |
| Weekly progress and group roles | PROGRESS.md and contribution template | actual three-member completion and weekly records still required |
