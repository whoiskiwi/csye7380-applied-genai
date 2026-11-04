# Assumptions

Every assumed value and the reason for it. The values used by the code are those in `configs/*.yaml`;
this document is kept in sync with them. Assumptions are frozen before an experiment; any later change
is recorded.

Status: frozen for round 4, the final experiment. The calibration process is in the "Calibration log"
at the end.

## 1. Map and traffic (`configs/assumptions.yaml` → `map`)

| Parameter | Value | Reason |
|---|---|---|
| Map | 30 × 30 km schematic grid, 3 × 3 congestion zones | no real geography needed; easy to reproduce and visualize |
| Distance | Manhattan distance | approximates a city road network |
| Speed | 60 km/h (1 km per minute) | average urban speed of an ambulance with lights and siren |
| Congestion factor | 1.0 normally; rush hour 1.2–1.5 (highest downtown) | makes "nearest" and "fastest" differ |
| River and bridge | a river at x = 22 km, crossed only by the bridge at (22, 15) | puts the trauma center H1 "across the bridge" |
| Hospitals from downtown | H1 about 16 min (across the bridge), H2 about 10 min, H3 about 5 min | see the hospital profiles |

## 2. Call-taker (a human role, simulated in code)

| Parameter | Value | Reason |
|---|---|---|
| Reported casualty count | true count × (1 + error), error uniform within ±30 %, at least 1; added or missing casualties are recorded as green | counts given over the phone are often wrong |
| Reported severity | each casualty has a 20 % chance of being reported one level too severe or too mild | callers are not medical staff |
| Call note text | written by a local LLM (qwen2.5:3b) from the reported values as a 1–3 sentence English call note, written once and cached in `data/generated/call_texts/`; it must contain the address and the reported count (and mention trapped victims when there are any), otherwise it is rewritten; after 3 failures a template is used | the assignment asks for synthetic data generated with an LLM; the numbers come from code so they are reproducible, and the text is for display only, not used in agent decisions |
| Dispatch code | protocol rules: cardiac arrest → E; red reported or ≥ 5 casualties → D; stroke, chest pain, breathing problems → C; yellow reported → B; only green → A; otherwise → Ω | in practice derived by a person following the protocol, not by AI |

## 3. Dispatch codes and response mode

| Code | Meaning | Unit sent | Lights and siren |
|---|---|---|---|
| E | immediately life-threatening, needs resuscitation (e.g. cardiac arrest) | nearest unit, advanced life support preferred | yes |
| D | highest priority | advanced life support | yes |
| C | high priority | advanced life support | yes |
| B | medium priority | basic life support | depends |
| A | low priority | basic life support | no |
| Ω | may not need an ambulance | none (referral) | — |

## 4. Units (`configs/resources.yaml`, `assumptions.yaml` → `units`)

| Parameter | Value | Reason |
|---|---|---|
| Ambulances | 6 by default (4 advanced, 2 basic); configurable 3–8 | the assignment suggests "e.g. 5" and allows changes; with 5, one major incident makes background calls wait over an hour (see the calibration log) |
| Ambulance load | counted in load units, 2 per ambulance: red 2 (a red patient fills an ambulance), yellow 1, green ⅔ (up to 3 seated walking wounded) | walking wounded are often transported together in mass-casualty incidents |
| Time on scene | 10 min per load | loading and first treatment |
| Hospital handover | 15 min | after handover the ambulance is free again, at the hospital |
| Rescue teams | 3 (rescue, fire + rescue, rescue) | cover the extrication demand |
| Rescue teams per incident | 1 before triage; after triage as many as patients trapped or being freed, at most 2 (the same for every method, including B1) | one team frees one patient at a time; with two patients trapped, two teams can free them at once, as real incidents send more rescue units when several people are trapped |
| Extrication time | trapped 10–30 min per person, fire 10–20 min per person | trapped patients must be freed before transport |
| Mutual aid from outside | arrives after about 20 min (not implemented) | |

## 5. Hospitals and staff (`configs/hospitals.yaml`)

| Parameter | Value | Reason |
|---|---|---|
| ER beds | H1 12, H2 8, H3 12; occupied at the start: H1 5, H2 3, H3 4 | tight but not fully blocked |
| Doctors | H1: trauma 2, burn 1, emergency 2; H2: pediatric 2, emergency 1; H3: emergency 3, cardiology 1 | match each hospital's specialty |
| Nurses | H1 10, H2 8, H3 8 (H3 only 6 in scenario S3) | |
| Workload | every doctor and nurse has capacity 1.0. Doctors: red 1.0, yellow 0.25; nurses: red 0.5, yellow 0.25, green ⅙ | critical patients need intensive care |
| Doctor for a red patient | the matching specialist or an emergency doctor (emergency doctors can stabilize); whether it counts as a "capability match" is set by the capability matrix | a community hospital can stabilize and transfer, but that is not a match |
| Doctor assignment | red patients get a doctor in the specialty order listed for their category (e.g. adult trauma: trauma surgeon first, then emergency); yellow patients go to the doctor who can take them with the least spare capacity, trauma and burn surgeons last | keeps whole doctors free for red patients, as an ED charge nurse would; otherwise yellow patients occupy the trauma surgeons and the trauma center cannot take a red trauma patient while emergency doctors are free |
| Effective intake | min(free beds, doctor capacity, nurse capacity), checked per patient | beds and staff are both needed |
| ER stay | red 60, yellow 45, green 20 min | in a mass-casualty incident hospitals activate their surge plan and ER patients move quickly to the OR or wards |
| Regional reserve staff pool | 1 emergency doctor and 4 nurses, shared by the three hospitals | the assignment asks for hospitals competing for a limited pool of medical staff |
| Reserve staff arrival | 30 min after allocation; not returned before the scenario ends | call-in and travel time |
| Intake limits | hospitals report red / yellow / green counts, no bargaining over single patients; a report may be below the real capacity (a reserve for critical patients) but never above | as in practice |
| Refusal | only before the patient departs; at departure the bed and staff are reserved and the hospital can no longer refuse | US emergency departments cannot turn away a patient at the door |

**Capability matrix** (2 = capability match, 1 = can take but not best, 0 = cannot take):

| Category | H1 trauma center | H2 children's hospital | H3 community hospital |
|---|---|---|---|
| Adult trauma | 2 | 0 | 1 |
| Pediatric trauma | 1 | 2 | 1 |
| Adult burn | 2 | 0 | 0 |
| Pediatric burn | 2 | 1 | 0 |
| Stroke | 2 | 0 | 1 |
| Cardiac | 1 | 0 | 2 |
| Adult medical, poisoning | 2 | 0 | 2 |
| Pediatric medical, poisoning | 1 | 2 | 1 |

## 6. Severity and outcomes (`assumptions.yaml` → `outcomes`)

| Parameter | Value | Reason |
|---|---|---|
| Triage | START: red, yellow, green, black | the standard mass-casualty triage method |
| Red window | reach a capability-matched (2) hospital within 60 min of the call | the common "golden hour" |
| Yellow window | reach a capability-matched hospital within 240 min | delayed-care category |
| Yellow deterioration | still on scene 90 min after the call → turns red; the red window restarts at that moment | models time pressure |
| Green | served on arrival at any hospital that can take them (≥ 1) | minor injuries |
| Black | not transported; counted neither as served nor as unserved | expectant category |
| Unserved critical incident | an incident with red patients, not all of whom reached a capability-matched hospital in their window | |

## 7. Scenarios (`configs/scenarios/*.yaml`)

| Scenario | Major incident | Background calls | Traffic | Hospitals |
|---|---|---|---|---|
| S1 freeway pile-up | t = 5, 8 casualties (2 red, 3 yellow, 3 green), 2 trapped | 11, always including a cardiac arrest and a stroke | rush hour | normal |
| S3 banquet food poisoning | t = 10, 20 casualties (3 red, 7 yellow, 10 green) | 12, always including 2 chest pain | normal | H3 short of 2 nurses |
| S5 two major incidents at once | t = 5 pile-up with 8 casualties + t = 12 food poisoning with 20 | 10, always including a cardiac arrest | rush hour | normal |

Background call mix: cardiac arrest 10 %, stroke 10 %, chest pain 20 %, fall 25 %, breathing problems
20 %, other 15 %; 10 % are children; locations drawn from a Gaussian mixture around 4 hotspots. Calls
arrive within 120 minutes; a run lasts at most 420 minutes.

## 8. Negotiation and models

| Parameter | Value | Reason |
|---|---|---|
| Maximum negotiation rounds | 3, then the commander rules | |
| Retry on failure | 1, then the rule decision | every run completes |
| Hospital report refresh | when intake changes materially (a level goes from 0 to non-zero or back, or changes by ≥ 3) or after 20 minutes. Between reports, the reserve the hospital chose is kept and the reported counts follow the real capacity up and down | how a hospital status board is updated; also saves model calls |
| Decision time | 0 simulated minutes | model speed does not affect outcomes |
| Backends | mock (tests) + open-source models on Ollama, on a GPU of the Northeastern Explorer cluster; temperature 0; every response cached | free and reproducible |
| Strong tier | qwen3:30b-a3b-instruct-2507 (30B mixture-of-experts model, about 3B parameters active per token, no thinking mode): Incident Assessment, Dispatch, Hospital Coordination, commander | these four roles weigh conflicting goals; the 3b Dispatch often misread the option list (e.g. called the farthest hospital the nearest). This model is faster than qwen2.5:14b and its chat template runs on the cluster's pinned Ollama 0.6.8 (the default qwen3 templates need a newer Ollama) |
| Fast tier | qwen2.5:3b: the three hospitals | they only report intake limits; structured input, frequent calls |
| Models in rounds 1–3 | strong tier qwen2.5:14b (Hospital Coordination and the commander only), all others qwen2.5:3b | the results of those rounds use these models |
| Pulling an empty ambulance | only to a *starving* urgent incident: code E or red patients, a critical patient can leave now or soon, and no empty ambulance on scene or on the way. Ambulances with no patient on board can be pulled: (1) surplus ambulances (an incident keeps as many empty ambulances as it still needs trips, the closest ones; the rest can be pulled); (2) ambulances waiting on scene for an extrication (every patient left there is trapped), only if the next patient will not be freed within 15 minutes, with an ambulance sent back once they are freed; (3) ambulances driving to an incident with no red patients and not code E. The source incident must be less urgent than the target | a real dispatch center weighs "waiting for an extrication" or "a minor call" against a cardiac arrest elsewhere. Round 2 forbade pulling ambulances waiting for an extrication, and in S1 it served 3 fewer cardiac-arrest patients while the trapped patients could not have made their window anyway (see `experiment_log.md`). 15 minutes is about the time to send another ambulance back to the scene. The remaining extrication time shown is the simulator's true value (a simplification: in reality it is the rescue team's estimate) |
| Unit negotiation | Dispatch's unit plan may include pulls and a second rescue team (MA and MA-NoNeg alike). In the full MA, when the plan leaves an incident worse off than a less urgent one, Incident Assessment reviews and counters, Dispatch accepts or counters back, up to 3 rounds, then the commander rules; MA-NoNeg executes Dispatch's plan as proposed | both variants see the same information and have the same actions; only negotiation differs, so the ablation stays fair |
| Outcome-neutral loads | loads with only green patients, and red loads with no capability-matched hospital reachable in the window (even if that hospital had room), go to the nearest hospital that can take them (within the hospital's report first), decided in code without asking the agents or negotiating | the hospital does not change the outcome, and the nearest one frees the ambulance soonest. Round-3 logs showed the 3b Dispatch chose a farther hospital for about three in four of these loads, wasting 53–189 one-way ambulance minutes per run |
| Role-rule check | when an agent breaks a rule of its own prompt (e.g. moving a load to a farther hospital of the same suitability), it is told which rule and answers once more; the second answer is used either way and the count is logged | the decision stays with the agent; a small model gets one chance to correct itself; violation counts are reported with the results |

## Calibration log (M2)

The first baseline runs of the three scenarios showed a severely overloaded system (S1 mean response
87 minutes, about 3 % of red patients served in window): every method was close to failure and the
methods could not be compared. After checking each factor we made these changes:

| Change | Old value | New value | Reason |
|---|---|---|---|
| Speed | 50 km/h | 60 km/h | 20–25 minutes to the scene is not realistic for urban EMS |
| Rush-hour congestion | up to 2.0 | up to 1.5 | same |
| Ambulance load | at most 2 patients | load units (up to 3 green) | transporting walking wounded together is common practice |
| ER stay | red 120 / yellow 60 / green 30 | 60 / 45 / 20 | beds stayed full, ambulances waited for beds on scene, and the whole system jammed |
| Beds | 10 / 8 / 10 | 12 / 8 / 12 | same |
| Call period | 90 minutes | 120 minutes | 11 background calls within 90 minutes alone keep 5–6 ambulances fully busy |
| Ambulances | 5 | 6 | with 5, S1 mean response was still about an hour |
| Food poisoning casualties | 30 | 20 | 5–6 ambulances without mutual aid cannot handle 30; mutual aid is a later feature |

After these changes S1 and S3 are tight but leave room for improvement; S5 (two major incidents at once)
is still heavily overloaded and is kept as a stress test.
