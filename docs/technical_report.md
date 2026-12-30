# ScheduleFlow Pro — Technical Report
PW26 DSC02 DL_GenAI_90 | Project 9 | Version 2.0 | 30 December 2026

## Abstract
ScheduleFlow supports managers in interpreting staffing requirements and constructing two-week rosters. It combines optional Gemini structured language extraction with trusted validation, a deterministic offline baseline, exact OR-Tools CP-SAT optimization, and an independent schedule audit. An editable Streamlit workspace allows constraint review, revisions, availability and pin editing, visualization and export. The reproducible offline evaluation includes 30 labeled scenarios, 60 method runs, 26 hand-labeled language cases and 25 fairness sensitivity runs. All 15 feasible CP-SAT scenarios returned verified schedules with full coverage and zero violations, and all 15 infeasible scenarios were identified. The model-based language path is implemented and mock-tested but has not been evaluated live without credentials.

## 1. Scope and product rationale
The user is a shift manager responsible for qualified staffing. Demand may differ across days, and availability, qualifications and weekly limits interact. The system assists decision-making rather than pretending a large language model can reliably assign a feasible roster. Workers' preferences and balanced workloads may conflict; the manager chooses objective priorities.

## 2. Design and implementation
- **Domain**: the generator supplies 20 synthetic employees, availability on fourteen days, qualifications for morning/evening, cross-training, and optional neutral preferences. All domain inputs are checked before solving. Repeated seeds reproduce the same roster.
- **Extraction**: the offline engine parses supported explicit English clauses. Gemini optionally receives the same raw text and generates a bounded JSON envelope containing demand, weekly cap, fairness or preference updates and clarification questions. The adapter rejects malformed JSON, provider failures and incomplete responses. The trusted interpreter rejects unknown fields, wrong types, out-of-range values, conflicting updates and unsupported instructions. The user must review accepted rules before solving.
- **Planning**: CP-SAT models binary variables. The greedy method supplies a reproducible comparison. No LLM-generated assignment is directly used. Solver status is never overridden by narrative text.
- **Audit**: a separate counter-based verifier checks missing/excess coverage, eligibility, multiple shifts per day, weekly overages, missing pins, malformed and duplicate assignments. Objective recomputation also must match the solver. Invalid or unverified schedules are not published as usable results.
- **Interface**: five tabs for requirements, roster, results, history and evaluation; interactive fixed assignments; calendar, workload charts, baseline comparison, revision differences and CSV/JSON downloads. Input fingerprint marks stale outcomes. SQLite stores the original instructions, model ID, structured result, employee data, validated rules, pins, solver results, baseline, runtime limit, parent run and timestamp. No API credentials are stored in the ledger.

## 3. Optimization model
Let E denote employees, D={1,…,14}, S={morning, evening}, and x[e,d,s] be binary. Required staffing is R[d,s]. A[e,d,s] is eligibility (availability and qualification), C[w] the weekly cap, P the set of fixed assignments, and p[e] a preferred shift or neutral.

Hard constraints:
1. For each d,s: sum_e x[e,d,s] = R[d,s].
2. For all e,d,s: x[e,d,s] <= A[e,d,s].
3. For each e,d: sum_s x[e,d,s] <= 1.
4. For each e,w: sum_(d in week w,s) x[e,d,s] <= C[w].
5. For each (e,d,s) in P: x[e,d,s] = 1.

Let L[e] = sum_(d,s) x[e,d,s], U=max_e L[e], V=min_e L[e]. Optimize alpha(U−V) + beta*sum of assignments differing from a non-neutral preference. Integer weights are validated in 0..20. Lower scores are better only with identical weights and comparable feasible inputs. This is workload balance by shift count, not contractual equity.

CP-SAT uses one search worker and a configurable time limit. OPTIMAL means proof of objective optimality, FEASIBLE a verified incumbent, INFEASIBLE a proof of contradiction, UNKNOWN no conclusive result, MODEL_INVALID a model problem. Greedy PARTIAL is never presented as feasible. Assumption literals yield a sufficient conflict set, not necessarily a minimal one. Capacity, qualification and pin checks produce actionable explanations.

## 4. Evaluation methodology and interpretation
See `evaluation.md`, `results.csv`, `language_results.csv`, `fairness_sensitivity.csv`, and `summary.json`. Five seeds × six scenarios × two methods; feasibility is evaluated on predefined scenario labels. Compare objective only across paired feasible schedules. Preference match excludes neutral assignments. Timings include model construction and are machine-dependent. The benchmark is synthetic and built alongside the system; it is not evidence of production generalization. For live Gemini evaluation, use `python evaluate.py --gemini` with an authorized key; absent credentials, only offline extraction and mock-provider integration are reported.

## 5. Failure and limitation analysis
- Missing/ambiguous language: clarify rather than assume a rule; default values are always visible. Supported grammar covers explicit counts, dates within a fourteen-day window, limits and two objective weights; no free-form employment law or complex contract reasoning.
- LLM output can be semantically wrong even if valid JSON. User review is required. Live model accuracy, latency and quota behavior remain unverified. Provider response schema is not a substitute for checking semantics.
- Feasibility may change after edits. Conflict diagnostics are explanations from deterministic checks and assumption cores; they need not characterize every possible fix.
- Workload range can conflict with preference satisfaction and ignores hours, wages, employee contracts, night-rest requirements and accommodations. Preference metric excludes neutral records. A real deployment needs independent policy and legal review.
- SQLite is local single-manager storage with no authentication, encryption or tenant separation. Do not use real private staff records or deploy publicly as-is.
- Synthetic benchmarks use two shifts and 20 employees. Scale, usability, other languages, larger rosters and external held-out evaluation remain future work.

## 6. Reproduction, ownership and academic integrity
Use the README commands with Python 3.12. All test and evaluation scripts are executable without a key. The Git bundle retains proposal-first history; development added during this upgrade is dated accurately. Team names, contributions, real GitHub URL and final live demo evidence must be supplied by the actual group. Do not present AI-generated implementation as individually authored work without following the course's disclosure rules. Every member should understand the optimizer, parser, evaluation and UI.

## References
1. Course project specification, GenAI_Projects_DSC_90 (1).pdf, project 9, pp. 17–18.
2. Google OR-Tools, CP-SAT solver: https://developers.google.com/optimization/cp
3. Google Gemini API, structured outputs: https://ai.google.dev/gemini-api/docs/structured-output
4. Google Gemini API, generateContent: https://ai.google.dev/api/generate-content
5. Streamlit documentation: https://docs.streamlit.io/
