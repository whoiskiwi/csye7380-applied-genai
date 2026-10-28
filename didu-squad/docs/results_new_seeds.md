# Results (mvp_v3_new_seeds)

3 scenarios × 5 seeds; every method runs on the same generated instances. MA and MA-NoNeg use the same local model and prompts; the only difference is negotiation.

## Mean per scenario

**Served in window (share)**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 0.526 | 0.832 | 0.779 | 0.768 |
| S3 banquet food poisoning | 0.806 | 0.913 | 0.869 | 0.875 |
| S5 two major incidents at once | 0.553 | 0.663 | 0.658 | 0.647 |

**Red patients in window (share)**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 0.359 | 0.434 | 0.380 | 0.319 |
| S3 banquet food poisoning | 0.517 | 0.690 | 0.583 | 0.550 |
| S5 two major incidents at once | 0.120 | 0.180 | 0.218 | 0.215 |

**Unserved critical incidents**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 3.000 | 2.600 | 3.400 | 3.800 |
| S3 banquet food poisoning | 3.600 | 2.600 | 4.000 | 4.000 |
| S5 two major incidents at once | 7.200 | 7.200 | 6.000 | 5.600 |

**Capability match (share)**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 0.453 | 0.737 | 0.874 | 0.884 |
| S3 banquet food poisoning | 0.812 | 0.900 | 0.938 | 0.925 |
| S5 two major incidents at once | 0.768 | 0.784 | 0.942 | 0.921 |

**Mean response time (min)**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 32.734 | 42.148 | 48.366 | 44.832 |
| S3 banquet food poisoning | 56.356 | 55.922 | 71.002 | 59.616 |
| S5 two major incidents at once | 167.432 | 162.050 | 143.668 | 144.932 |

**Cardiac arrest / stroke response (min)**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 35.126 | 36.366 | 50.416 | 42.274 |
| S3 banquet food poisoning | 52.790 | 33.625 | 56.250 | 42.460 |
| S5 two major incidents at once | 186.184 | 78.584 | 72.716 | 54.150 |

**Ambulance utilisation**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 0.887 | 0.860 | 0.841 | 0.837 |
| S3 banquet food poisoning | 0.911 | 0.923 | 0.900 | 0.889 |
| S5 two major incidents at once | 0.916 | 0.939 | 0.916 | 0.923 |

## Paired difference: MA − MA-NoNeg

Positive `diff_mean` means A is higher. 95 % CI by bootstrap over (scenario, seed) pairs; Wilcoxon signed-rank p-value (n is small, so treat it as indicative).

| group | metric | n | MA_mean | MA-NoNeg_mean | diff_mean | ci95_low | ci95_high | wilcoxon_p | better |
|---|---|---|---|---|---|---|---|---|---|
| all | served_rate | 15 | 0.764 | 0.769 | -0.005 | -0.025 | 0.014 | 0.575 | B |
| all | red_in_window_rate | 15 | 0.361 | 0.394 | -0.033 | -0.099 | 0.035 | 0.346 | B |
| all | unserved_critical_incidents | 15 | 4.467 | 4.467 | 0.000 | -0.533 | 0.533 | 0.951 | = |
| all | capability_match_rate | 15 | 0.910 | 0.918 | -0.008 | -0.052 | 0.034 | 0.833 | B |
| all | response_time_mean | 15 | 83.127 | 87.679 | -4.552 | -8.755 | -0.160 | 0.053 | A |
| all | time_critical_response_mean | 14 | 46.569 | 60.047 | -13.479 | -21.298 | -7.083 | 0.004 | A |
| all | ambulance_utilisation | 15 | 0.883 | 0.886 | -0.003 | -0.032 | 0.023 | 0.804 |  |
| S1 freeway pileup | served_rate | 5 | 0.768 | 0.779 | -0.011 | -0.042 | 0.021 | 1.000 | B |
| S1 freeway pileup | red_in_window_rate | 5 | 0.319 | 0.380 | -0.061 | -0.184 | 0.086 | 0.625 | B |
| S1 freeway pileup | unserved_critical_incidents | 5 | 3.800 | 3.400 | 0.400 | -0.400 | 1.400 | 0.750 | B |
| S1 freeway pileup | capability_match_rate | 5 | 0.884 | 0.874 | 0.011 | -0.116 | 0.105 | 0.812 | A |
| S1 freeway pileup | response_time_mean | 5 | 44.832 | 48.366 | -3.534 | -6.334 | -0.100 | 0.188 | A |
| S1 freeway pileup | time_critical_response_mean | 5 | 42.274 | 50.416 | -8.142 | -18.196 | 0.170 | 0.438 | A |
| S1 freeway pileup | ambulance_utilisation | 5 | 0.837 | 0.841 | -0.004 | -0.075 | 0.051 | 1.000 |  |
| S3 banquet food poisoning | served_rate | 5 | 0.875 | 0.869 | 0.006 | -0.031 | 0.037 | 1.000 | A |
| S3 banquet food poisoning | red_in_window_rate | 5 | 0.550 | 0.583 | -0.034 | -0.161 | 0.105 | 0.812 | B |
| S3 banquet food poisoning | unserved_critical_incidents | 5 | 4.000 | 4.000 | 0.000 | -1.200 | 1.200 | 1.000 | = |
| S3 banquet food poisoning | capability_match_rate | 5 | 0.925 | 0.938 | -0.013 | -0.044 | 0.012 | 0.500 | B |
| S3 banquet food poisoning | response_time_mean | 5 | 59.616 | 71.002 | -11.386 | -16.538 | -6.234 | 0.062 | A |
| S3 banquet food poisoning | time_critical_response_mean | 4 | 42.460 | 56.250 | -13.790 | -17.875 | -9.165 |  | A |
| S3 banquet food poisoning | ambulance_utilisation | 5 | 0.889 | 0.900 | -0.011 | -0.052 | 0.030 | 0.812 |  |
| S5 two major incidents at once | served_rate | 5 | 0.647 | 0.658 | -0.011 | -0.047 | 0.016 | 1.000 | B |
| S5 two major incidents at once | red_in_window_rate | 5 | 0.215 | 0.218 | -0.003 | -0.051 | 0.035 | 1.000 | B |
| S5 two major incidents at once | unserved_critical_incidents | 5 | 5.600 | 6.000 | -0.400 | -0.800 | 0.000 | 0.500 | A |
| S5 two major incidents at once | capability_match_rate | 5 | 0.921 | 0.942 | -0.021 | -0.074 | 0.032 | 0.625 | B |
| S5 two major incidents at once | response_time_mean | 5 | 144.932 | 143.668 | 1.264 | -6.500 | 9.028 | 0.812 | B |
| S5 two major incidents at once | time_critical_response_mean | 5 | 54.150 | 72.716 | -18.566 | -36.566 | -5.066 | 0.125 | A |
| S5 two major incidents at once | ambulance_utilisation | 5 | 0.923 | 0.916 | 0.007 | -0.015 | 0.021 | 0.625 |  |

## Paired difference: MA − B1

Positive `diff_mean` means A is higher. 95 % CI by bootstrap over (scenario, seed) pairs; Wilcoxon signed-rank p-value (n is small, so treat it as indicative).

| group | metric | n | MA_mean | B1_mean | diff_mean | ci95_low | ci95_high | wilcoxon_p | better |
|---|---|---|---|---|---|---|---|---|---|
| all | served_rate | 15 | 0.764 | 0.802 | -0.039 | -0.063 | -0.011 | 0.034 | B |
| all | red_in_window_rate | 15 | 0.361 | 0.435 | -0.073 | -0.147 | 0.000 | 0.120 | B |
| all | unserved_critical_incidents | 15 | 4.467 | 4.133 | 0.333 | -0.600 | 1.200 | 0.410 | B |
| all | capability_match_rate | 15 | 0.910 | 0.807 | 0.103 | 0.064 | 0.143 | 0.002 | A |
| all | response_time_mean | 15 | 83.127 | 86.707 | -3.580 | -17.494 | 10.455 | 0.934 | A |
| all | time_critical_response_mean | 14 | 46.569 | 50.661 | -4.092 | -18.569 | 8.599 | 0.626 | A |
| all | ambulance_utilisation | 15 | 0.883 | 0.907 | -0.024 | -0.053 | 0.005 | 0.073 |  |
| S1 freeway pileup | served_rate | 5 | 0.768 | 0.832 | -0.063 | -0.095 | -0.032 | 0.125 | B |
| S1 freeway pileup | red_in_window_rate | 5 | 0.319 | 0.434 | -0.115 | -0.255 | 0.043 | 0.312 | B |
| S1 freeway pileup | unserved_critical_incidents | 5 | 3.800 | 2.600 | 1.200 | 0.600 | 1.800 | 0.125 | B |
| S1 freeway pileup | capability_match_rate | 5 | 0.884 | 0.737 | 0.147 | 0.095 | 0.200 | 0.062 | A |
| S1 freeway pileup | response_time_mean | 5 | 44.832 | 42.148 | 2.684 | -1.216 | 6.584 | 0.312 | B |
| S1 freeway pileup | time_critical_response_mean | 5 | 42.274 | 36.366 | 5.908 | -3.432 | 11.780 | 0.438 | B |
| S1 freeway pileup | ambulance_utilisation | 5 | 0.837 | 0.860 | -0.023 | -0.104 | 0.059 | 0.625 |  |
| S3 banquet food poisoning | served_rate | 5 | 0.875 | 0.913 | -0.038 | -0.056 | -0.019 | 0.125 | B |
| S3 banquet food poisoning | red_in_window_rate | 5 | 0.550 | 0.690 | -0.140 | -0.223 | -0.040 | 0.125 | B |
| S3 banquet food poisoning | unserved_critical_incidents | 5 | 4.000 | 2.600 | 1.400 | 0.600 | 2.000 | 0.125 | B |
| S3 banquet food poisoning | capability_match_rate | 5 | 0.925 | 0.900 | 0.025 | 0.000 | 0.050 | 0.500 | A |
| S3 banquet food poisoning | response_time_mean | 5 | 59.616 | 55.922 | 3.694 | -4.706 | 12.094 | 0.625 | B |
| S3 banquet food poisoning | time_critical_response_mean | 4 | 42.460 | 33.625 | 8.835 | -7.625 | 21.710 |  | B |
| S3 banquet food poisoning | ambulance_utilisation | 5 | 0.889 | 0.923 | -0.035 | -0.065 | -0.010 | 0.125 |  |
| S5 two major incidents at once | served_rate | 5 | 0.647 | 0.663 | -0.016 | -0.074 | 0.047 | 0.875 | B |
| S5 two major incidents at once | red_in_window_rate | 5 | 0.215 | 0.180 | 0.035 | -0.049 | 0.100 | 0.438 | A |
| S5 two major incidents at once | unserved_critical_incidents | 5 | 5.600 | 7.200 | -1.600 | -3.000 | -0.200 | 0.188 | A |
| S5 two major incidents at once | capability_match_rate | 5 | 0.921 | 0.784 | 0.137 | 0.074 | 0.195 | 0.062 | A |
| S5 two major incidents at once | response_time_mean | 5 | 144.932 | 162.050 | -17.118 | -51.116 | 22.828 | 0.438 | A |
| S5 two major incidents at once | time_critical_response_mean | 5 | 54.150 | 78.584 | -24.434 | -49.000 | 2.300 | 0.188 | A |
| S5 two major incidents at once | ambulance_utilisation | 5 | 0.923 | 0.939 | -0.016 | -0.032 | 0.002 | 0.188 |  |

## Paired difference: MA-NoNeg − B1

Positive `diff_mean` means A is higher. 95 % CI by bootstrap over (scenario, seed) pairs; Wilcoxon signed-rank p-value (n is small, so treat it as indicative).

| group | metric | n | MA-NoNeg_mean | B1_mean | diff_mean | ci95_low | ci95_high | wilcoxon_p | better |
|---|---|---|---|---|---|---|---|---|---|
| all | served_rate | 15 | 0.769 | 0.802 | -0.034 | -0.060 | -0.006 | 0.064 | B |
| all | red_in_window_rate | 15 | 0.394 | 0.435 | -0.041 | -0.132 | 0.050 | 0.510 | B |
| all | unserved_critical_incidents | 15 | 4.467 | 4.133 | 0.333 | -0.600 | 1.333 | 0.580 | B |
| all | capability_match_rate | 15 | 0.918 | 0.807 | 0.111 | 0.070 | 0.152 | 0.002 | A |
| all | response_time_mean | 15 | 87.679 | 86.707 | 0.972 | -14.463 | 14.583 | 0.229 | B |
| all | time_critical_response_mean | 14 | 60.047 | 50.661 | 9.386 | -2.602 | 20.357 | 0.096 | B |
| all | ambulance_utilisation | 15 | 0.886 | 0.907 | -0.022 | -0.039 | -0.007 | 0.018 |  |
| S1 freeway pileup | served_rate | 5 | 0.779 | 0.832 | -0.053 | -0.084 | -0.021 | 0.125 | B |
| S1 freeway pileup | red_in_window_rate | 5 | 0.380 | 0.434 | -0.054 | -0.147 | 0.082 | 0.625 | B |
| S1 freeway pileup | unserved_critical_incidents | 5 | 3.400 | 2.600 | 0.800 | -0.200 | 1.600 | 0.312 | B |
| S1 freeway pileup | capability_match_rate | 5 | 0.874 | 0.737 | 0.137 | 0.063 | 0.221 | 0.125 | A |
| S1 freeway pileup | response_time_mean | 5 | 48.366 | 42.148 | 6.218 | 1.650 | 11.080 | 0.125 | B |
| S1 freeway pileup | time_critical_response_mean | 5 | 50.416 | 36.366 | 14.050 | 6.850 | 23.600 | 0.062 | B |
| S1 freeway pileup | ambulance_utilisation | 5 | 0.841 | 0.860 | -0.018 | -0.067 | 0.014 | 1.000 |  |
| S3 banquet food poisoning | served_rate | 5 | 0.869 | 0.913 | -0.044 | -0.094 | 0.012 | 0.312 | B |
| S3 banquet food poisoning | red_in_window_rate | 5 | 0.583 | 0.690 | -0.107 | -0.310 | 0.097 | 0.375 | B |
| S3 banquet food poisoning | unserved_critical_incidents | 5 | 4.000 | 2.600 | 1.400 | -0.400 | 3.000 | 0.312 | B |
| S3 banquet food poisoning | capability_match_rate | 5 | 0.938 | 0.900 | 0.037 | 0.006 | 0.069 | 0.250 | A |
| S3 banquet food poisoning | response_time_mean | 5 | 71.002 | 55.922 | 15.080 | 8.788 | 20.786 | 0.062 | B |
| S3 banquet food poisoning | time_critical_response_mean | 4 | 56.250 | 33.625 | 22.625 | 10.915 | 30.330 |  | B |
| S3 banquet food poisoning | ambulance_utilisation | 5 | 0.900 | 0.923 | -0.024 | -0.040 | -0.007 | 0.125 |  |
| S5 two major incidents at once | served_rate | 5 | 0.658 | 0.663 | -0.005 | -0.037 | 0.037 | 0.750 | B |
| S5 two major incidents at once | red_in_window_rate | 5 | 0.218 | 0.180 | 0.038 | -0.049 | 0.106 | 0.438 | A |
| S5 two major incidents at once | unserved_critical_incidents | 5 | 6.000 | 7.200 | -1.200 | -2.200 | 0.000 | 0.250 | A |
| S5 two major incidents at once | capability_match_rate | 5 | 0.942 | 0.784 | 0.158 | 0.126 | 0.189 | 0.062 | A |
| S5 two major incidents at once | response_time_mean | 5 | 143.668 | 162.050 | -18.382 | -53.596 | 17.216 | 0.438 | A |
| S5 two major incidents at once | time_critical_response_mean | 5 | 72.716 | 78.584 | -5.868 | -28.236 | 20.100 | 0.812 | A |
| S5 two major incidents at once | ambulance_utilisation | 5 | 0.916 | 0.939 | -0.023 | -0.036 | -0.009 | 0.062 |  |

## LLM usage per run (mean)

| policy | llm_calls | llm_failures | fallbacks | partial_fills | fallback_rate | tokens_in | tokens_out | agent_escalations | mean_rounds | rule_retries | rule_violations_kept | accept_mismatch | redirects | messages | wall_seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| MA | 190.867 | 1.000 | 1.000 | 3.667 | 0.004 | 146653.867 | 20978.267 | 6.333 | 1.125 | 38.200 | 21.400 | 4.733 | 0.333 | 216.000 | 280.320 |
| MA-NoNeg | 155.667 | 0.600 | 0.600 | 3.067 | 0.004 | 119294.533 | 17753.400 | 0.000 | 1.000 | 28.067 | 18.267 | 3.200 | 0.000 | 180.267 | 284.407 |

## Role-rule checks

An agent that breaks a rule of its own prompt is told which rule and answers once more; the second answer is used either way. `fixed_by_retry` = share of violations the second answer corrected.

| policy | agent | violations | fixed_by_retry |
|---|---|---|---|
| MA | Dispatch | 318 | 0.258 |
| MA | HospitalCoordination | 236 | 0.674 |
| MA | ResourceAllocation | 16 | 0.688 |
| MA-NoNeg | Dispatch | 223 | 0.027 |
| MA-NoNeg | HospitalCoordination | 197 | 0.731 |

## Transport decisions vs references

`changed_by_negotiation` = final destination differs from Dispatch's first proposal.

| policy | decisions | same_as_rule | same_as_nearest | changed_by_negotiation |
|---|---|---|---|---|
| MA | 350 | 0.723 | 0.623 | 0.334 |
| MA-NoNeg | 349 | 0.593 | 0.496 | 0.123 |
