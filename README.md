# ScheduleFlow Pro

**Natural-language workforce planning with verified constraint optimization**
PW26 · DSC02 DL_GenAI_90 · Final project 9

ScheduleFlow is a decision-support product for shift managers. Describe needs, inspect structured constraints, edit employee records and fixed assignments, generate a verified two-week schedule, compare against a greedy baseline, and export an audit trail. The application never publishes an infeasible or unverified CP-SAT schedule.

## Quick start (Windows)

Install **64-bit Python 3.12** from python.org and extract the project ZIP. In PowerShell, open the folder containing `app.py`:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Alternatively double-click `START_WINDOWS.bat`. For macOS/Linux:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

Open the local URL shown in the terminal (normally http://localhost:8501). Offline mode works without an API key. The pinned direct dependencies are OR-Tools and Streamlit; no GPU or paid service is necessary for the optimizer and offline language workflow.

## How to use

1. Select the normal scenario and choose a Monday start date. Inspect or edit the roster in **Employee roster**. It contains 20 fictional employees with qualifications, availability, and preferences.
2. In **Plan requirements**, describe staffing needs, then click **Interpret requirements**. Inspect the 14-day coverage table, weekly limits and objective weights. Ambiguity or conflict blocks planning.
3. Optionally select fixed employee assignments. Confirm the review checkbox. Click **Generate verified schedule**.
4. Open **Schedule & insights** for the calendar, coverage, violations, workload, preference satisfaction, baseline comparison and CSV export.
5. Edit instructions and re-interpret before solving. The revised plan includes a readable comparison, and each attempted solve is stored locally with its input, output, provenance and parent run.
6. In **Run history**, export the complete audit JSON. **Evaluation** displays actual reproducible benchmark data.

Example instructions (one rule per line; overlapping rules with different explicit values are flagged):

```text
Need 2 qualified people on the morning shift in week 1.
Need 3 evening employees on weekends.
At most 4 days in week 2.
Prioritize balanced workloads.
Prefer employee shift preferences.
```

Unspecified requirements use explicitly displayed defaults (two per shift per day; weekly cap five; fairness weight four and preference weight one). The default example explicitly requests fairness weight eight. Day 1 is Monday of week 1; day 8 is Monday of week 2. Week 1/2, weekdays, weekends, named days and numbered days are supported in the offline grammar. A day has morning/evening shifts and exact staffing. Each employee may work at most one shift per day. This is not a labor-law compliance system.

## Optional Gemini AI mode

Create a Gemini API key in your own Google AI Studio account. In the sidebar choose **Gemini AI**, enter the key (or set the environment variable), and enter an available model ID. The default configurable model ID is `gemini-2.5-flash`; model availability and quota depend on your account. Example in PowerShell:

```powershell
$env:GEMINI_API_KEY = 'YOUR_KEY'
$env:GEMINI_MODEL = 'gemini-2.5-flash'
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Never commit a key. The key is used in the request header and not written to the run database. Only manager instruction text is sent to Google; do not include sensitive information. The API may charge or rate-limit requests. The LLM only extracts a bounded JSON schema. The same strict validation, conflict detection, manager review, CP-SAT solver and independent audit run in both modes. API failures are visible; there is no silent fallback. Use offline mode for a reliable no-network demo. **Live Gemini calls have not been verified without a real key.** Mocked transport success/failure, malformed JSON, extra fields, contradictions and bad types are tested.

## Test and reproduce

```powershell
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe evaluate.py
```

For an optional live evaluation (26 API requests, quota/cost may apply):

```powershell
.\.venv\Scripts\python.exe evaluate.py --gemini
```

The offline benchmark is hand-labeled and in-repository, not a held-out external dataset. Live Gemini results are separately written to `docs/gemini_language_results.csv`, never substituted for offline results. Tests include Streamlit AppTest integration. GitHub Actions runs tests and evaluation on push/PR. The results may vary in timing and feasible incumbents due to time-limited optimization.

## Source tree

```text
app.py                       Streamlit planning interface
scheduleflow/domain.py        roster generator, strict data validation
scheduleflow/language.py      offline grammar, optional Gemini adapter
scheduleflow/optimizer.py     CP-SAT solver, independent audit, greedy baseline
scheduleflow/storage.py       SQLite run ledger
scheduleflow/benchmark.py     hand-labeled language benchmark
evaluate.py                   reproducible solver/language/fairness evaluations
test_schedule.py              automated regressions and UI integration
.github/workflows/ci.yml      continuous integration
.streamlit/config.toml        dashboard theme
PROGRESS.md                   dated development records
docs/                        proposal, technical report, evaluation, demo, results
```

- [Project proposal](docs/proposal.md) · [Technical report](docs/technical_report.md)
- [Evaluation and limitations](docs/evaluation.md) · [Presentation/demo guide](docs/demo_and_viva.md)
- [Requirements traceability](docs/requirements_traceability.md) · [Real team contribution template](docs/team_contributions.md)

## GitHub handover

The supplied updated `ScheduleFlow-Pro.bundle` preserves the original five proposal-first commits and includes new dated development commits. The ZIP includes the working source and a copy of the bundle. To retain history, clone the bundle, rather than copying all source into a new empty repository:

```powershell
git clone -b main ScheduleFlow-Pro.bundle ScheduleFlow-Team
cd ScheduleFlow-Team
gh auth login
gh repo create ScheduleFlow-Team --private --source=. --remote=origin --push
```

If a team repository already exists, first check its actual branch/history and coordinate the update with the team. Do not overwrite or force-push. Invite the other members, fill in actual responsibilities, and push meaningful changes regularly. No live GitHub repository was created by this upgrade. Do not claim unverified member contributions or fabricate weekly records.

## Scope and privacy

Synthetic data only. Local SQLite records persist across sessions on the same machine and are not tenant-isolated. Do not expose the app publicly or upload real employee data without authorization, access controls, secure storage, and a retention policy. The product demonstrates decision support, not automatic labor compliance. The manager must approve the schedule before use.

The original v1 presentation is preserved under `docs/legacy/` for historical reference; use the updated demo and presentation guide for v2 metrics.
