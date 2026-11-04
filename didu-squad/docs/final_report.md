# Multi-Agent Emergency Response Coordination — Final Report

CSYE7380 Applied Generative AI, mid-term project · Qi Chen

## Abstract

We built a synthetic emergency-response environment (incidents with victims, severity and time windows;
three hospitals with ER beds, doctors and nurses; six ambulances; three rescue teams; a shared reserve
staff pool) and a team of LLM agents, written with the **OpenAI Agents SDK**, that coordinate it. The
agents have different roles and deliberately conflicting goals. They exchange structured messages and,
when they disagree, negotiate in up to three rounds before an incident commander agent rules. A
rule-checking CAD layer executes only valid actions. All models are free open-source models (Qwen,
served by Ollama on the Northeastern Explorer GPU cluster), and every model response is cached, so the
results can be replayed exactly without a GPU (the cache is kept outside the repository because of its
size).

We compare four methods on identical generated instances: two rule baselines (B0 nearest, B1
field-triage rules), the agents with negotiation removed (MA-NoNeg, an ablation), and the full system
(MA). We ran four experiment rounds. Rounds 1 and 2 mainly found and fixed bugs in our own code. This
report therefore compares the **baselines, round 3 and round 4**. In the final round (round 4: 3
scenarios × 19 never-seen seeds = 57 paired instances, metrics fixed before the run, no model failures),
the agents beat the rule baseline B1 on every critical outcome. Red (critical) patients served in their
window rose by **+9.8 points**, critical incidents left unserved fell by **1.0 per run**, mean response
was **17 minutes faster**, and cardiac-arrest / stroke response was **16.8 minutes faster** (all
p < 0.001). They serve 4.6 points fewer patients in total. One diagnosed error causes this: Hospital
Coordination accepts a non-trauma hospital for yellow trauma patients. Multi-round negotiation on top of
coordination adds little (+1.2 points served, p = 0.07). The gain comes mainly from coordination: the
agents rank all open incidents together and give scarce ambulances and rescue teams to the most urgent
ones.

---

## 1. Problem and goals

During a disaster, dispatchers, hospitals and incident commanders must decide quickly with incomplete
information, and their goals conflict:

- dispatch wants patients moving now;
- hospitals want to keep beds and staff for the most critical;
- a specialty-matched hospital may be farther away than a nearby general one;
- an ambulance waiting for a trapped patient cannot serve a cardiac arrest elsewhere.

The assignment asks for a multi-agent system that coordinates such a response with at least four agents
with distinct responsibilities, structured communication, negotiation when requests cannot all be met,
synthetic but reproducible data, a visualization, and **evidence that communication, coordination and
negotiation give a measurable improvement**.

Our goal was to answer that last question honestly. We therefore compare against rule baselines and run
an **ablation**: the same agents, models, information and actions with only the negotiation steps
removed. The MA vs MA-NoNeg difference isolates what negotiation itself is worth; MA vs B1 shows what the
agents achieve against a sensible rule system.

## 2. Environment

A discrete-event simulator advances in one-minute steps. All numbers live in `configs/*.yaml`; the
reasoning behind each value is in `docs/assumptions.md`.

### 2.1 Map and travel

| Parameter | Value |
|---|---|
| Map | 30 × 30 km schematic grid, 3 × 3 congestion zones |
| Distance, speed | Manhattan distance, 60 km/h (1 km per minute) with lights and siren |
| Congestion | 1.0 normally; rush hour 1.2–1.5 (highest downtown) |
| River | at x = 22 km; one bridge at (22, 15), so the trauma center H1 is behind the bridge |
| Hospitals from downtown | H1 ≈ 16 min, H2 ≈ 10 min, H3 ≈ 5 min |

### 2.2 Units

| Parameter | Value |
|---|---|
| Ambulances | 6 (4 advanced, 2 basic life support) |
| Ambulance load | 2 load units: a red patient fills an ambulance (2), yellow 1, green ⅔ (up to three seated walking wounded) |
| Times | 10 min on scene per load, 15 min hospital handover, then the ambulance is free at the hospital |
| Rescue teams | 3; one per incident before triage, up to two after triage where two patients are trapped (one team frees one patient at a time) |
| Extrication | 10–30 min per trapped patient (fire 10–20) |

### 2.3 Hospitals and staff

| | H1 trauma center | H2 children's hospital | H3 community hospital |
|---|---|---|---|
| ER beds (occupied at start) | 12 (5) | 8 (3) | 12 (4) |
| Doctors | trauma 2, burn 1, emergency 2 | pediatric 2, emergency 1 | emergency 3, cardiology 1 |
| Nurses | 10 | 8 | 8 (6 in scenario S3) |

- **Workload.** Each doctor and nurse has capacity 1.0. A doctor needs 1.0 per red patient and 0.25 per
  yellow. A nurse needs 0.5 per red, 0.25 per yellow and ⅙ per green.
- **Intake capacity.** Effective intake is min(free beds, doctor capacity, nurse capacity), checked per
  patient. ER stay is 60 / 45 / 20 min for red / yellow / green.
- **Doctor assignment** is best fit:
  - red patients go to the listed specialty order;
  - yellow patients go to the doctor with the least spare capacity that fits, with trauma and burn
    surgeons last.
- **Regional reserve pool.** One emergency doctor and four nurses, shared by the three hospitals. They
  arrive 30 min after allocation.
- **Refusals** are allowed only before the ambulance departs. A hospital may report less intake than it
  has, to keep a reserve, but never more.

**Capability matrix** (2 = specialty match, 1 = can treat but not best, 0 = cannot take):

| Category | H1 | H2 | H3 |
|---|---|---|---|
| Adult trauma | 2 | 0 | 1 |
| Pediatric trauma | 1 | 2 | 1 |
| Adult burn | 2 | 0 | 0 |
| Pediatric burn | 2 | 1 | 0 |
| Stroke | 2 | 0 | 1 |
| Cardiac | 1 | 0 | 2 |
| Adult medical / poisoning | 2 | 0 | 2 |
| Pediatric medical / poisoning | 1 | 2 | 1 |

### 2.4 Patients and outcomes

| Rule | Value |
|---|---|
| Triage | START: red, yellow, green, black |
| Red served | reaches a specialty-matched (2) hospital within 60 min of the call |
| Yellow served | reaches a matched hospital within 240 min |
| Yellow deterioration | still on scene 90 min after the call → turns red; the red window restarts then |
| Green served | reaches any hospital that can take it (≥ 1) |
| Black | not transported, not counted |
| Unserved critical incident | an incident with a red patient not all of whose red patients were served in window |

### 2.5 Call-taker and synthetic data

- **Call-taker.** The 911 call-taker is a human role, simulated in code. It records a noisy version of
  each call:
  - the casualty count is off by up to ±30 %;
  - each victim's severity is reported one level too high or too low with probability 20 %.
- **Dispatch codes.** The protocol dispatch code (Ω, A–E) follows fixed rules, e.g. cardiac arrest → E,
  red reported or ≥ 5 casualties → D.
- **Synthetic data.** All numbers are generated in Python with fixed seeds (`src/ers/data/generate.py`).
  The free-text call notes are written once by an LLM (qwen2.5:3b) from those numbers. They are checked
  for address, count and trapped mention, and cached. The notes are for display only; agents decide from
  the structured record.

### 2.6 Scenarios

| Scenario | Major incident | Background calls | Traffic | Hospitals |
|---|---|---|---|---|
| S1 freeway pile-up | t = 5, 8 casualties (2 red, 3 yellow, 3 green), 2 trapped | 11, incl. a cardiac arrest and a stroke | rush hour | normal |
| S3 banquet food poisoning | t = 10, 20 casualties (3 red, 7 yellow, 10 green) | 12, incl. 2 chest pain | normal | H3 short of 2 nurses |
| S5 both at once | pile-up at t = 5 + poisoning at t = 12 | 10, incl. a cardiac arrest | rush hour | normal |

- **Background calls.** The mix is cardiac arrest 10 %, stroke 10 %, chest pain 20 %, fall 25 %,
  breathing 20 %, other 15 %. 10 % are children. Locations are drawn from four hotspots.
- **Timing.** Calls arrive within 120 minutes and a run lasts up to 420 simulated minutes.
- **Load levels.** S1 and S3 are tight but manageable. S5 is a deliberate overload test.
- **Calibration.** The environment was calibrated before any agent experiment: speed, rush-hour
  factor, ER stay, beds, call window, number of ambulances and poisoning size were all adjusted. The
  first baseline runs had every method near total failure (3 % of red patients served), which made the
  methods impossible to compare. The calibration log is in `docs/assumptions.md`.

## 3. The multi-agent system

### 3.1 Agents

Seven agents of five types, each an OpenAI Agents SDK `Agent` with its own prompt, tools and a Pydantic
output type (strict JSON schema):

| Agent | Real-world role | Goal (deliberately conflicting) | Tools | Model (round 4) |
|---|---|---|---|---|
| **Incident Assessment** | duty supervisor | rank all active incidents by urgency from the noisy records; pre-alert the hospital side; escalate mass-casualty incidents; **review Dispatch's unit plan** and counter when an urgent incident loses out | `incident_details` | qwen3:30b-a3b-instruct-2507 |
| **Dispatch** | dispatcher + transport officer | send the nearest suitable ambulances and rescue teams; pull an empty ambulance from a less urgent incident to an urgent one with none coming; send a second rescue team for two trapped patients; **propose a destination for every load — speed first** | `unit_eta`, `hospital_eta` | qwen3:30b-a3b-instruct-2507 |
| **Hospital Coordination** | regional hospital coordination center | **accept, reject or counter** each proposed admission — specialty and capacity first; allocate the reserve staff pool | `hospital_board`, `capability` | qwen3:30b-a3b-instruct-2507 |
| **Hospital ×3** (H1–H3) | ED charge nurses | report how many red / yellow / green patients they will still accept (keeping a reserve), request staff, divert | `my_capacity`, `my_staff` | qwen2.5:3b |
| **Resource Allocation** | incident commander | rule when the others cannot agree after 3 rounds (unit plan, hospital, staff pool) and when an incident escalates | `conflict_summary` | qwen3:30b-a3b-instruct-2507 |

Two parts are plain Python:

- **Call-taker.** Simulates the human 911 call-taker.
- **CAD + hospital status board.** Agents only propose; the CAD checks every action against hard rules
  (no double assignment, no over-capacity admission, no refusal after departure, …) and logs every
  blocked action.

### 3.2 Structured messages

Every message has the five required fields — `sender`, `recipient`, `message_type`, `incident_id`,
`proposed_action`. It also carries a message id, simulation time, structured payload, `in_reply_to`,
`thread_id`, `round` and a `reason_code`.

- **Message types:** REQUEST, PROPOSE, ACCEPT, REJECT, COUNTER, COMMIT, INFORM.
- **Reason codes** include NO_BED, NO_STAFF, CAPABILITY_REQUIRED, RESERVE_FOR_CRITICAL,
  CLOSER_ALTERNATIVE, HIGHER_PRIORITY, WINDOW_RISK and ESCALATION (`src/ers/messaging/schema.py`).
- **Logging.** Every message goes to `events.jsonl`, which the visualization replays.

### 3.3 Decision cycle and the three negotiations

![Agent workflow](assets/workflow.png)

Whenever something changes (a new call, a triage report, a unit freed, a patient ready), the full system
MA runs the cycle in `src/ers/policies/ma.py`:

1. **Assessment.** Incident Assessment ranks all active incidents, pre-alerts Hospital Coordination with
   expected red / yellow / green counts, and escalates mass-casualty incidents to the commander.
2. **Unit plan and unit negotiation (Ⓐ in the figure).** Dispatch proposes which ambulance and rescue team goes where,
   including pulls of empty ambulances and second rescue teams.
   - **Review.** If the plan leaves an incident worse off than a less urgent one, Incident Assessment
     reviews it and may counter with its own plan (HIGHER_PRIORITY).
   - **Rounds.** Dispatch accepts or counters back. After 3 rounds the commander rules on both plans.
   - **Execution.** The CAD executes the agreed plan.
3. **Hospital reports.** Each hospital agent reports its red / yellow / green intake limits. A report is
   refreshed when capacity changes materially or after 20 min.
4. **Transport negotiation.** For every ready load:
   - **Outcome-neutral loads.** These are loads whose outcome cannot depend on the hospital: green only,
     or a red patient with no specialty-matched hospital reachable in the window. Code sends them to the
     nearest hospital that can take them, without asking the agents.
   - **Proposal and answer.** For every other load, Dispatch proposes a hospital (speed first) and
     Hospital Coordination accepts, rejects or counters (specialty and capacity first).
   - **Rounds.** Up to 3 rounds, then the commander rules.
5. **Staff-pool negotiation.** Hospitals request reserve staff from Hospital Coordination. When
   requests exceed the pool, they are negotiated, and the commander rules on a dispute.

The three negotiations cover exactly the conflicts named in the assignment:

- **Units:** dispatch vs. assessment, over which incident gets scarce units.
- **Transport:** dispatch vs. hospitals, "send now" vs. "keep beds / right specialty".
- **Staff:** hospitals competing for a limited staff pool.

### 3.4 Guarding against model errors

- **Hard rules.** The CAD rejects every invalid action and logs it; only valid actions change the
  simulation.
- **Role-rule checks.** If an agent's answer breaks a rule of its own prompt — for example, a counter to
  a farther hospital of the same suitability, or a unit plan that leaves the more urgent incident
  without an ambulance — it is told which rule it broke and answers once more. The second answer is used
  either way, and both are logged. The decision stays with the agent; the check gives it one chance to
  correct itself.
- **Failure fallback.** An answer that is missing decisions is retried once; if it fails again, the
  rule decision is used for that step. The fallback rate
  is reported; it was 0 in round 4.
- **Determinism.** Temperature is 0 and every response is cached by (model, prompt, tools, input).

## 4. Methods compared

| Method | What decides | Negotiation |
|---|---|---|
| **B0** nearest | code: first come first served, nearest ambulance, nearest hospital that can take the patient | none |
| **B1** rules | code: field-triage guideline (priority by dispatch code and red count; nearest specialty-matched hospital inside the window; second rescue team for two trapped patients) | none |
| **MA-NoNeg** | the same agents, models, information and actions | Dispatch's unit plan is executed as proposed; one transport round (Hospital Coordination can only accept or reject; a rejected load goes to the nearest hospital that can take it); no commander; staff pool first come first served |
| **MA** | the full system | unit review and counters, up to 3 rounds on units and on hospitals, commander rulings, negotiated staff pool |

MA and MA-NoNeg see the same information and have the same actions; only the review, the counters and
the commander differ. This keeps the ablation fair.

## 5. Evaluation design

### 5.1 Metrics

| Metric | Definition |
|---|---|
| **Served in window** (share) | patients served by the rules of 2.4 / transportable patients |
| **Red served in window** (share) | red patients (including yellow ones that deteriorated) served in window |
| Red at triage served in window | same, with a fixed denominator: patients red at triage |
| **Critical incidents left unserved** | count per run (definition in 2.4) |
| **Mean response time** | call → first unit on scene, all calls (min) |
| **Cardiac arrest / stroke response** | the same, for time-critical background calls only (min) |
| **Specialty match** (share) | patients delivered to a capability-2 hospital |
| Ambulance utilisation, conflicts, escalations, CAD-blocked actions, rule retries, LLM calls and tokens, fallback rate | process metrics |

The primary metrics for round 4 were fixed in its config before the run:

- served in window;
- red served in window;
- cardiac arrest / stroke response.

### 5.2 Statistics

- **Pairing.** Every method runs on the same generated instance, so results are paired by
  (scenario, seed).
- **Tests.** We report the mean paired difference, a 95 % bootstrap confidence interval, and the
  Wilcoxon signed-rank p-value (`src/ers/eval/stats.py`).
- **Two comparisons:**
  - **MA − B1**: agents vs. rules;
  - **MA − MA-NoNeg**: the value of negotiation.

### 5.3 Infrastructure

- **Cluster.** Experiments ran on the Northeastern Explorer cluster: one Tesla V100 32 GB, Ollama 0.6.8
  under Apptainer, Slurm job script `hpc/run_mvp.sbatch`.
- **Parallelism.** Four experiment processes share one model server, and each takes every fourth seed.
- **Ordering.** Seeds run in order, so a job stopped by the 8-hour limit still leaves complete seeds.
- **Smoke check.** A short check run at the start of the job stops it if the agents fail.

## 6. Iteration history

We ran four rounds. After each, we read the decision logs (`events.jsonl`, `decisions.jsonl`) before
changing anything. The full evidence for every change is in `docs/experiment_log.md`.

**Round 1 (seeds 0–2)** seemed to show that negotiation helped a lot. Reading the logs showed that much
of the gap came from bugs, which hurt the single-round variant more than the full system:

- an "ACCEPT" that silently changed the hospital;
- green patients labelled "not a match" at hospitals that serve them, so walking wounded were sent to
  the distant trauma center;
- commander redirects that took ambulances away from trapped patients.

There were also many needless counter-proposals between hospitals of equal suitability, and about half
of all transport decisions went to the commander.

**Round 2 (seeds 0–4)** fixed those problems:

- ACCEPT always means the proposed hospital;
- consistent green labels;
- clearer prompts;
- only surplus ambulances can be redirected;
- role-rule checks with one retry.

The MA vs MA-NoNeg gap disappeared. The analysis showed why: negotiation then decided only *which
hospital*, and a specialty-matched hospital reachable in time existed for only a minority of red loads.
Most red patients were lost before transport, to a shortage of ambulances that hospital negotiation
cannot change. The "surplus only" redirect rule was also too strict: it never let the commander weigh a
long extrication against a cardiac arrest elsewhere.

Rounds 1 and 2 are therefore not used in the comparison below. Their full tables are kept in
`docs/results_round1.md` and `docs/results_round2.md`.

**Round 3** made two changes:

- it let the commander redirect an ambulance waiting on scene for a long extrication (next patient not
  freed within 15 min) to a more urgent incident;
- it added a role-rule check to Dispatch's first transport proposal.

Round 3 is reported in section 7.1, and the changes made for round 4 in section 7.2.

## 7. Results: baselines, round 3 and round 4

Each round is compared with its **own** baselines on its **own** instances. Round 4 changed the
environment (best-fit doctor assignment) and B1 (a second rescue team), so the two rounds are not
compared with each other directly.

### 7.1 Round 3

**Setup.**

- **Models.** qwen2.5:14b for Hospital Coordination and the commander; qwen2.5:3b for Incident
  Assessment, Dispatch and the hospitals.
- **Seeds.** Seeds 0–4 (`configs/exp_mvp_v3.yaml`), plus a check on seeds 5–9 that had never been run
  or looked at (`configs/exp_mvp_v3_new_seeds.yaml`): 30 pairs in total.

**What happened.**

- **Seeds 0–4.** MA beat MA-NoNeg significantly on seeds 0–4: served +4.2 points (p = 0.041), red
  patients +9.8 points (p = 0.006).
- **Seeds 5–9.** The gain **did not reproduce** on the unseen seeds 5–9 (served −0.5 points, red
  −3.3 points). It was at least partly specific to the seeds we had tuned on.
- **Pooled 30 pairs.** What held was a faster response to cardiac-arrest and stroke calls
  (−10.6 min, p < 0.001) and a better specialty match than B1 (+11.5 points, p < 0.001).

**Why round 3 was not enough.** Before changing anything for round 4, we split every lost red patient
of rounds 3 and its check (120 runs) by the first phase that made the window impossible
(`src/ers/eval/losses.py`). Of 1264 red patients:

| Outcome of the red patients | Share |
|---|---|
| Served | 31 % |
| Could not have been saved even with an ambulance waiting (first unit too late, or still trapped) | 45 % |
| Waited on scene for an ambulance | 19 % |
| Lost to the hospital choice | 5 % |

Even a perfect hospital choice would have lifted MA-NoNeg from 0.739 to at most 0.764 served, still
below B1 (0.772). Negotiation over hospitals, which was all that negotiation decided, had almost nothing
left to win. Three more findings:

- **Wasted ambulance time.** The 3b Dispatch sent about three in four outcome-neutral loads (green only;
  red with no matched hospital in time) to a farther hospital. That wasted 53–189 one-way ambulance
  minutes per run.
- **Concrete targets at the unit level.** Every trapped red patient who was lost had an idle rescue
  team available when the first unit arrived. 13–23 lost background red patients had an empty ambulance
  driving to a call without red patients at the time.
- **Too few pairs.** 30 pairs are too few to detect a two-point effect: the paired SD of served share is
  0.061, so about 73 pairs are needed.

### 7.2 What changed for round 4

Unless noted, every change applies to MA and MA-NoNeg alike, so the ablation stays fair.

| Change | Why |
|---|---|
| **Negotiation extended to units.** Dispatch may pull an empty ambulance to a *starving* incident (urgent, a critical patient could leave now or soon, no ambulance there or coming) from a less urgent one, and send a second rescue team where two patients are trapped. In MA, Incident Assessment reviews the plan and may counter, up to 3 rounds, then the commander rules | 64 % of red losses happened before or while waiting for an ambulance, so unit allocation is where negotiation can matter |
| **Outcome-neutral loads to the nearest hospital, in code** | the hospital cannot change their outcome; the nearest one frees the ambulance soonest |
| **Stronger free model** for the four deciding roles: qwen3:30b-a3b-instruct-2507 (30B mixture of experts, about 3B active per token; its chat template works on the cluster's Ollama 0.6.8). Hospitals stay on qwen2.5:3b | the 3b Dispatch misread option lists ("the nearest hospital (H1)" when H3 was listed first) |
| **Best-fit doctor assignment** (environment, all methods) | yellow patients on both trauma surgeons left a trauma center unable to take a red trauma patient although emergency doctors were free |
| **B1 also sends a second rescue team** | keeps the rule baseline as strong as the agents' options |
| Hospital reports keep their chosen reserve; new metrics (red at triage, specialty match for red + yellow, loss breakdown) | correctness and analysis |
| **24 never-seen seeds (10–33)**; metrics and comparisons fixed in the config before the run; all seeds complete when the job ends are analysed | more power, no tuning on test seeds |

**Run.** Explorer job 11611317, 8 hours on one V100.

- **Seeds.** 19 seeds were complete when the job ended, giving 57 pairs. Seeds 27, 30, 32 and 33 were
  incomplete and left out, as fixed beforehand.
- **Model use.** 116 model calls per MA run and 102 per MA-NoNeg run, with 0 failures and 0 rule
  fallbacks.

### 7.3 Baselines, round 3 and round 4 together

![MA − B1 in round 3 and round 4](assets/round_comparison.png)

**Means per method**

| Metric | R3 B0 | R3 B1 | R3 MA-NoNeg | R3 MA | R4 B0 | R4 B1 | R4 MA-NoNeg | R4 MA |
|---|---|---|---|---|---|---|---|---|
| All patients served in window | 0.615 | 0.784 | 0.749 | 0.767 | 0.651 | 0.775 | 0.717 | 0.728 |
| Red patients served in window | 0.317 | 0.424 | 0.366 | 0.399 | 0.330 | 0.465 | 0.547 | **0.563** |
| Critical incidents left unserved (per run) | 5.17 | 4.67 | 4.73 | 4.43 | 5.14 | 4.63 | 3.56 | **3.60** |
| Mean response, all calls (min) | 87.3 | 87.5 | 83.6 | 83.1 | 71.8 | 83.0 | 64.7 | **65.9** |
| Cardiac arrest / stroke response (min) | 96.3 | 53.8 | 53.6 | 43.0 | 83.0 | 48.3 | 30.0 | **31.5** |
| Sent to a specialty-matched hospital | 0.679 | 0.810 | 0.903 | 0.925 | 0.669 | 0.826 | 0.721 | 0.725 |

Round 3: 30 pairs (seeds 0–9). Round 4: 57 pairs.

**MA − B1 (agents vs. rules)** — mean paired difference [95 % CI], Wilcoxon p; ✓ = p < 0.05

| Metric | Round 3 | Round 4 |
|---|---|---|
| All patients served in window | −0.017 [−0.038, +0.005], p = 0.17 | −0.046 [−0.069, −0.023], p < 0.001 ✓ |
| Red patients served in window | −0.025 [−0.079, +0.030], p = 0.40 | **+0.098 [+0.057, +0.141], p < 0.001 ✓** |
| Critical incidents left unserved | −0.23 [−0.90, +0.40], p = 0.66 | **−1.03 [−1.42, −0.67], p < 0.001 ✓** |
| Mean response, all calls (min) | −4.4 [−13.8, +4.7], p = 0.93 | **−17.0 [−22.5, −12.0], p < 0.001 ✓** |
| Cardiac arrest / stroke response (min) | −10.8 [−26.6, +2.6], p = 0.48 | **−16.8 [−25.0, −9.5], p < 0.001 ✓** |
| Sent to a specialty-matched hospital | **+0.115 [+0.081, +0.151], p < 0.001 ✓** | −0.101 [−0.124, −0.077], p < 0.001 ✓ |

**MA − MA-NoNeg (the value of negotiation)**

| Metric | Round 3 | Round 4 |
|---|---|---|
| All patients served in window | +0.019 [−0.002, +0.040], p = 0.15 | +0.012 [−0.001, +0.025], p = 0.071 |
| Red patients served in window | +0.033 [−0.017, +0.079], p = 0.20 | +0.016 [−0.009, +0.041], p = 0.25 |
| Critical incidents left unserved | −0.30 [−0.70, +0.13], p = 0.20 | +0.04 [−0.23, +0.30], p = 0.70 |
| Mean response, all calls (min) | −0.6 [−4.0, +3.3], p = 0.49 | +1.2 [−0.9, +3.3], p = 0.089 |
| Cardiac arrest / stroke response (min) | **−10.6 [−16.4, −5.3], p < 0.001 ✓** | +1.5 [−0.9, +4.6], p = 0.40 |
| Sent to a specialty-matched hospital | +0.022 [−0.008, +0.051], p = 0.14 | +0.004 [−0.006, +0.015], p = 0.45 |

### 7.4 Round 4 by scenario

| Served in window | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pile-up | 0.501 | **0.770** | 0.645 | 0.645 |
| S3 banquet food poisoning | 0.870 | **0.942** | 0.911 | 0.938 |
| S5 both at once | 0.582 | **0.612** | 0.594 | 0.602 |

| Red patients served in window | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pile-up | 0.247 | 0.419 | 0.570 | **0.576** |
| S3 banquet food poisoning | 0.618 | 0.789 | 0.788 | **0.842** |
| S5 both at once | 0.125 | 0.187 | **0.283** | 0.270 |

| Mean response, all calls (min) | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pile-up | **30.1** | 38.0 | 32.1 | 31.8 |
| S3 banquet food poisoning | 57.5 | 59.4 | **54.2** | 56.5 |
| S5 both at once | 127.7 | 151.5 | **107.9** | 109.5 |

MA − MA-NoNeg is significant only in S3, where served rose +0.026 (p = 0.008) and red +0.054
(p = 0.035). In S5, the red-at-triage share fell −0.050 (p = 0.038).

### 7.5 Where the red patients were lost (round 4)

Red patients by the first phase that made their window impossible, summed over all 57 instances:

| Method | Served | Lost before free* | Waited for ambulance | Non-matched hospital | Farther matched hospital | Total |
|---|---|---|---|---|---|---|
| B0 | 139 | 306 | 34 | 44 | 6 | 529 |
| B1 | 225 | 276 | 96 | 22 | 2 | 621 |
| MA-NoNeg | 279 | 185 | 112 | 27 | 7 | 610 |
| MA | 279 | 173 | 104 | 31 | 8 | 595 |

\* The window was gone before the patient could leave the scene: the first unit arrived too late, or
the patient was still trapped. Totals differ because yellow patients turn red when they wait too long.

- **Background calls.** Most of the gain over B1 is in background calls. Red patients from background
  calls served: MA 131, MA-NoNeg 129, B1 78. Lost before an ambulance could help: MA 48, B1 110.
- **Trapped patients.** The second rescue team helps every method. Trapped red patients served:
  B1 28, MA-NoNeg 27, MA 23 of 76; in round 3 it was 6 of 40 for every method.

## 8. Discussion

### 8.1 What the agents achieve

In round 4 the agents serve the critical patients clearly better than a guideline rule system:

- more red patients reach a matched hospital in time;
- one fewer critical incident is left unserved per run;
- ambulances arrive about 17 minutes sooner, including at cardiac arrests and strokes.

The mechanism is coordination. Incident Assessment ranks all open calls together instead of first come
first served, and Dispatch gives scarce ambulances and rescue teams to the most urgent ones, including
pulling an empty ambulance away from a less urgent call. In round 3, with a 3b model in these two roles,
the agents were only level with B1 on outcomes. The stronger free model plus the extended action space
turned that into a significant gain.

### 8.2 Why the agents serve fewer patients in total

The 4.6-point deficit has one diagnosed cause.

- **The designed conflict.** With the stronger model, Dispatch follows its speed-first role and
  proposes the nearby community hospital H3 for yellow trauma patients. That is exactly the conflict
  the design wants.
- **The error.** Hospital Coordination should then counter with the trauma center H1, which had room.
  It accepted instead; its rationale called H3 a match.
- **Scale.** Yellow-led loads went to a non-matched hospital while a matched one had reported room:
  MA S1 47 of 108, S5 39 of 73 (MA-NoNeg similar). Patients lost to the hospital choice: MA 176,
  MA-NoNeg 178, B1 26 (of 1691 per method).
- **Why the safeguard missed it.** The role-rule check catches a wrong counter or reject but **not a
  wrong accept**, so its retry never fired.
- **Why earlier rounds hid it.** In rounds 1–3 the weaker Dispatch usually proposed H1 itself.

Had every hospital choice been right, the agents would serve about **0.84** of patients (MA 0.836,
MA-NoNeg 0.824), against **0.780** for B1. The same error explains why specialty match fell from
+11.5 points over B1 in round 3 to −10.1 in round 4. We did not change the code after seeing the
results, so the reported numbers remain those of the pre-registered setup.

### 8.3 Does negotiation help?

**Little, in these scenarios.** MA − MA-NoNeg is small and not significant on any primary metric in
round 4 (served +1.2 points, p = 0.07).

- **Unit negotiation had little to correct.** It fired 2.6 times per MA run. Incident Assessment
  countered in 134 of 146 negotiations and Dispatch accepted every counter. But in both variants
  Dispatch already pulls ambulances and sends second teams on its own (redirects per run: MA 1.7,
  MA-NoNeg 1.5).
- **Transport negotiation rarely changed the outcome.** It changed Dispatch's first proposal in only
  4.5 % of MA transport decisions.
- **The round-3 advantage is gone.** MA's faster cardiac-arrest response over MA-NoNeg in round 3
  disappeared because both variants are now fast.

**Our conclusion:**

- **Communication and coordination help, significantly.** The value comes from sharing the incident
  ranking and allocating units across incidents together.
- **Extra rounds add little.** Multi-round negotiation on top of good single-round coordination adds
  little when the single-round answers are already checked against role rules.

### 8.4 Limitations

- **Synthetic world.** A schematic map, three scenarios and one model family. The numbers are
  calibrated to be plausible, not taken from a real system.
- **One sample per instance.** Temperature 0 gives one sample per instance, so the variance from
  sampling the LLM is not measured.
- **Incomplete seeds.** Four of the 24 pre-registered seeds were incomplete when the 8-hour job ended
  and are left out, as fixed beforehand.
- **Rounds not directly comparable.** Round 3 and round 4 differ in environment, baseline and models.
  Each is compared only with its own baselines.
- **Simplifications:**
  - the remaining extrication time the commander sees is the simulator's true value;
  - decisions take zero simulated time;
  - there is no mutual aid from outside the region.
- **Known error.** The Hospital Coordination accept error is identified but not fixed in the reported
  run.

### 8.5 Next steps

1. Extend the Hospital Coordination role-rule check to accepts (accepting a non-matched hospital while a
   matched one in the window has room), then rerun on new seeds.
2. Add a single-agent variant with the same tools, to measure the value of the division of roles.
3. Add mutual aid, road closures and hospital failures; run more scenarios and more seeds.

## 9. Visualization

`app/streamlit_app.py` (Streamlit + Plotly) replays any run minute by minute from its logs. It needs no
model calls, so it works on a laptop.

**Sidebar controls:**

- experiment (Round 4, Round 3, Round 3 check on new seeds);
- scenario, seed and method;
- a Play button with playback speed, and a time slider.

**Tabs:**

| Tab | Shows |
|---|---|
| Map & resources | incident map (severity, assigned units, routes, hospitals); ER beds, doctors, nurses and load per hospital; unit status; the 911 call log with the LLM-written call notes |
| Agent activity | each agent's status, sent / received / pending messages, latest proposal, the full message stream (sender, recipient, type, incident, proposed action, reason, round) |
| Allocation & negotiation | every negotiation thread with its rounds and outcome; accept / reject / counter counts; escalations to the commander; transport decisions vs. the rule and nearest-hospital references |
| Performance | curves over time (patients at hospital, served in window, incidents waiting for a first unit, mean response, escalations, CAD-blocked actions) and the run's final metrics |
| Method comparison | all four methods side by side on the same scenario and seed |
| Baseline vs rounds 3 & 4 | means of B0 / B1 / MA-NoNeg / MA per round with 95 % CIs, MA − B1 paired differences (filled = p < 0.05), and the numbers as a table |

## 10. Reproducibility

```bash
uv sync && export PYTHONPATH=src
uv run --no-sync pytest                                                         # 49 tests
uv run --no-sync python -m ers.data.generate --all --seeds 10-33                 # scenario data (fixed seeds)
uv run --no-sync python -m ers.eval.run_experiments --config configs/exp_baselines.yaml   # B0, B1 (seconds)
uv run --no-sync python -m ers.eval.run_experiments --config configs/exp_smoke.yaml       # full pipeline, mock model
# round 4 from the LLM cache, no GPU, about a minute:
ERS_MODEL_STRONG=ers-qwen3-30b-a3b-instruct-2507-q4_k_m ERS_MODEL_FAST=ers-qwen2.5-3b \
  uv run --no-sync python -m ers.eval.run_experiments --config configs/exp_round4_replay.yaml
uv run --no-sync python -m ers.eval.report runs/round4 --out runs/round4_results.md      # tables + paired statistics
uv run --no-sync python -m ers.eval.losses runs/round4 --out runs/round4_losses.md       # loss breakdown
uv run --no-sync streamlit run app/streamlit_app.py                              # visualization
```

- **Exact replay.** Every LLM response is cached in `data/cache/llm/`, keyed by model, prompt, tools
  and input. With `cache_mode: replay` an experiment runs with no model calls. The cache (about
  123 MB) is not in the repository because of its size; it is available on request.
  - We replayed all 228 round-4 runs after the final code cleanup. They are identical to the cluster
    run on every metric.
  - Round 3 was produced with the code at commit `9cabc11`. Check it out to replay round 3 from its
    cache.
- **Run records.** Each run writes `runs/<experiment>/<run>/`:
  - `events.jsonl`: every event and message;
  - `snapshots.jsonl`: state per minute;
  - `decisions.jsonl`: every transport decision vs. the references;
  - `metrics.json`;
  - `manifest.json`: models, prompt versions, config hash.
- **Cluster.** To rerun on the cluster: `sbatch hpc/run_mvp.sbatch configs/exp_round4.yaml` (setup in
  `hpc/README.md`).
- **Backend switch.** Switching to OpenAI models only needs `backend: openai` in `configs/models.yaml`
  and `OPENAI_API_KEY`; the agent code is unchanged.

## Appendix A. Assignment requirements

| Requirement | Where |
|---|---|
| OpenAI Agents SDK for Python | `src/ers/agents/runtime.py`; every agent is an SDK `Agent` with tools and a Pydantic output type |
| ≥ 4 agents with distinct responsibilities, goals, tools and decision rules | Section 3.1; prompts in `src/ers/agents/prompts/` |
| Incident Assessment: evaluate incidents, estimate urgency, communicate priorities | ranks all active incidents, pre-alerts, escalates, reviews unit plans |
| Dispatch: coordinate ambulances and rescue teams across competing incidents | unit plans with pulls and second teams; transport proposals |
| Hospital Coordination: track ER capacity, staff and capability; accept / reject admissions; negotiate sharing | admission decisions; reserve staff pool |
| Resource Allocation: resolve conflicting demands | commander rulings on units, hospitals, staff pool and escalations |
| Structured messages (sender, recipient, message type, incident ID, proposed action) | Section 3.2, `src/ers/messaging/schema.py` |
| Negotiate alternatives when requests cannot all be met | three negotiations (units, transport, staff pool), up to 3 rounds, then the commander (Section 3.3) |
| Environment with incidents, hospitals, ambulances, medical staff, rescue teams | Section 2 |
| Synthetic data with documented assumptions, reproducible | fixed seeds, LLM-written call notes cached, `docs/assumptions.md`, LLM cache replay (Sections 2.5, 10) |
| Show measurable improvement from communication, coordination and negotiation | paired comparison against B0, B1 and the MA-NoNeg ablation (Sections 4–8) |
| Visualization: incident map, resource dashboard, agent activity, allocation and negotiation history, performance | Section 9 |

## Appendix B. Repository map

```
configs/            assumptions, hospitals, resources, models, scenarios/, experiment configs
src/ers/env/        entities, travel time, START triage, staff & capacity, outcomes, CAD, simulator
src/ers/data/       scenario generator (fixed seeds), LLM-written call-taker notes, validation
src/ers/messaging/  structured message schema and bus
src/ers/agents/     prompts, SDK runtime (retries, role-rule checks), backends, cache, tools, output schemas
src/ers/policies/   B0 nearest, B1 rules, MA (full / no negotiation)
src/ers/eval/       metrics, experiment runner, paired statistics, report, loss breakdown
app/                Streamlit + Plotly visualization
hpc/                Explorer cluster scripts (setup, model download, Slurm job)
docs/               assumptions, experiment log, results per round, workflow figure, this report
tests/              environment, data and agent pipeline tests
```

Detailed results: `docs/results_round4.md` (round 4, with baselines and round 3 side by side),
`docs/results.md` and `docs/results_new_seeds.md` (round 3). The full iteration history is in
`docs/experiment_log.md`.
