# Experiment log

What each experiment run showed, what we found in the logs, and what we changed. Every number below
comes from the run's own files (`summary.csv`, `events.jsonl`, `decisions.jsonl`, `snapshots.jsonl`);
full tables: round 1 in [`results_round1.md`](results_round1.md), round 2 in
[`results_round2.md`](results_round2.md), round 3 in [`results.md`](results.md) and
[`results_new_seeds.md`](results_new_seeds.md), round 4 (final) in [`results_round4.md`](results_round4.md).
Rounds 1 and 2 mainly found and fixed problems in our code; rounds 3 and 4 are the ones to compare with the
baselines.

Setup common to all rounds: 3 scenarios (S1 freeway pile-up, S3 banquet food poisoning, S5 both
at once), 4 methods (B0, B1, MA-NoNeg, MA) on the same generated instances, 6 ambulances, 3 rescue
teams, 3 hospitals. Models in rounds 1–3: qwen2.5:14b for Hospital Coordination and the commander,
qwen2.5:3b for the other agents (round 4: see below), served by Ollama 0.6.8 on one Tesla V100 32 GB
(Northeastern Explorer cluster), temperature 0, every response cached.

## Round 1 (`configs/exp_mvp.yaml`, seeds 0–2)

### Results

Share of patients served in their window (mean of 3 seeds):

| Scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pile-up | 0.456 | 0.737 | 0.456 | **0.737** |
| S3 banquet food poisoning | 0.823 | **0.875** | 0.833 | 0.802 |
| S5 both at once | 0.491 | **0.605** | 0.588 | 0.579 |

MA − MA-NoNeg over the 9 (scenario, seed) pairs, 95 % bootstrap CI, Wilcoxon p:

| Metric | Difference | 95 % CI | p |
|---|---|---|---|
| Capability match (share sent to a specialty-matched hospital) | **+0.180** | [+0.061, +0.299] | 0.035 |
| Served in window | +0.080 | [−0.020, +0.189] | 0.31 |
| Red patients in window | 0.000 | [−0.105, +0.106] | 0.95 |

By scenario, negotiation helped clearly in S1 (served 0.737 vs 0.456 on all three seeds) and not in
S3 (0.802 vs 0.833) or S5 (0.579 vs 0.588). MA matched the rule reference B1 on S1 but stayed below
it on S3. The agents made 206 model calls per MA run; only 0.1 % ended in a rule fallback, so the
results are the agents' own decisions.

### Diagnosis

We went through the logs of the runs where MA did worse than MA-NoNeg.

1. **ACCEPT used to change the hospital.** Hospital Coordination sometimes answered ACCEPT but
   named another hospital, and the code used that hospital. Example (S3 seed 1, minute 11): Dispatch
   proposed H3 (13 min, specialty match) for a yellow food-poisoning patient; the answer was "ACCEPT
   H1" (28 min, also a match). The load went to the farther hospital without any negotiation.
2. **Green loads were labelled "not a match" at hospitals that serve them.** A green patient counts
   as served at any hospital that can treat them, but the option labels used the full specialty
   matrix, so Hospital Coordination moved walking-wounded to the distant trauma center H1. In S3,
   B1 sent 54 of 72 trips to the nearby H3 (mean trip 11.0 min); MA-NoNeg 36 (14.2 min); MA 35
   (14.7 min). Longer trips mean ambulances return later and the next callers wait longer.
3. **Many needless counter-proposals.** In S5, Hospital Coordination countered 165 times and
   accepted 32 times; the most common reason was LOAD_BALANCE, i.e. moving a load to another
   hospital of the same suitability. Some counters even named the proposed hospital. 97 of 209 MA
   transport decisions (46 %) reached the 3-round limit and went to the commander.
4. **Commander transport rulings were often not the best option.** 31 of the 97 rulings did not pick
   the nearest hospital among those with the best suitability, e.g. a non-matched hospital 24 min
   away over a matched one 13 min away.
5. **Redirects took ambulances away from trapped patients.** An ambulance waiting on scene for
   extrication counted as "free" for the commander's redirect. Trapped patients are usually the most
   injured, so when they were freed no ambulance was left. In S1 every redirect moved an ambulance
   away from the pile-up; red patients leaving the pile-up within 60 minutes: MA 1.0 per run,
   B1 and MA-NoNeg 2.0. A test written for the fix also showed that with two empty ambulances and
   one trip needed, both were counted as surplus.
6. **Net effect on red patients.** Time from the first unit on scene to a red patient's departure:
   S3 MA 20 min vs 11 min (B1 and MA-NoNeg); S5 MA 82 min vs 44 min (B1) and 61 min (MA-NoNeg).

Checked and not a problem: hospital agents reported their real capacity (no hidden beds); sending
two ambulances to a one-patient call was as rare in MA (7) as in MA-NoNeg (8); all methods sent the
same number of ambulances to the major incidents in the first 30 minutes.

Items 1, 2 and 5 were bugs in our code (an unchecked model output, a label inconsistent with the
outcome model, an over-broad "free unit" rule). Items 3 and 4 were prompt rules that a small model
could read two ways ("the best option" when two options are equally good).

## Changes for round 2

Applied to MA and MA-NoNeg alike, so the ablation stays fair.

| Change | Where |
|---|---|
| ACCEPT always means the proposed hospital. Naming another one is treated as a counter-proposal in MA (Dispatch must agree) and as accepting the proposal in MA-NoNeg; a counter naming the proposed hospital is an accept | `policies/ma.py` `_admission_round` |
| Green-only loads: every hospital that can treat them is labelled `match` | `policies/ma.py` `_options` |
| Hospital options are listed nearest first | `policies/ma.py` `_options` |
| Hospital Coordination prompt v3: accept unless an option with room is strictly better; another hospital of the same suitability is not a reason to counter | `agents/prompts/hospital_coordination.md` |
| Dispatch prompt v3: speed first, propose the first (nearest) option that can take the load; the red-patient exception is unchanged. Dispatch keeps its speed-first role on purpose: the conflict with Hospital Coordination's specialty-first role is what negotiation resolves | `agents/prompts/dispatch_transport.md` |
| Commander prompt v4: best suitability, then shortest ETA; only surplus ambulances can be redirected | `agents/prompts/resource_allocation.md` |
| Only surplus ambulances can be redirected: an incident keeps as many empty ambulances as it still needs trips (the closest ones) | `policies/ma.py` `_waiting_units`, test `test_only_surplus_ambulances_can_be_redirected` |
| Role-rule checks: when Hospital Coordination, Dispatch (replies to counters) or the commander (transport rulings) break a rule of their own prompt, they are told which rule and answer once more; the second answer is used either way and each case is logged | `agents/runtime.py` (`soft`), `policies/ma.py` |
| 5 seeds instead of 3 | `configs/exp_mvp_v2.yaml` |

Check before the cluster run (laptop, qwen2.5:3b for every agent, S3 seed 1, MA only, not a
reported result): the pipeline ran without errors; 2 of 24 transport decisions went to the commander
(round 1: about half); mean negotiation rounds 1.36 (round 1: 2.14). The role-rule check fired 11
times and the 3b model repeated the same answer every time, so whether the retry helps the 14b
agents is measured in round 2.

## Round 2 (`configs/exp_mvp_v2.yaml`, seeds 0–4)

Cluster job 11435525, 60 runs, about 2 hours of model time on one V100 (some answers were reused from
the cache of an earlier, cancelled attempt). Full tables in [`results_round2.md`](results_round2.md).

### Results

Share of patients served in their window (mean of 5 seeds):

| Scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pile-up | 0.463 | **0.768** | 0.758 | 0.726 |
| S3 banquet food poisoning | 0.838 | **0.906** | 0.881 | 0.888 |
| S5 both at once | 0.505 | **0.621** | 0.589 | 0.579 |

MA − MA-NoNeg over the 15 (scenario, seed) pairs, 95 % bootstrap CI, Wilcoxon p:

| Metric | Difference | 95 % CI | p |
|---|---|---|---|
| Served in window | −0.012 | [−0.039, +0.016] | 0.51 |
| Red patients in window | −0.029 | [−0.110, +0.051] | 0.31 |
| Capability match | −0.020 | [−0.039, −0.001] | 0.11 |
| Cardiac arrest / stroke response time (min) | **−5.1** | [−10.9, −0.2] | 0.059 |

The agents (MA and MA-NoNeg alike) against the rule reference B1:

| Metric | MA-NoNeg − B1 | MA − B1 |
|---|---|---|
| Capability match | **+0.113** [+0.059, +0.170], p = 0.005 | **+0.093** [+0.044, +0.145], p = 0.005 |
| Served in window | −0.022 [−0.041, −0.004] | −0.034 [−0.063, −0.008] |
| Red patients in window | −0.056 [−0.087, −0.027] | −0.085 [−0.161, −0.008] |
| S5 mean response time (min) | **−63.5** [−92.2, −34.7] | **−64.4** [−91.0, −30.3] |
| S5 unserved critical incidents | **−2.0** [−3.2, −0.8] | **−2.0** [−3.2, −0.8] |

Model behaviour: 170 calls per MA run, fallback rate 0.6 %. Mean negotiation rounds 1.12 (round 1:
2.14); 4.3 escalations to the commander per run (round 1: 15.0); no redirects (round 1: 0.9 per run). The role-rule
check fired 254 times for Hospital Coordination and 84 times for Dispatch in MA; the second answer
corrected about 75 % of them.

### What the round-2 results say

1. **The fixes helped MA-NoNeg, not MA.** On the same seeds 0–2 (B0 and B1 give identical numbers in
   both rounds, so the instances are the same), served in window went from 0.626 to 0.721 for
   MA-NoNeg (S1 0.456 → 0.719) but from 0.706 to 0.699 for MA (S1 0.737 → 0.684, red patients in
   window 0.310 → 0.185). The round-1 gap between MA and MA-NoNeg came mostly from those bugs, which
   hurt the single-round decision more than the three-round one, not from negotiation itself. Why MA
   lost red patients in S1 is item 7.
2. **Negotiation no longer changes the outcome.** MA and MA-NoNeg are within noise on every outcome
   metric except time-critical response (MA 5 min faster, p = 0.059). That difference is in the time
   to reach cardiac arrest and stroke calls, which negotiation does not decide directly; we have not
   traced its cause and treat it as indicative only.
3. **Why there is little left for negotiation to win.** Negotiation in this design only chooses the
   hospital for each load. For red patients we checked, at the moment of each decision, whether any
   hospital was both specialty-matched and reachable inside the patient's window. That was true for
   only 10 of 34 red loads in S1, 28 of 46 in S3 and 10 of 89 in S5 (MA runs; MA-NoNeg similar). When
   such a hospital existed, MA chose it in 45 of 48 cases and MA-NoNeg in 46 of 46. The remaining red
   patients are lost before transport: in S5 a red patient waits on average 62 min for the first
   unit and 83 min more until an ambulance leaves the scene (B1: 96 and 51). That is a shortage of
   ambulances, which hospital negotiation cannot change.
4. **A single round is already good.** With the role-rule checks, Hospital Coordination's
   accept/reject is mostly right, and MA-NoNeg's rule for a rejected load (nearest hospital that can
   take it) is itself sensible. MA changed Dispatch's proposal in 30 % of decisions (MA-NoNeg 17 %),
   mostly between hospitals with the same outcome. Two S1 counters moved a red load from the matched
   H3 to a later, non-matched hospital because H3 reported no red bed left; that is a capacity
   decision, not a negotiation error.
5. **The commander now has little to do.** Only surplus ambulances can be redirected, and in these
   scenarios there were never any, so redirects stayed at 0. The resource-level negotiation is never
   exercised.
6. **What the agents gain over the rules.** Both agent methods send more patients to a
   specialty-matched hospital (+0.09 to +0.11 vs B1) and, when two major incidents happen at once
   (S5), reach calls about an hour faster on average and leave two fewer critical incidents
   unserved, because Incident Assessment ranks all open calls together instead of first come first
   served. They lose to B1 on red patients in window because they more often choose a matched
   hospital that is farther away.

7. **MA got worse in S1 because the redirect fix removed a useful decision.** In round 1 the
   commander redirected an ambulance at minute 28–29 from the pile-up to a cardiac-arrest call in
   seed 0 (once) and seed 1 (twice); seed 2 had no redirect. Per red patient on seeds 0–2, MA served
   7 in round 1 and 4 in round 2. The losses are exactly those cardiac-arrest calls: they left the
   scene at minutes 51, 47 and 44 in round 1 and at 94, 93 and 108 in round 2 (MA-NoNeg in round 2:
   the same late times). The seed without a redirect improved (0.684 → 0.789). The ambulances that
   were redirected were waiting for trapped trauma patients who could not be served in window
   anyway: no trauma center was reachable in time, so they count as late or not matched in both
   rounds. Our round-1 diagnosis (item 5) judged the redirects by how fast red patients left the
   pile-up, not by whether anyone was served; by outcome the redirects helped. The "surplus only"
   rule is too strict: it never lets the commander weigh a long extrication against a cardiac
   arrest elsewhere, which is the trade-off a real commander makes.
8. **Model quality limits the designed conflict.** Dispatch (qwen2.5:3b) proposed the hospital its
   own rule asks for (nearest option that can take the load; for red patients the nearest
   in-window specialty match) in only 40 % of 359 MA decisions (MA-NoNeg 38 %). In 74 of the
   deviations it already proposed a farther, better-matched hospital, i.e. it did Hospital
   Coordination's job, and in 27 it proposed a hospital that could not take the load. Its first
   proposal is not covered by the role-rule check. The speed-versus-specialty conflict that
   negotiation is meant to resolve therefore often never arises. Hospital Coordination and the
   commander (qwen2.5:14b) do better: 75 % of their rule violations were corrected on the retry and
   when a matched in-window hospital existed it was chosen in 45 of 48 red loads.

Conclusion for the report: communication and coordination between the agents give measurable gains
over the rule baselines on specialty match and on response times under overload. The extra value of
multi-round negotiation is not significant in these scenarios, and the analysis above shows why:
the decision it controls (which hospital) has little room for improvement once single-round answers
are checked against the role rules.

## Changes for round 3

Applied to MA and MA-NoNeg alike where both have the step (redirects exist only in MA).

| Change | Where |
|---|---|
| An ambulance waiting on scene while every patient left there is still trapped may be redirected again. The commander sees how many are trapped (and how many red) and when the rescue team will free the next one, and redirects only to a more urgent incident and only if the next patient is not freed within 15 minutes; checked by a role-rule check. Surplus ambulances stay redirectable as before | `policies/ma.py` `_waiting_units`, `_retask`; prompt `resource_allocation.md` v5; test `test_which_ambulances_can_be_redirected` |
| Dispatch's first transport proposal gets a role-rule check: the nearest option that can take the load, or for red patients the nearest in-window specialty match | `policies/ma.py` `_transport` |
| Same scenarios, seeds and methods as round 2 | `configs/exp_mvp_v3.yaml` |

## Round 3 (`configs/exp_mvp_v3.yaml`, seeds 0–4)

Cluster job 11446214, 60 runs, about 1.5 hours of model time on one V100. Full tables in [`results.md`](results.md).

### Results

Share of patients served in their window (mean of 5 seeds):

| Scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pile-up | 0.463 | 0.768 | 0.726 | **0.821** |
| S3 banquet food poisoning | 0.838 | **0.906** | 0.875 | 0.881 |
| S5 both at once | 0.505 | **0.621** | 0.584 | 0.611 |

MA − MA-NoNeg over the 15 (scenario, seed) pairs, 95 % bootstrap CI, Wilcoxon p:

| Metric | Difference | 95 % CI | p |
|---|---|---|---|
| Served in window | **+0.042** | [+0.007, +0.075] | 0.041 |
| Red patients in window | **+0.098** | [+0.044, +0.149] | 0.006 |
| Capability match | **+0.052** | [+0.020, +0.086] | 0.012 |
| Cardiac arrest / stroke response time (min) | −7.9 | [−15.7, +0.1] | 0.074 |
| Unserved critical incidents | −0.6 | [−1.1, 0.0] | 0.081 |
| Mean response time, all calls (min) | +3.4 | [−1.1, +8.6] | 0.39 |

MA against the rule reference B1: capability match +0.127 [+0.074, +0.182] (p = 0.003); served in
window +0.006 [−0.023, +0.034] and red patients in window +0.024 [−0.044, +0.089], i.e. now level
with B1 instead of below it.

The same three rounds on seeds 0–2 (the only seeds round 1 had):

| | Round 1 | Round 2 | Round 3 |
|---|---|---|---|
| MA-NoNeg served in window | 0.626 | 0.721 | 0.712 |
| MA served in window | 0.706 | 0.699 | 0.740 |
| MA-NoNeg red in window | 0.297 | 0.322 | 0.327 |
| MA red in window | 0.297 | 0.271 | 0.389 |

### What the round-3 results say

1. **Negotiation and arbitration now give a significant gain.** MA serves more patients and more red
   patients in their window than the same agents without negotiation, and sends more patients to a
   specialty-matched hospital. MA-NoNeg is unchanged from round 2 (red patients served in window,
   summed over all runs: 46 in round 2, 45 in round 3), so the gain is in MA.
2. **Where the gain comes from.** Red patients served in window, summed over 5 seeds, MA vs
   MA-NoNeg: S1 18 vs 12, S3 26 vs 21, S5 17 vs 12. The commander redirected 4 ambulances in S1 and 5
   in S5 (none in S3), always an empty ambulance at the freeway pile-up sent to a more urgent call; 7 of
   the 9 red patients at the calls it sent them to were served in window. The trapped patients did not
   lose out: red patients served at the major incidents were 1 vs 1 (S1) and 8 vs 7 (S5). The rest of
   the gain (S3, and part of S1 and S5) comes from calls without a redirect, through the transport
   negotiation and the different order in which units became free; we cannot separate those two.
3. **The cost.** Mean response time over all calls is 3.4 min longer in MA (not significant; S5
   +9.9 min): when an ambulance leaves a scene with trapped patients, another one has to come back
   later. Time-critical calls (cardiac arrest, stroke) are reached about 8 min sooner.
4. **The Dispatch role-rule check did little.** Dispatch (qwen2.5:3b) broke its proposal rule 316
   times in MA and 227 in MA-NoNeg; the retry fixed 26 % and 1 %. The 3b model mostly repeats its
   answer, so the speed-versus-specialty conflict is still weaker than designed (round-2 item 8).
5. **Caveat: the same seeds were used to find and fix problems.** All three rounds ran on seeds 0–4,
   and rounds 2 and 3 were changed after looking at those runs. The round-3 gain should be confirmed
   on seeds that were never looked at before it is reported as a general result.

## Check on unseen seeds (`configs/exp_mvp_v3_new_seeds.yaml`, seeds 5–9)

Same code, prompts and models as round 3, on seeds that were never run or looked at while the
system was being changed. Cluster job 11449188. Full tables in
[`results_new_seeds.md`](results_new_seeds.md).

| MA − MA-NoNeg | Round 3 (seeds 0–4) | New seeds (5–9) | Pooled (30 pairs) |
|---|---|---|---|
| Served in window | +0.042 [+0.007, +0.075], p = 0.041 | −0.005 [−0.025, +0.014], p = 0.58 | +0.019 [−0.002, +0.040], p = 0.15 |
| Red patients in window | +0.098 [+0.044, +0.149], p = 0.006 | −0.033 [−0.099, +0.035], p = 0.35 | +0.033 [−0.017, +0.079], p = 0.20 |
| Capability match | +0.052 [+0.020, +0.086], p = 0.012 | −0.008 [−0.052, +0.034], p = 0.83 | +0.022 [−0.008, +0.051], p = 0.14 |
| Cardiac arrest / stroke response (min) | −7.9 [−15.7, +0.1], p = 0.074 | **−13.5 [−21.3, −7.1], p = 0.004** | **−10.6 [−16.4, −5.3], p = 0.0008** |
| Mean response, all calls (min) | +3.4 [−1.1, +8.6] | −4.6 [−8.8, −0.2], p = 0.053 | −0.6 [−4.0, +3.3] |

1. **The served-in-window gain of round 3 does not hold on new seeds.** The commander redirected
   5 ambulances on seeds 5–9 (9 on seeds 0–4); 3 of the 4 red patients at the calls it sent them to
   were served in window, but that is too few to move the totals. The round-3 gain was at least
   partly specific to the seeds we tuned on.
2. **Faster response to time-critical calls holds.** MA reached cardiac-arrest and stroke calls
   sooner than MA-NoNeg in round 2, round 3 and on the new seeds (11 of 14 new pairs, one tie);
   pooled over 30 pairs the difference is 10.6 min, p = 0.0008. We have not traced each case to its
   cause; the commander giving scarce ambulances to the most urgent call is the likely mechanism.
3. **Against B1 (pooled):** capability match +0.115 [+0.081, +0.151], p < 0.001; served in window
   −0.017 [−0.038, +0.005], not significant.

Conclusion after round 3: the agents send clearly more patients to a specialty-matched hospital than the
rule baseline. Negotiation and arbitration between agents measurably shorten the response to the
most urgent calls; we could not show a reliable gain in patients served in window. The bottleneck
in these scenarios is ambulances, not hospital choice.

## Changes for round 4

Before changing anything we split every loss of rounds 3 and the unseen-seed check (120 runs) by cause,
using `src/ers/eval/losses.py`. Of 1264 red patients, 31 % were served; 45 % could not have been saved even
with an ambulance waiting when they could leave (first unit too late, or still being freed from the
wreck), 19 % waited on scene for an ambulance, and only 5 % were lost to the hospital choice. Even a perfect
hospital choice would have lifted MA-NoNeg from 0.739 to at most 0.764 served, still below B1 (0.772):
negotiation over hospitals had almost nothing left to win. Three more findings:

- **The 3b Dispatch wasted ambulance time.** For loads whose outcome cannot depend on the hospital (green
  only; red with no matched hospital reachable in time) it proposed a farther hospital about three times in
  four, with rationales such as "the nearest hospital (H1)" when H3 was listed first. That cost 53–189
  one-way ambulance minutes per run; more yellow patients then turned red on scene (S3, 10 runs: B1 11,
  MA 23, MA-NoNeg 25).
- **The negotiation had concrete targets at the unit level.** Every trapped red patient that was lost had
  an idle rescue team available when the first unit arrived (one team frees one patient at a time); 13–23
  lost background red patients had an empty ambulance driving to a call without red patients at the time.
- **30 pairs are too few for a two-point effect.** The paired difference in served share has SD 0.061, so
  detecting +0.02 needs about 73 pairs; and seeds 0–9 had been looked at.

Applied to MA and MA-NoNeg alike unless noted, so the ablation stays fair: both variants see the same
information and have the same actions; only the review, counters and commander differ.

| Change | Where |
|---|---|
| Unit plans may pull an empty ambulance to a *starving* incident (urgent, a critical patient could leave now or soon, no ambulance there or coming) from a less urgent one: surplus units, units waiting for an extrication that lasts more than 15 minutes, and (new) units still driving to a call without red patients or code E | `policies/ma.py` `_unit_task`, `_waiting_units` |
| A second rescue team where two patients are trapped (two teams free two patients at once); B1 does the same | `policies/common.py` `teams_short`, `policies/b1_rules.py` |
| Unit negotiation, MA only: when Dispatch's plan leaves an incident worse off than a less urgent one, Incident Assessment reviews it and may counter, Dispatch accepts or counters back, up to 3 rounds, then the commander rules on both plans. It replaces the commander-only redirect of round 3 | `policies/ma.py` `_negotiate_units`; prompts `incident_assessment` v3, `dispatch_units` v2, `resource_allocation` v6 |
| Loads whose outcome cannot depend on the hospital go to the nearest hospital that can take them, decided in code without asking the agents (green only; red with no specialty-matched hospital reachable in the window even if it had room) | `policies/ma.py` `_outcome_neutral`, `_commit_nearest` |
| Hospital reports keep the reserve the hospital chose instead of only going down until the next report | `policies/ma.py` `_refresh_reports` |
| Doctors are assigned best fit (yellow patients to the doctor with the least spare capacity that fits, trauma and burn surgeons last). Found while testing: yellow patients on both trauma surgeons left a trauma center with free emergency doctors unable to take a red trauma patient. Environment change, all methods | `env/staff.py` `_doctor_for` |
| Strong tier (now Incident Assessment, Dispatch, Hospital Coordination, commander): qwen3:30b-a3b-instruct-2507 (30B MoE, about 3B active per token, no thinking mode; its chat template works on Ollama 0.6.8, the default qwen3 templates do not). Hospital agents: qwen2.5:3b | `configs/models.yaml`, `configs/exp_round4.yaml` |
| New metrics: red patients at triage served in window (fixed denominator), specialty match for red and yellow only; loss breakdown and hospital-choice ceiling | `eval/metrics.py`, `eval/losses.py` |
| 24 never-seen seeds (10–33) run seed by seed; primary metrics and comparisons fixed in the config before the run; every seed complete when the job ends is analysed; 4 processes share one GPU; a short check run first stops the job if the agents fail | `configs/exp_round4.yaml`, `eval/run_experiments.py`, `hpc/run_mvp.sbatch` |

## Round 4 (`configs/exp_round4.yaml`, seeds 10–29 without 27)

Cluster job 11611317 on one V100, 8 hours. The check run (MA, S5, seed 99) made 125 model calls with no
failure; across the experiment there were no model failures and no rule fallbacks. 251 of 288 runs
finished; 19 seeds were complete (57 pairs), seeds 27, 30, 32 and 33 are left out as fixed beforehand. The job
script then waited for the Ollama server instead of only the experiment processes and hit the time limit
before merging; every run had been saved as it finished, so the merge and reports were made afterwards
(`run_experiments --merge`) and the script was fixed. Full tables and the loss breakdown in
[`results_round4.md`](results_round4.md).

### Results

| | MA − B1 | MA − MA-NoNeg |
|---|---|---|
| Red patients served in window | **+0.098** [+0.057, +0.141], p < 0.001 | +0.016 [−0.009, +0.041], p = 0.245 |
| Critical incidents left unserved | **−1.03** [−1.42, −0.67], p < 0.001 | +0.04, p = 0.70 |
| Mean response, all calls (min) | **−17.0** [−22.5, −12.0], p < 0.001 | +1.2, p = 0.089 |
| Cardiac arrest / stroke response (min) | **−16.8** [−25.0, −9.5], p < 0.001 | +1.5, p = 0.40 |
| All patients served in window | **−0.046** [−0.069, −0.023], p < 0.001 | +0.012 [−0.001, +0.025], p = 0.071 |
| Sent to a specialty-matched hospital | **−0.101** [−0.124, −0.077], p < 0.001 | +0.004, p = 0.45 |

Round 3 on seeds 0–9 (30 pairs), for comparison against its own B1: served −0.017 (n.s.), red patients
−0.025 (n.s.), specialty match +0.115 (p < 0.001). The two rounds are not compared with each other
directly: round 4 changed the environment and B1.

### What the round-4 results say

1. **The agents now beat the rule baseline on every critical outcome.** For the first time the agents
   serve significantly more red patients than B1 and leave fewer critical incidents unserved, and
   ambulances arrive about 17 minutes sooner. Most of it is background calls: red patients from background
   calls served MA 131, MA-NoNeg 129, B1 78; lost before an ambulance could help MA 48, B1 110. The agents
   rank all open calls together and give scarce ambulances to the most urgent ones. The second rescue team
   helps every method: trapped red patients served B1 28, MA-NoNeg 27, MA 23 of 76 (round 3: 6 of 40 for
   every method).
2. **They serve fewer patients in total because of one hospital-choice error.** With the stronger model,
   Dispatch follows its speed-first role and proposes the nearby H3 for yellow trauma patients, which is
   the conflict the design wants. Hospital Coordination should then counter with the trauma center H1,
   which had room, but accepted (its rationale called H3 a match). Yellow-led loads sent to a non-matched
   hospital while a matched one had reported room: MA S1 47 of 108, S5 39 of 73 (MA-NoNeg S1 48 of 109,
   S5 39 of 66). Patients lost to the hospital choice: MA 176, MA-NoNeg 178, B1 26 (of 1691 per method).
   The role-rule check of Hospital Coordination catches a wrong counter or reject but not a wrong accept,
   so its retry never fired; in rounds 1–3 the 3b Dispatch usually proposed H1 itself, which hid the gap.
   Had every hospital choice been right, the share served would have been about 0.84 for the agents
   (MA 0.836, MA-NoNeg 0.824) against 0.780 for B1. We did not change the code after the run.
3. **Negotiation adds little on top of coordination.** MA − MA-NoNeg is small and not significant on the
   primary metrics; it is positive in S3 (served +0.026, p = 0.008; red patients +0.054, p = 0.035) and
   negative in S5 (red patients at triage −0.050, p = 0.038). The faster response to cardiac arrests that
   MA had over MA-NoNeg in round 3 is gone because both variants are now fast. The unit negotiation fired
   2.6 times per MA run; Incident Assessment countered in 134 of the 146 negotiations and Dispatch accepted
   every counter. But Dispatch already pulls
   ambulances and sends second teams on its own in both variants (redirects per run: MA 1.7, MA-NoNeg 1.5),
   so there was little left to correct.

Final conclusion: communication and coordination between the agents, mainly the joint ranking of all
open incidents and the allocation of scarce ambulances and rescue teams, give large and significant gains
over the rule baseline for critical patients. Multi-round negotiation on top of that adds little in these
scenarios. The remaining loss against the baseline comes from one identified error, Hospital Coordination
accepting a non-matched hospital, which the role-rule check should also catch.
