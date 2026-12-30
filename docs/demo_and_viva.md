# ScheduleFlow Pro — presentation and live demonstration guide

Suggested 8-slide content (updated v2 data, not a PowerPoint deliverable):

1. **ScheduleFlow Pro** — natural-language workforce scheduling; course, team, date (complete actual names).
2. **Problem and product:** manager must satisfy demand, skills, availability and fair staffing. Natural instructions → verified roster rather than an LLM-generated timetable.
3. **Architecture:** offline/Gemini extractor → schema and semantic validation → human review → CP-SAT + greedy baseline → independent audit → calendar and SQLite ledger. Distinguish the optional live API from the tested offline path.
4. **Mathematical formulation:** binary employee/day/shift decisions; hard eligibility, exact coverage, one shift/day, weekly caps and pins; soft workload spread and preferences; solver statuses.
5. **Evaluation:** five seeds, six scenarios, 60 method runs; 15/15 feasible CP-SAT scenarios with 100% coverage / zero hard violations; 15/15 negative scenarios detected. Show the objective comparison from results.csv, not a claim that the solver is always optimal.
6. **Language and fairness:** 26/26 labeled offline outcomes; Gemini adapter mock-tested, live metrics pending. Show fairness sensitivity from CSV. More preference fulfillment may increase workload imbalance.
7. **Live demo:** normal plan, changed weekend demand, conflict case, clarification, saved run export.
8. **Limitations and team work:** synthetic scope, no real entity data, bounded language, no production security, no live API evaluation until key provided. Show actual team credits and ongoing GitHub evidence.

## Demo (5–7 minutes)
1. Start locally with offline mode and seed 42. Check the roster and show cross-training, availability, neutral preferences.
2. Click Interpret requirements, review and approve, Generate. Show verified 56 assignments, workload chart, objective and coverage.
3. Replace instructions with `Need 3 evening employees on weekends.` Interpret and approve. Generate, compare 60 assignments and the after/before roster. Restore prior rules if desired.
4. Choose weekly conflict scenario. Interpret and generate; explain 28 positions needed per week vs at most 20 under a one-day cap. The absence of a publishable timetable is a correct result.
5. Enter `We need a few more staff on busy days.` Show clarification and blocked solve. Open history and export JSON.
6. If the team has already verified its API key and quota, use Gemini mode for one supported rephrased instruction and show validated JSON. Otherwise explicitly disclose API mode as implemented but not live-tested; do not imply a mock is actual Gemini.

## Viva practice
- Why not ask an LLM to directly produce a roster? It cannot prove feasibility; CP-SAT models constraints, independent audit checks output.
- What is x[e,d,s]? Binary assignment variable for an employee, day and shift.
- Why exact staffing rather than at-least staffing? The product interprets demand as intended headcount; overstaffing is a violation, a documented modeling choice.
- What is a hard vs soft rule? Hard rules must hold; soft preferences contribute to the weighted objective.
- What does FEASIBLE mean? Valid incumbent without proof of optimality. UNKNOWN is not proof of infeasibility.
- Why use the greedy baseline? A quick deterministic heuristic on equivalent inputs; compare coverage and objective only when valid.
- How do you validate Gemini? Strict JSON fields/types/ranges, conflict detection, human review; no model-generated code or solver execution.
- Why might fairness become worse despite a better objective? Weights trade off load spread vs preferred assignments. A score improvement is not always a fairness improvement.
- Why is the conflict set not necessarily minimal? Assumptions return a sufficient set; removing one arbitrary rule may not resolve all conflicts.
- What is stored? Inputs, validated constraints, staff snapshot, pins, results, baseline, provenance, timestamps, revision links. No key.
