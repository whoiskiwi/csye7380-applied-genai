# Submission text (draft)

> Paste the part below the line into the Canvas text box. Fill in the repository link marked ⟨…⟩
> before submitting.

---

**Multi-Agent Emergency Response Coordination** — Qi Chen

Repository: ⟨link⟩ (start with `README.md` and the final report `docs/final_report.md`;
assumptions in `docs/assumptions.md`, experiment log in `docs/experiment_log.md`, final results in `docs/results_round4.md`)

**What we built.** A synthetic emergency-response environment (incidents with victims, severity and
time windows; 3 hospitals with ER beds, doctors and nurses with skills and workload limits;
6 ambulances; 3 rescue teams; a regional reserve staff pool) run by a discrete-event simulator, and
seven agents built with the OpenAI Agents SDK (5 agent types):

- **Incident Assessment** ranks all active incidents from the call-taker's noisy records, pre-alerts
  the hospital side, escalates mass-casualty incidents, and reviews Dispatch's unit plans.
- **Dispatch** assigns ambulances and rescue teams (it may pull an empty ambulance from a less
  urgent incident and send a second rescue team where two patients are trapped) and proposes a
  destination for every load (speed first).
- **Hospital Coordination** accepts, rejects or counters each proposed admission (specialty and
  capacity first) and negotiates the shared staff pool among the hospitals.
- **Three Hospital agents** report how many red / yellow / green patients they will still accept and
  request staff.
- **Resource Allocation** (incident commander) rules when the others cannot agree on units, a
  hospital or the staff pool, and on escalations.

Agents exchange structured messages (sender, recipient, message type, incident id, proposed action,
plus reason code, round and thread). They only propose; a rule-checking CAD layer executes valid
actions. Agents negotiate in three places: Dispatch and Incident Assessment on which incident gets
scarce ambulances and rescue teams, Dispatch and Hospital Coordination on each patient's hospital,
and the hospitals on the reserve staff pool; each takes up to three rounds of counter-proposals
before the commander rules.

**Does it help?** We compare four methods on identical generated instances: B0 nearest hospital,
B1 field-triage rules, MA-NoNeg (the same agents, models, information and actions with negotiation
removed) and MA (full system). MA vs B1 shows what the agents achieve; MA vs MA-NoNeg isolates
negotiation. Final run (round 4): 3 scenarios × 19 seeds that were never looked at, 57 paired
instances, metrics fixed before the run, no model failures. Against B1 the agents serve the critical
patients clearly better: red patients served in their window +9.8 points (95 % CI [+5.7, +14.1]),
critical incidents left unserved −1.0 per run, mean response 17.0 minutes sooner and cardiac-arrest /
stroke response 16.8 minutes sooner (all p < 0.001). The agents rank all open calls together and give
scarce ambulances to the most urgent ones. They serve 4.6 points fewer patients in total (p < 0.001),
and the logs show a single cause: Hospital Coordination accepted Dispatch's nearby non-trauma hospital
for yellow trauma patients although the trauma center had room, and our role-rule check catches a wrong
counter but not a wrong accept. Had those choices been right, the agents would serve about 84 % of
patients against 78 % for B1. Negotiation on top of coordination adds little: MA − MA-NoNeg is +1.2
points served (p = 0.07), significant only in the food-poisoning scenario. In round 3 the agents were
level with B1 on patients served and better only on specialty match (+11.5 points, p < 0.001).

**Iteration.** We ran four rounds. Round 1 looked as if negotiation helped a lot, but reading the
decision logs showed that bugs (an "accept" that silently changed the hospital, wrong labels for green
patients, commander redirects of ambulances waiting for trapped patients) hurt the version without
negotiation more; after fixing them (round 2) the gap disappeared. Round 3 let the commander move
ambulances waiting for long extrications and showed a significant gain, but it did not hold on seeds
we had not tuned on. Before round 4 we split every loss by cause: only 5 % of the red patients we lost
were lost to the hospital choice, which is all that negotiation then decided; 64 % were lost before or
while waiting for an ambulance. Round 4 therefore extended negotiation to the ambulances and rescue
teams, let code send loads whose outcome cannot depend on the hospital to the nearest one, gave the
deciding roles a stronger free model, and ran 24 new seeds with the analysis fixed in advance.
`docs/experiment_log.md` gives the evidence for every change.

**Visualization.** `streamlit run app/streamlit_app.py` replays any run minute by minute: incident
map with severity and assigned units, resource dashboard (ambulances, rescue teams, beds, doctors,
nurses), agent activity panel with messages and pending requests, negotiation history with every
thread and decision record, performance indicators over time, and a method-comparison page.

**Data and reproducibility.** Incident numbers are generated with fixed seeds from documented
assumptions; the call-taker notes are written once by the LLM and cached. Models are free
open-source models served by Ollama on the Northeastern Explorer GPU cluster (round 4:
qwen3:30b-a3b-instruct-2507 for the four deciding roles, qwen2.5:3b for the hospital agents); every
model response is cached, so `cache_mode: replay` reproduces the results exactly without a GPU
(the cache, about 123 MB, is kept outside the repository because of its size).
