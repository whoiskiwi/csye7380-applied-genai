# Results, round 4 (final)

Experiment `configs/exp_round4.yaml`: 3 scenarios × 19 seeds (10–29 without 27), 57 paired instances, 4 methods on the same generated instances. Seeds 10–33 had never been run or looked at; the rule fixed before the run was to analyse every seed complete when the 8-hour cluster job ended (seeds 27, 30, 32, 33 were not, and are left out). Primary metrics (served in window, red patients in window, cardiac arrest / stroke response) and comparisons (MA − MA-NoNeg, MA − B1) were also fixed before the run.

Models: `qwen3:30b-a3b-instruct-2507-q4_K_M` for Incident Assessment, Dispatch, Hospital Coordination and the commander, `qwen2.5:3b` for the hospital agents; Ollama 0.6.8 on one Tesla V100 (Explorer job 11611317). Model calls per agent run: 109 on average, 0 failures, 0 rule fallbacks.

Paired differences: mean over (scenario, seed) pairs, 95 % bootstrap CI, Wilcoxon signed-rank p; **✓** = p < 0.05.

## Baselines, round 3 and round 4 together

Each round is compared with its own baselines on its own instances. Round 4 changed the environment (doctor assignment) and B1 (two rescue teams for two trapped patients), so the rounds are not compared with each other directly.

![MA − B1 in round 3 and round 4](assets/round_comparison.png)

**MA − B1**

| Metric | Round 3 (30 pairs, seeds 0–9) | Round 4 (57 pairs) |
|---|---|---|
| All patients served in window (share) | -0.017 [-0.038, +0.005], p = 0.174 | -0.046 [-0.069, -0.023], p < 0.001 **✓** |
| Red patients served in window (share) | -0.025 [-0.079, +0.030], p = 0.400 | +0.098 [+0.057, +0.141], p < 0.001 **✓** |
| Critical incidents left unserved (per run) | -0.23 [-0.90, +0.40], p = 0.659 | -1.03 [-1.42, -0.67], p < 0.001 **✓** |
| Mean response, all calls (min) | -4.4 [-13.8, +4.7], p = 0.934 | -17.0 [-22.5, -12.0], p < 0.001 **✓** |
| Cardiac arrest / stroke response (min) | -10.8 [-26.6, +2.6], p = 0.482 | -16.8 [-25.0, -9.5], p < 0.001 **✓** |
| Sent to a specialty-matched hospital (share) | +0.115 [+0.081, +0.151], p < 0.001 **✓** | -0.101 [-0.124, -0.077], p < 0.001 **✓** |

**MA − MA-NoNeg (the value of negotiation)**

| Metric | Round 3 (30 pairs) | Round 4 (57 pairs) |
|---|---|---|
| All patients served in window (share) | +0.019 [-0.002, +0.040], p = 0.148 | +0.012 [-0.001, +0.025], p = 0.071 |
| Red patients served in window (share) | +0.033 [-0.017, +0.079], p = 0.203 | +0.016 [-0.009, +0.041], p = 0.245 |
| Critical incidents left unserved (per run) | -0.30 [-0.70, +0.13], p = 0.204 | +0.04 [-0.23, +0.30], p = 0.702 |
| Mean response, all calls (min) | -0.6 [-4.0, +3.3], p = 0.491 | +1.2 [-0.9, +3.3], p = 0.089 |
| Cardiac arrest / stroke response (min) | -10.6 [-16.4, -5.3], p < 0.001 **✓** | +1.5 [-0.9, +4.6], p = 0.400 |
| Sent to a specialty-matched hospital (share) | +0.022 [-0.008, +0.051], p = 0.139 | +0.004 [-0.006, +0.015], p = 0.446 |

**Means per method**

| Metric | R3 B0 | R3 B1 | R3 MA-NoNeg | R3 MA | R4 B0 | R4 B1 | R4 MA-NoNeg | R4 MA |
|---|---|---|---|---|---|---|---|---|
| All patients served in window (share) | 0.615 | 0.784 | 0.749 | 0.767 | 0.651 | 0.775 | 0.717 | 0.728 |
| Red patients served in window (share) | 0.317 | 0.424 | 0.366 | 0.399 | 0.330 | 0.465 | 0.547 | 0.563 |
| Critical incidents left unserved (per run) | 5.17 | 4.67 | 4.73 | 4.43 | 5.14 | 4.63 | 3.56 | 3.60 |
| Mean response, all calls (min) | 87.3 | 87.5 | 83.6 | 83.1 | 71.8 | 83.0 | 64.7 | 65.9 |
| Cardiac arrest / stroke response (min) | 96.3 | 53.8 | 53.6 | 43.0 | 83.0 | 48.3 | 30.0 | 31.5 |
| Sent to a specialty-matched hospital (share) | 0.679 | 0.810 | 0.903 | 0.925 | 0.669 | 0.826 | 0.721 | 0.725 |

## What round 4 shows

1. **Against the rule baseline, the agents serve the critical patients clearly better.** More red patients reach a matched hospital in their window, fewer critical incidents are left unserved, and ambulances arrive about 17 minutes sooner (cardiac arrest and stroke included); all p < 0.001. Red patients from background calls are where most of it comes from (see the loss breakdown): the agents rank all open calls together and give scarce ambulances to the most urgent ones.
2. **The agents serve fewer patients in total, because of one diagnosed hospital-choice error.** Dispatch now follows its speed-first role and proposes the nearby H3 for yellow trauma patients; Hospital Coordination should counter with the trauma center H1, which had room, but accepted instead (its rationale called H3 a match). Yellow-led loads sent to a non-matched hospital while a matched one had reported room: MA-NoNeg S1 48 of 109, MA-NoNeg S3 11 of 153, MA-NoNeg S5 39 of 66, MA S1 47 of 108, MA S3 8 of 153, MA S5 39 of 73. The role-rule check of Hospital Coordination catches a wrong counter or reject but not a wrong accept, so the retry never fired. Had every hospital choice been right, the agents' share served would be about 0.84 (MA 0.836, MA-NoNeg 0.824) against 0.780 for B1 (hospital-choice ceiling below). The code was not changed after the run, so the reported numbers stay those of the pre-registered setup.
3. **Negotiation adds little on top of coordination.** MA − MA-NoNeg is small on every primary metric; it is significant in S3 (served +0.026, p = 0.008; red patients +0.054, p = 0.035) and negative in S5 (red patients at triage -0.050, p = 0.038). The new unit negotiation fired 2.6 times per MA run: Dispatch can already pull ambulances and send a second rescue team on its own in both variants (MA 1.7, MA-NoNeg 1.5 redirects per run), so Incident Assessment rarely had a plan to correct.

## Loss breakdown (round 4)

Red patients by the first phase that made their window impossible (counts summed over runs).

| policy | served | lost before free | waited for ambulance | non-matched hospital | farther matched hospital | total |
|---|---|---|---|---|---|---|
| B0 | 139 | 306 | 34 | 44 | 6 | 529 |
| B1 | 225 | 276 | 96 | 22 | 2 | 621 |
| MA | 279 | 173 | 104 | 31 | 8 | 595 |
| MA-NoNeg | 279 | 185 | 112 | 27 | 7 | 610 |

By origin of the red patient:

| origin | policy | served | lost before free | waited for ambulance | non-matched hospital | farther matched hospital |
|---|---|---|---|---|---|---|
| background | B0 | 44 | 147 | 0 | 18 | 0 |
| background | B1 | 78 | 110 | 2 | 19 | 0 |
| background | MA | 131 | 48 | 3 | 27 | 0 |
| background | MA-NoNeg | 129 | 53 | 1 | 25 | 1 |
| deteriorated | B0 | 36 | 60 | 26 | 5 | 3 |
| deteriorated | B1 | 59 | 74 | 85 | 3 | 1 |
| deteriorated | MA | 55 | 63 | 68 | 4 | 6 |
| deteriorated | MA-NoNeg | 56 | 65 | 85 | 2 | 3 |
| major free | B0 | 58 | 45 | 8 | 0 | 3 |
| major free | B1 | 60 | 45 | 8 | 0 | 1 |
| major free | MA | 70 | 18 | 24 | 0 | 2 |
| major free | MA-NoNeg | 67 | 21 | 23 | 0 | 3 |
| major trapped | B0 | 1 | 54 | 0 | 21 | 0 |
| major trapped | B1 | 28 | 47 | 1 | 0 | 0 |
| major trapped | MA | 23 | 44 | 9 | 0 | 0 |
| major trapped | MA-NoNeg | 27 | 46 | 3 | 0 | 0 |

Hospital-choice ceiling: served share if every hospital-choice loss had been avoided.

| policy | patients | served_rate | lost_to_hospital_choice | ceiling_served_rate |
|---|---|---|---|---|
| B0 | 1691 | 0.668 | 221 | 0.799 |
| B1 | 1691 | 0.765 | 26 | 0.780 |
| MA | 1691 | 0.732 | 176 | 0.836 |
| MA-NoNeg | 1691 | 0.719 | 178 | 0.824 |

Mean transport minutes per patient:

| policy | transport_min_mean |
|---|---|
| B0 | 12.030 |
| B1 | 14.400 |
| MA | 13.050 |
| MA-NoNeg | 13.020 |


## Full tables


3 scenarios × 19 seeds; every method runs on the same generated instances. MA and MA-NoNeg use the same local model and prompts; the only difference is negotiation.

### Mean per scenario

**Served in window (share)**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 0.501 | 0.770 | 0.645 | 0.645 |
| S3 banquet food poisoning | 0.870 | 0.942 | 0.911 | 0.938 |
| S5 two major incidents at once | 0.582 | 0.612 | 0.594 | 0.602 |

**Red patients in window (share)**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 0.247 | 0.419 | 0.570 | 0.576 |
| S3 banquet food poisoning | 0.618 | 0.789 | 0.788 | 0.842 |
| S5 two major incidents at once | 0.125 | 0.187 | 0.283 | 0.270 |

**Red at triage, in window (share)**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 0.247 | 0.422 | 0.563 | 0.573 |
| S3 banquet food poisoning | 0.612 | 0.782 | 0.810 | 0.874 |
| S5 two major incidents at once | 0.048 | 0.191 | 0.403 | 0.353 |

**Unserved critical incidents**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 4.263 | 4.000 | 2.789 | 2.789 |
| S3 banquet food poisoning | 2.684 | 1.737 | 1.789 | 1.316 |
| S5 two major incidents at once | 8.474 | 8.158 | 6.105 | 6.684 |

**Capability match (share)**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 0.407 | 0.712 | 0.524 | 0.524 |
| S3 banquet food poisoning | 0.885 | 0.924 | 0.891 | 0.913 |
| S5 two major incidents at once | 0.715 | 0.842 | 0.748 | 0.738 |

**Capability match, red + yellow only (share)**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 0.450 | 0.812 | 0.608 | 0.604 |
| S3 banquet food poisoning | 0.871 | 0.942 | 0.881 | 0.916 |
| S5 two major incidents at once | 0.690 | 0.866 | 0.747 | 0.731 |

**Mean response time (min)**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 30.141 | 38.022 | 32.066 | 31.754 |
| S3 banquet food poisoning | 57.482 | 59.445 | 54.212 | 56.543 |
| S5 two major incidents at once | 127.728 | 151.466 | 107.938 | 109.516 |

**Cardiac arrest / stroke response (min)**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 30.693 | 31.238 | 21.886 | 21.864 |
| S3 banquet food poisoning | 60.636 | 29.271 | 21.624 | 23.844 |
| S5 two major incidents at once | 153.999 | 81.386 | 45.272 | 47.680 |

**Ambulance utilisation**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 0.851 | 0.862 | 0.847 | 0.844 |
| S3 banquet food poisoning | 0.886 | 0.903 | 0.905 | 0.898 |
| S5 two major incidents at once | 0.923 | 0.940 | 0.936 | 0.934 |

### Paired difference: MA − MA-NoNeg

Positive `diff_mean` means A is higher. 95 % CI by bootstrap over (scenario, seed) pairs; Wilcoxon signed-rank p-value (n is small, so treat it as indicative).

| group | metric | n | MA_mean | MA-NoNeg_mean | diff_mean | ci95_low | ci95_high | wilcoxon_p | better |
|---|---|---|---|---|---|---|---|---|---|
| all | served_rate | 57 | 0.728 | 0.717 | 0.012 | -0.001 | 0.025 | 0.071 | A |
| all | red_in_window_rate | 57 | 0.563 | 0.547 | 0.016 | -0.009 | 0.041 | 0.245 | A |
| all | red_initial_in_window_rate | 57 | 0.600 | 0.592 | 0.008 | -0.020 | 0.037 | 0.638 | A |
| all | unserved_critical_incidents | 57 | 3.596 | 3.561 | 0.035 | -0.228 | 0.298 | 0.702 | B |
| all | capability_match_rate | 57 | 0.725 | 0.721 | 0.004 | -0.006 | 0.015 | 0.446 | A |
| all | capability_match_rate_ry | 57 | 0.750 | 0.746 | 0.005 | -0.011 | 0.022 | 0.721 | A |
| all | response_time_mean | 57 | 65.938 | 64.739 | 1.199 | -0.871 | 3.256 | 0.089 | B |
| all | time_critical_response_mean | 54 | 31.534 | 30.037 | 1.497 | -0.925 | 4.642 | 0.400 | B |
| all | ambulance_utilisation | 57 | 0.892 | 0.896 | -0.004 | -0.012 | 0.004 | 0.623 |  |
| S1 freeway pileup | served_rate | 19 | 0.645 | 0.645 | -0.000 | -0.022 | 0.025 | 0.865 | B |
| S1 freeway pileup | red_in_window_rate | 19 | 0.576 | 0.570 | 0.006 | -0.036 | 0.050 | 0.674 | A |
| S1 freeway pileup | red_initial_in_window_rate | 19 | 0.573 | 0.563 | 0.009 | -0.025 | 0.044 | 0.302 | A |
| S1 freeway pileup | unserved_critical_incidents | 19 | 2.789 | 2.789 | 0.000 | -0.474 | 0.421 | 0.861 | = |
| S1 freeway pileup | capability_match_rate | 19 | 0.524 | 0.524 | 0.000 | -0.017 | 0.017 | 0.865 | A |
| S1 freeway pileup | capability_match_rate_ry | 19 | 0.604 | 0.608 | -0.004 | -0.026 | 0.017 | 0.674 | B |
| S1 freeway pileup | response_time_mean | 19 | 31.754 | 32.066 | -0.313 | -1.189 | 0.481 | 0.730 | A |
| S1 freeway pileup | time_critical_response_mean | 19 | 21.864 | 21.886 | -0.022 | -1.800 | 1.872 | 0.938 | A |
| S1 freeway pileup | ambulance_utilisation | 19 | 0.844 | 0.847 | -0.004 | -0.021 | 0.012 | 0.925 |  |
| S3 banquet food poisoning | served_rate | 19 | 0.938 | 0.911 | 0.026 | 0.010 | 0.044 | 0.008 | A |
| S3 banquet food poisoning | red_in_window_rate | 19 | 0.842 | 0.788 | 0.054 | 0.011 | 0.099 | 0.035 | A |
| S3 banquet food poisoning | red_initial_in_window_rate | 19 | 0.874 | 0.810 | 0.064 | 0.013 | 0.126 | 0.043 | A |
| S3 banquet food poisoning | unserved_critical_incidents | 19 | 1.316 | 1.789 | -0.474 | -0.947 | -0.053 | 0.046 | A |
| S3 banquet food poisoning | capability_match_rate | 19 | 0.913 | 0.891 | 0.021 | 0.002 | 0.041 | 0.045 | A |
| S3 banquet food poisoning | capability_match_rate_ry | 19 | 0.916 | 0.881 | 0.034 | 0.002 | 0.067 | 0.133 | A |
| S3 banquet food poisoning | response_time_mean | 19 | 56.543 | 54.212 | 2.331 | 0.687 | 4.198 | 0.016 | B |
| S3 banquet food poisoning | time_critical_response_mean | 16 | 23.844 | 21.624 | 2.220 | -1.051 | 4.969 | 0.074 | B |
| S3 banquet food poisoning | ambulance_utilisation | 19 | 0.898 | 0.905 | -0.007 | -0.021 | 0.006 | 0.485 |  |
| S5 two major incidents at once | served_rate | 19 | 0.602 | 0.594 | 0.008 | -0.013 | 0.030 | 0.483 | A |
| S5 two major incidents at once | red_in_window_rate | 19 | 0.270 | 0.283 | -0.013 | -0.045 | 0.020 | 0.470 | B |
| S5 two major incidents at once | red_initial_in_window_rate | 19 | 0.353 | 0.403 | -0.050 | -0.097 | -0.008 | 0.038 | B |
| S5 two major incidents at once | unserved_critical_incidents | 19 | 6.684 | 6.105 | 0.579 | 0.211 | 1.000 | 0.013 | B |
| S5 two major incidents at once | capability_match_rate | 19 | 0.738 | 0.748 | -0.010 | -0.026 | 0.006 | 0.306 | B |
| S5 two major incidents at once | capability_match_rate_ry | 19 | 0.731 | 0.747 | -0.016 | -0.044 | 0.009 | 0.357 | B |
| S5 two major incidents at once | response_time_mean | 19 | 109.516 | 107.938 | 1.578 | -4.150 | 7.459 | 0.478 | B |
| S5 two major incidents at once | time_critical_response_mean | 19 | 47.680 | 45.272 | 2.408 | -3.609 | 10.882 | 0.979 | B |
| S5 two major incidents at once | ambulance_utilisation | 19 | 0.934 | 0.936 | -0.002 | -0.013 | 0.009 | 0.711 |  |

### Paired difference: MA − B1

Positive `diff_mean` means A is higher. 95 % CI by bootstrap over (scenario, seed) pairs; Wilcoxon signed-rank p-value (n is small, so treat it as indicative).

| group | metric | n | MA_mean | B1_mean | diff_mean | ci95_low | ci95_high | wilcoxon_p | better |
|---|---|---|---|---|---|---|---|---|---|
| all | served_rate | 57 | 0.728 | 0.775 | -0.046 | -0.069 | -0.023 | 0.001 | B |
| all | red_in_window_rate | 57 | 0.563 | 0.465 | 0.098 | 0.057 | 0.141 | 0.000 | A |
| all | red_initial_in_window_rate | 57 | 0.600 | 0.465 | 0.135 | 0.089 | 0.183 | 0.000 | A |
| all | unserved_critical_incidents | 57 | 3.596 | 4.632 | -1.035 | -1.421 | -0.667 | 0.000 | A |
| all | capability_match_rate | 57 | 0.725 | 0.826 | -0.101 | -0.124 | -0.077 | 0.000 | B |
| all | capability_match_rate_ry | 57 | 0.750 | 0.873 | -0.123 | -0.150 | -0.094 | 0.000 | B |
| all | response_time_mean | 57 | 65.938 | 82.978 | -17.040 | -22.462 | -12.041 | 0.000 | A |
| all | time_critical_response_mean | 54 | 31.534 | 48.300 | -16.766 | -25.038 | -9.453 | 0.000 | A |
| all | ambulance_utilisation | 57 | 0.892 | 0.902 | -0.010 | -0.019 | -0.000 | 0.044 |  |
| S1 freeway pileup | served_rate | 19 | 0.645 | 0.770 | -0.125 | -0.158 | -0.091 | 0.000 | B |
| S1 freeway pileup | red_in_window_rate | 19 | 0.576 | 0.419 | 0.157 | 0.072 | 0.240 | 0.003 | A |
| S1 freeway pileup | red_initial_in_window_rate | 19 | 0.573 | 0.422 | 0.151 | 0.061 | 0.238 | 0.005 | A |
| S1 freeway pileup | unserved_critical_incidents | 19 | 2.789 | 4.000 | -1.211 | -1.789 | -0.579 | 0.003 | A |
| S1 freeway pileup | capability_match_rate | 19 | 0.524 | 0.712 | -0.188 | -0.219 | -0.152 | 0.000 | B |
| S1 freeway pileup | capability_match_rate_ry | 19 | 0.604 | 0.812 | -0.207 | -0.244 | -0.165 | 0.000 | B |
| S1 freeway pileup | response_time_mean | 19 | 31.754 | 38.022 | -6.268 | -8.401 | -4.333 | 0.000 | A |
| S1 freeway pileup | time_critical_response_mean | 19 | 21.864 | 31.238 | -9.374 | -12.583 | -6.319 | 0.000 | A |
| S1 freeway pileup | ambulance_utilisation | 19 | 0.844 | 0.862 | -0.019 | -0.041 | 0.004 | 0.104 |  |
| S3 banquet food poisoning | served_rate | 19 | 0.938 | 0.942 | -0.005 | -0.025 | 0.015 | 0.774 | B |
| S3 banquet food poisoning | red_in_window_rate | 19 | 0.842 | 0.789 | 0.054 | -0.009 | 0.124 | 0.173 | A |
| S3 banquet food poisoning | red_initial_in_window_rate | 19 | 0.874 | 0.782 | 0.093 | 0.023 | 0.172 | 0.038 | A |
| S3 banquet food poisoning | unserved_critical_incidents | 19 | 1.316 | 1.737 | -0.421 | -1.000 | 0.105 | 0.174 | A |
| S3 banquet food poisoning | capability_match_rate | 19 | 0.913 | 0.924 | -0.012 | -0.030 | 0.007 | 0.339 | B |
| S3 banquet food poisoning | capability_match_rate_ry | 19 | 0.916 | 0.942 | -0.026 | -0.057 | 0.005 | 0.073 | B |
| S3 banquet food poisoning | response_time_mean | 19 | 56.543 | 59.445 | -2.902 | -5.379 | -0.656 | 0.051 | A |
| S3 banquet food poisoning | time_critical_response_mean | 16 | 23.844 | 29.271 | -5.427 | -12.543 | 2.355 | 0.046 | A |
| S3 banquet food poisoning | ambulance_utilisation | 19 | 0.898 | 0.903 | -0.005 | -0.016 | 0.007 | 0.515 |  |
| S5 two major incidents at once | served_rate | 19 | 0.602 | 0.612 | -0.010 | -0.047 | 0.026 | 0.777 | B |
| S5 two major incidents at once | red_in_window_rate | 19 | 0.270 | 0.187 | 0.083 | 0.021 | 0.144 | 0.025 | A |
| S5 two major incidents at once | red_initial_in_window_rate | 19 | 0.353 | 0.191 | 0.162 | 0.080 | 0.238 | 0.006 | A |
| S5 two major incidents at once | unserved_critical_incidents | 19 | 6.684 | 8.158 | -1.474 | -2.211 | -0.737 | 0.003 | A |
| S5 two major incidents at once | capability_match_rate | 19 | 0.738 | 0.842 | -0.104 | -0.122 | -0.085 | 0.000 | B |
| S5 two major incidents at once | capability_match_rate_ry | 19 | 0.731 | 0.866 | -0.135 | -0.165 | -0.104 | 0.000 | B |
| S5 two major incidents at once | response_time_mean | 19 | 109.516 | 151.466 | -41.949 | -49.195 | -34.805 | 0.000 | A |
| S5 two major incidents at once | time_critical_response_mean | 19 | 47.680 | 81.386 | -33.706 | -53.444 | -15.157 | 0.003 | A |
| S5 two major incidents at once | ambulance_utilisation | 19 | 0.934 | 0.940 | -0.006 | -0.019 | 0.006 | 0.332 |  |

### Paired difference: MA-NoNeg − B1

Positive `diff_mean` means A is higher. 95 % CI by bootstrap over (scenario, seed) pairs; Wilcoxon signed-rank p-value (n is small, so treat it as indicative).

| group | metric | n | MA-NoNeg_mean | B1_mean | diff_mean | ci95_low | ci95_high | wilcoxon_p | better |
|---|---|---|---|---|---|---|---|---|---|
| all | served_rate | 57 | 0.717 | 0.775 | -0.058 | -0.080 | -0.037 | 0.000 | B |
| all | red_in_window_rate | 57 | 0.547 | 0.465 | 0.082 | 0.044 | 0.121 | 0.000 | A |
| all | red_initial_in_window_rate | 57 | 0.592 | 0.465 | 0.127 | 0.080 | 0.174 | 0.000 | A |
| all | unserved_critical_incidents | 57 | 3.561 | 4.632 | -1.070 | -1.491 | -0.684 | 0.000 | A |
| all | capability_match_rate | 57 | 0.721 | 0.826 | -0.105 | -0.126 | -0.084 | 0.000 | B |
| all | capability_match_rate_ry | 57 | 0.746 | 0.873 | -0.127 | -0.151 | -0.103 | 0.000 | B |
| all | response_time_mean | 57 | 64.739 | 82.978 | -18.239 | -24.315 | -12.724 | 0.000 | A |
| all | time_critical_response_mean | 54 | 30.037 | 48.300 | -18.263 | -26.185 | -11.165 | 0.000 | A |
| all | ambulance_utilisation | 57 | 0.896 | 0.902 | -0.006 | -0.014 | 0.002 | 0.291 |  |
| S1 freeway pileup | served_rate | 19 | 0.645 | 0.770 | -0.125 | -0.161 | -0.086 | 0.000 | B |
| S1 freeway pileup | red_in_window_rate | 19 | 0.570 | 0.419 | 0.151 | 0.067 | 0.235 | 0.005 | A |
| S1 freeway pileup | red_initial_in_window_rate | 19 | 0.563 | 0.422 | 0.142 | 0.053 | 0.229 | 0.005 | A |
| S1 freeway pileup | unserved_critical_incidents | 19 | 2.789 | 4.000 | -1.211 | -1.895 | -0.526 | 0.005 | A |
| S1 freeway pileup | capability_match_rate | 19 | 0.524 | 0.712 | -0.188 | -0.219 | -0.155 | 0.000 | B |
| S1 freeway pileup | capability_match_rate_ry | 19 | 0.608 | 0.812 | -0.203 | -0.240 | -0.161 | 0.000 | B |
| S1 freeway pileup | response_time_mean | 19 | 32.066 | 38.022 | -5.955 | -7.960 | -4.227 | 0.000 | A |
| S1 freeway pileup | time_critical_response_mean | 19 | 21.886 | 31.238 | -9.352 | -11.904 | -6.892 | 0.000 | A |
| S1 freeway pileup | ambulance_utilisation | 19 | 0.847 | 0.862 | -0.015 | -0.035 | 0.005 | 0.169 |  |
| S3 banquet food poisoning | served_rate | 19 | 0.911 | 0.942 | -0.031 | -0.046 | -0.016 | 0.004 | B |
| S3 banquet food poisoning | red_in_window_rate | 19 | 0.788 | 0.789 | -0.001 | -0.044 | 0.044 | 0.937 | B |
| S3 banquet food poisoning | red_initial_in_window_rate | 19 | 0.810 | 0.782 | 0.029 | -0.025 | 0.082 | 0.397 | A |
| S3 banquet food poisoning | unserved_critical_incidents | 19 | 1.789 | 1.737 | 0.053 | -0.263 | 0.368 | 0.739 | B |
| S3 banquet food poisoning | capability_match_rate | 19 | 0.891 | 0.924 | -0.033 | -0.051 | -0.013 | 0.006 | B |
| S3 banquet food poisoning | capability_match_rate_ry | 19 | 0.881 | 0.942 | -0.060 | -0.091 | -0.029 | 0.004 | B |
| S3 banquet food poisoning | response_time_mean | 19 | 54.212 | 59.445 | -5.233 | -7.326 | -3.246 | 0.001 | A |
| S3 banquet food poisoning | time_critical_response_mean | 16 | 21.624 | 29.271 | -7.647 | -13.711 | -1.250 | 0.019 | A |
| S3 banquet food poisoning | ambulance_utilisation | 19 | 0.905 | 0.903 | 0.002 | -0.007 | 0.011 | 0.679 |  |
| S5 two major incidents at once | served_rate | 19 | 0.594 | 0.612 | -0.018 | -0.049 | 0.011 | 0.271 | B |
| S5 two major incidents at once | red_in_window_rate | 19 | 0.283 | 0.187 | 0.096 | 0.052 | 0.143 | 0.002 | A |
| S5 two major incidents at once | red_initial_in_window_rate | 19 | 0.403 | 0.191 | 0.212 | 0.143 | 0.284 | 0.000 | A |
| S5 two major incidents at once | unserved_critical_incidents | 19 | 6.105 | 8.158 | -2.053 | -2.737 | -1.316 | 0.001 | A |
| S5 two major incidents at once | capability_match_rate | 19 | 0.748 | 0.842 | -0.094 | -0.109 | -0.079 | 0.000 | B |
| S5 two major incidents at once | capability_match_rate_ry | 19 | 0.747 | 0.866 | -0.119 | -0.141 | -0.094 | 0.000 | B |
| S5 two major incidents at once | response_time_mean | 19 | 107.938 | 151.466 | -43.527 | -54.321 | -33.369 | 0.000 | A |
| S5 two major incidents at once | time_critical_response_mean | 19 | 45.272 | 81.386 | -36.114 | -55.027 | -17.623 | 0.002 | A |
| S5 two major incidents at once | ambulance_utilisation | 19 | 0.936 | 0.940 | -0.004 | -0.013 | 0.005 | 0.418 |  |

### LLM usage per run (mean)

| policy | llm_calls | llm_failures | fallbacks | partial_fills | fallback_rate | tokens_in | tokens_out | agent_escalations | mean_rounds | rule_retries | rule_violations_kept | accept_mismatch | redirects | unit_negotiations | unit_mean_rounds | neutral_loads | messages | wall_seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| MA | 116.474 | 0.000 | 0.000 | 0.070 | 0.000 | 108818.316 | 11741.526 | 14.211 | 1.086 | 5.614 | 1.439 | 0.000 | 1.719 | 2.561 | 0.772 | 11.877 | 162.316 | 879.933 |
| MA-NoNeg | 102.351 | 0.000 | 0.000 | 0.035 | 0.000 | 93260.649 | 9615.930 | 0.000 | 1.000 | 1.895 | 0.772 | 0.000 | 1.456 | 0.000 | 0.000 | 12.421 | 144.860 | 891.856 |

### Role-rule checks

An agent that breaks a rule of its own prompt is told which rule and answers once more; the second answer is used either way. `fixed_by_retry` = share of violations the second answer corrected.

| policy | agent | violations | fixed_by_retry |
|---|---|---|---|
| MA | Dispatch | 225 | 0.853 |
| MA | HospitalCoordination | 59 | 0.712 |
| MA | IncidentAssessment | 27 | 0.333 |
| MA | ResourceAllocation | 31 | 0.387 |
| MA-NoNeg | Dispatch | 83 | 0.458 |
| MA-NoNeg | HospitalCoordination | 41 | 0.878 |

### Transport decisions vs references

`changed_by_negotiation` = final destination differs from Dispatch's first proposal.

| policy | decisions | same_as_rule | same_as_nearest | changed_by_negotiation |
|---|---|---|---|---|
| MA | 693 | 0.812 | 0.840 | 0.045 |
| MA-NoNeg | 721 | 0.845 | 0.875 | 0.001 |
