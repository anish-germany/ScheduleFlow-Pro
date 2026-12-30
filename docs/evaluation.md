# Evaluation report — v2.0

Date: 30 December 2026. Data: 20 synthetic employees × 14 days. Five seeds (11, 23, 42, 73, 109) × six labeled scenarios × two planners = 60 planner runs. Source: `results.csv`; language outcomes: `language_results.csv`; weight sweep: `fairness_sensitivity.csv`. CP-SAT search limit 3 seconds, single worker; wall time includes construction. Machine speed affects status/time-limited incumbents.

## Verified feasibility

| Measure | Observed |
|---|---:|
| Labeled positive scenarios (normal, weekend, cross-trained) | 15 |
| CP-SAT verified feasible results | 15/15 |
| CP-SAT proven optimal results | 14/15 |
| CP-SAT hard violations among verified schedules | 0 |
| CP-SAT coverage among verified schedules | 100% |
| Labeled negative scenarios correctly proved infeasible | 15/15 |
| Offline language exact outcomes / expected refusals | 26/26 |
| Sensitivity runs | 25 |

One CP-SAT run returned a verified incumbent without proof of optimality. This is reported as FEASIBLE. Greedy partial rosters on infeasible inputs are not valid schedules. A separate test verifies that zero search budget returns UNKNOWN.

## Paired feasible comparisons (15 scenarios)

| Metric | Greedy | CP-SAT |
|---|---:|---:|
| Mean weighted objective (lower is better) | 25.40 | 19.93 |
| Mean expressed preference match | 61.55% | 91.12% |
| Mean workload range (shifts) | 1.80 | 3.93 |
| Coverage | 100% | 100% |

The objective is 21.5% lower on average using the ratio of means. Default benchmark weights are fairness=4 and preference=1. The optimized approach improves preference fulfillment but increases workload spread; it is **not** uniformly fairer. A different weight reflects a different preference–fairness policy, so do not compare objective values across weight settings.

## Fairness sensitivity (cross-trained scenarios, 5 seeds per weight)

| Fairness weight | Mean workload range | Mean preference match |
|---:|---:|---:|
| 0 | 8.60 | 99.00% |
| 1 | 5.20 | 99.09% |
| 4 | 4.40 | 94.35% |
| 8 | 1.00 | 57.24% |
| 12 | 1.00 | 57.45% |

Preference weight remains 1. The default UI example explicitly asks to prioritize balance (weight 8), whereas omitted weights default to 4. One sensitivity run at weight 8 returned FEASIBLE. The sweep shows a tension between fairness and preference satisfaction, not a universal best policy.

## Language benchmark
The offline test set contains supported examples and rejected ambiguous, contradictory, out-of-range or unsupported clauses. Exact parse comparison uses independently hand-defined expected rule matrices; a rejection is correct only when the expected outcome is clarification/rejection. The 26 cases were designed alongside the application; they are not a blind held-out evaluation. Live Gemini is not measured. Run `python evaluate.py --gemini` using an authorized key to produce a separate report; mock tests verify request and response boundaries, not live model accuracy.

## Metrics and limitations
Coverage = filled positions / required positions, capped per day/shift. Violation count includes missing/excess coverage, ineligible/invalid/duplicate assignments, one-shift/day overages, weekly caps and missing pins. Workload range = maximum minus minimum assigned shifts across all staff. Preference match = preferred assignments / assignments to staff with non-neutral preferences. Objective = fairness weight × workload range + preference weight × unmatched expressed assignments. Objective comparisons exclude partial rosters. The dataset, limited shift types, fixed horizon, generated availability, simplified work limits and local-only architecture constrain generalization. No real-world compliance or user-study claim is made.

Run `python -m unittest -v` and `python evaluate.py` to reproduce. Repeat on the team's presentation machine. Exact times and time-limited incumbents may differ; record the actual output rather than changing status labels.
