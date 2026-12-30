# ScheduleFlow — Natural-Language Workforce Scheduling
**Project 9 | PW26 DSC02 DL_GenAI_90**

## Problem, users and objectives
Shift managers must reconcile demand, skills, availability, work limits, employee preferences and fixed commitments. Manual planning is error-prone, particularly after changes. ScheduleFlow translates manager instructions into validated constraints, computes a reproducible roster, detects infeasibility and supports human review. Employees benefit from visible workload and preference measures; managers make the final decision.

## Requirements
Functional: capture staff availability, qualifications and shift demand; extract structured rules; validate hard/soft rules; optimize using CP-SAT; explain infeasibility and ask for clarification; edit and re-solve with a comparison. Nonfunctional: enforce constraints outside the LLM; retain original inputs and results; bound search runtime; distinguish feasibility statuses; report fairness and preference satisfaction transparently.

## Architecture
```mermaid
flowchart LR
 A[Manager] --> B[Streamlit editor]
 B --> C{Language engine}
 C --> D[Offline parser]
 C --> E[Gemini structured JSON]
 D --> F[Strict schema and semantics]
 E --> F
 F --> G[Manager review]
 G --> H[CP-SAT]
 G --> I[Greedy baseline]
 H --> J[Independent audit]
 I --> J
 J --> K[Calendar and metrics]
 K --> L[SQLite history and export]
 K --> B
```
The trusted program, never the LLM, applies constraints. Gemini is optional and receives only typed instructions, not the roster or a solver execution tool. The interface blocks planning until reviewed and flags stale results. A separate independent audit verifies coverage, assignment validity, pins, weekly caps and score.

## Dataset access and license
Generate synthetic records using a fixed seed, 20 employees, two shifts per day across two Monday–Sunday weeks. V2 includes cross-training and neutral preferences. Labeled feasible scenarios: normal, weekend demand and cross-training; infeasible: shortage, contradictory weekly capacity and invalid pin. No real employee data or restricted dataset copies. OR-Tools is an Apache-2.0 optimization library, not a dataset. Python, Streamlit and SQLite provide the local application. External LLM access requires user credentials and terms; no keys committed.

## Methodology and baseline
Use a deterministic grammar and an optional Gemini structured-output adapter. Validate JSON keys, exact types, bounds, duplicate days and contradictory updates; request clarification on unsupported instructions. Model one binary decision per employee-day-shift. Exact demand, eligibility, one shift per day, weekly caps and pins are hard rules. Minimize weighted workload spread plus unfulfilled expressed preferences. Compare against a deterministic greedy planner receiving identical inputs. An independent verifier rejects invalid candidate schedules.

## Evaluation plan
Report verified coverage, hard violations, objective, solve time, workload range and preference-match rate. Compare matching feasible cases only. Include timeouts, ambiguity, contradictory instructions, schema rejection, archive round-trip, edited UI runs and infeasibility. Evaluate language on hand-labeled exact outcomes; separately evaluate live Gemini when credentials are available. Sweep objective weights, and distinguish solver statuses. Limit solver runtime to 1–30 seconds in the app.

## Milestones and responsibilities
| Stage | Proposed role (names pending) | Evidence |
|---|---|---|
| 1 | Data/evaluation lead | Seed generator, labeled scenarios, reference baseline |
| 2 | Optimization lead | Mathematical model, independent verifier, diagnostic tests |
| 3 | Interface/language lead | Structured extraction, manager editor, Gemini integration, history |
| 4 | All three | Cross-review, reproduce benchmarks, test UI, rehearse and document results |

## Risks and mitigations
Unknown phrasing: ask for explicit requirements. LLM hallucination or schema violation: strict validation and confirmation. Conflicting pins: report conflict; never publish partial as valid. Timeouts: report UNKNOWN or feasible incumbent accurately. Bias in fairness: explain weighting, workload normalization limitations, and neutral preferences. Data privacy: synthetic/default local workspace; no real roster is required. API quota: offline mode. Team must independently record actual contributions and ongoing GitHub development.

**Revision note:** This is the v2 proposal aligned with the current application. Original proposal-first commit is preserved in Git history. Named ownership and actual weekly work must be supplied by the three team members.
