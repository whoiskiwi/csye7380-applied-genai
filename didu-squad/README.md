# Multi-Agent Emergency Response Coordination

CSYE7380 mid-term project. A synthetic emergency-response environment (incidents, hospitals,
ambulances, rescue teams, doctors and nurses) coordinated by autonomous agents built with the
**OpenAI Agents SDK**. Agents exchange structured messages and negotiate when their priorities
conflict; a rule-checking CAD layer executes only valid actions. To show what negotiation itself is
worth, we compare the agents against rule baselines and against the **same agents with negotiation
turned off** (an ablation: same models, same prompts, only the negotiation steps removed).

- **Final report (English, start here):** [`docs/final_report.md`](docs/final_report.md) — environment, agents, negotiation, evaluation, iteration history, results (baselines, round 3 and round 4), discussion, reproducibility
- Assumptions and calibration: [`docs/assumptions.md`](docs/assumptions.md)
- Results (final run, round 4: 3 scenarios × 19 never-seen seeds, 57 pairs, with baselines and round 3 side by side): [`docs/results_round4.md`](docs/results_round4.md); round 3 in [`docs/results.md`](docs/results.md) and [`docs/results_new_seeds.md`](docs/results_new_seeds.md); earlier rounds in `docs/results_round1.md`, `docs/results_round2.md`
- Experiment log (what each run showed, what we changed, why negotiation adds little here): [`docs/experiment_log.md`](docs/experiment_log.md)
- Workflow figure: [`docs/assets/workflow.png`](docs/assets/workflow.png)
- Running on the Explorer GPU cluster: [`hpc/README.md`](hpc/README.md)

## Agents

| Agent | Role | Model |
|---|---|---|
| Incident Assessment | duty supervisor: ranks all active incidents from the call-taker's (noisy) records, pre-alerts the hospital side, escalates mass-casualty incidents; reviews Dispatch's unit plan and counters when an urgent incident loses out to a less urgent one | qwen3:30b-a3b-instruct-2507 |
| Dispatch | sends ambulances and rescue teams, may pull an empty ambulance from a less urgent incident to an urgent one with none coming and send a second rescue team where two patients are trapped; proposes a destination for every load (speed first: nearest hospital that can take it) | qwen3:30b-a3b-instruct-2507 |
| Hospital Coordination | regional hospital coordination center: accepts / rejects / counters each proposal (specialty and capacity first), shares the regional reserve staff pool | qwen3:30b-a3b-instruct-2507 |
| Hospital ×3 | ED charge nurses: report how many red / yellow / green patients they will still accept, request staff, divert | qwen2.5:3b |
| Resource Allocation | incident commander: rules when agents cannot agree after 3 rounds (on a unit plan, a hospital or the staff pool) or when an incident escalates | qwen3:30b-a3b-instruct-2507 |

The 911 call-taker (a human role, simulated in code) and the CAD + hospital status board are plain
Python. Agents only propose; the CAD checks every action against hard rules (no double assignment,
no over-capacity admission, no refusal after departure, ...). Each agent also has a role-rule
check: if an answer breaks a rule of its own prompt, it is told which rule and answers once more,
and the second answer is used either way. Loads whose outcome cannot depend on the hospital (green
patients only, or a red patient no specialty-matched hospital can reach in time) go to the nearest
hospital that can take them, decided in code.

All models are free open-source models served by Ollama with an OpenAI-compatible API, so the SDK
code is the same as with OpenAI models; switching later only needs `backend: openai` in
`configs/models.yaml` and `OPENAI_API_KEY`.

## Methods compared

| Method | What decides | Negotiation |
|---|---|---|
| B0 | code: first come first served, nearest ambulance, nearest hospital that can take the patient | none |
| B1 | code: field-triage guideline rules (priority by dispatch code and red count, nearest capability-matched hospital inside the window) | none |
| MA-NoNeg | the five agent types, same information and actions | Dispatch's unit plan is executed as proposed; one transport round: Hospital Coordination can only accept or reject, a rejected load goes to the nearest hospital that can take it; no commander; staff pool first come first served |
| MA | the five agent types | Incident Assessment reviews and counters unit plans; up to 3 rounds of counter-proposals on units and on hospitals; commander rulings; negotiated staff pool |

Scenarios: S1 freeway pile-up (8 casualties, 2 trapped) + 11 background calls; S3 banquet food
poisoning (20 casualties) + 12 calls, one hospital short of nurses; S5 both major incidents at once
+ 10 calls. Six ambulances, three rescue teams (up to two per incident), three hospitals. Every method
runs on the same generated instances (fixed seeds).

## Setup

```bash
uv sync
export PYTHONPATH=src           # see note below
ollama pull qwen2.5:3b          # the hospital agents; the other agents use qwen3:30b-a3b-instruct-2507-q4_K_M
```

> On some macOS setups the `.venv` folder is marked hidden and Python skips its `.pth` files, so
> the editable install of `ers` is not found. Setting `PYTHONPATH=src` avoids this. `uv run --no-sync`
> keeps uv from re-creating the file on every run.

## Reproduce

```bash
uv run --no-sync pytest                                                         # 49 tests
uv run --no-sync python -m ers.data.generate --all --seeds 10-33                 # scenario data (fixed seeds)
uv run --no-sync python -m ers.data.call_text --all --seeds 0-2                  # call-taker notes written by the LLM (cached)
uv run --no-sync python -m ers.eval.run_experiments --config configs/exp_baselines.yaml   # B0, B1 (seconds)
uv run --no-sync python -m ers.eval.run_experiments --config configs/exp_smoke.yaml       # full pipeline, mock model (seconds)
uv run --no-sync python -m ers.eval.run_experiments --config configs/exp_round4.yaml      # final experiment, needs a GPU
uv run --no-sync python -m ers.eval.report runs/round4 --out runs/round4_results.md      # tables + paired statistics
uv run --no-sync python -m ers.eval.losses runs/round4 --out runs/round4_losses.md       # why patients were not served
uv run --with matplotlib python docs/assets/draw_round_comparison.py             # baselines vs rounds 3 and 4 figure
uv run --no-sync streamlit run app/streamlit_app.py                              # interactive replay
```

The final experiment ran on the Northeastern Explorer cluster: `sbatch hpc/run_mvp.sbatch configs/exp_round4.yaml`
(one Tesla V100 32 GB, Ollama 0.6.8; 4 processes share the model server, each takes every 4th seed; a short
check run first stops the job if the agents fail). Seeds run in order, so a job stopped by the 8-hour limit
still leaves complete seeds; `run_experiments --config configs/exp_round4.yaml --merge` keeps those, and
re-submitting the job continues with the missing runs (`--resume`).
The mock backend is a deterministic rule brain behind the SDK's `Model` interface; it checks the
pipeline and is **not** an LLM result.

Every LLM response is cached in `data/cache/llm/` keyed by model, prompt, tools and input. The cache
(about 123 MB) is not in the repository because of its size; it is available on request.
Set `cache_mode: replay` in `configs/models.yaml` to re-run an experiment with no model calls
and get identical results. Round 4 rebuilds in about a minute on a laptop (all 228 runs identical to
the cluster's):
`ERS_MODEL_STRONG=ers-qwen3-30b-a3b-instruct-2507-q4_k_m ERS_MODEL_FAST=ers-qwen2.5-3b uv run --no-sync python -m ers.eval.run_experiments --config configs/exp_round4_replay.yaml`
(the cache is keyed by the model names the cluster job used). Each run writes `runs/<experiment>/<run>/` with `events.jsonl`
(every event and message), `snapshots.jsonl` (state per minute), `decisions.jsonl`
(every transport decision vs the rule reference and the nearest-hospital baseline),
`metrics.json` and `manifest.json` (models, prompt versions, config hash).

## Visualization

`app/streamlit_app.py` replays any run minute by minute (play button or time slider):

- **Map & resources:** schematic map with incidents (by severity), ambulances and teams with their
  routes, hospitals; ER beds, doctors, nurses and load per hospital; unit status; the 911 call log
  with the LLM-written call-taker notes.
- **Agent activity:** each agent's status, sent / received / pending messages, latest proposal,
  and the full message stream (sender, recipient, type, incident, proposed action, reason, round).
- **Allocation & negotiation:** every negotiation thread with its rounds and outcome, accept /
  reject / counter counts, escalations to the commander, transport decisions vs the references.
- **Performance:** curves over time for patients at hospital / served in window, incidents waiting
  for a first unit, mean response time, and escalated conflicts / CAD-blocked actions; plus the run's
  final metrics (unserved critical incidents, utilisation, capability match, LLM usage, ...).
- **Method comparison:** all methods side by side on the same scenario and seed.
- **Baseline vs rounds 3 & 4:** means of B0 / B1 / MA-NoNeg / MA per round with 95% CIs, MA − B1
  paired differences (filled = p < 0.05), and the numbers as a table.

## Layout

```
configs/      assumptions, hospitals, resources, models, scenarios/, experiment configs
src/ers/env/        entities, travel time, START triage, staff & capacity, outcomes, CAD, simulator
src/ers/data/       scenario generator (fixed seeds), LLM-written call-taker notes, validation
src/ers/messaging/  structured message schema and bus
src/ers/agents/     prompts, SDK runtime (retries, role-rule checks), backends, cache, tools, output schemas
src/ers/policies/   B0 nearest, B1 rules, MA (full / no negotiation)
src/ers/eval/       metrics, experiment runner (parallel parts, resume, merge), paired statistics, report, loss breakdown
app/          Streamlit + Plotly visualization
hpc/          Explorer cluster scripts (setup, model download, Slurm job)
tests/        environment, data and agent pipeline tests
```
