# Results (mvp_v3)

3 scenarios × 5 seeds; every method runs on the same generated instances. MA and MA-NoNeg use the same local model and prompts; the only difference is negotiation.

## Mean per scenario

**Served in window (share)**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 0.463 | 0.768 | 0.726 | 0.821 |
| S3 banquet food poisoning | 0.838 | 0.906 | 0.875 | 0.881 |
| S5 two major incidents at once | 0.505 | 0.621 | 0.584 | 0.611 |

**Red patients in window (share)**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 0.226 | 0.384 | 0.344 | 0.516 |
| S3 banquet food poisoning | 0.577 | 0.662 | 0.534 | 0.606 |
| S5 two major incidents at once | 0.106 | 0.190 | 0.138 | 0.186 |

**Unserved critical incidents**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 4.400 | 3.600 | 3.800 | 2.600 |
| S3 banquet food poisoning | 3.200 | 3.000 | 4.000 | 3.800 |
| S5 two major incidents at once | 9.600 | 9.000 | 7.200 | 6.800 |

**Capability match (share)**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 0.421 | 0.684 | 0.842 | 0.937 |
| S3 banquet food poisoning | 0.856 | 0.931 | 0.919 | 0.944 |
| S5 two major incidents at once | 0.763 | 0.826 | 0.905 | 0.942 |

**Mean response time (min)**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 27.216 | 33.482 | 40.850 | 40.150 |
| S3 banquet food poisoning | 63.108 | 65.954 | 75.874 | 76.952 |
| S5 two major incidents at once | 176.734 | 165.400 | 122.070 | 131.998 |

**Cardiac arrest / stroke response (min)**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 27.996 | 31.444 | 38.536 | 28.590 |
| S3 banquet food poisoning | 71.366 | 47.766 | 61.134 | 65.684 |
| S5 two major incidents at once | 195.654 | 90.804 | 42.974 | 24.664 |

**Ambulance utilisation**

| scenario | B0 | B1 | MA-NoNeg | MA |
|---|---|---|---|---|
| S1 freeway pileup | 0.852 | 0.864 | 0.855 | 0.837 |
| S3 banquet food poisoning | 0.882 | 0.902 | 0.906 | 0.905 |
| S5 two major incidents at once | 0.922 | 0.934 | 0.927 | 0.925 |

## Paired difference: MA − MA-NoNeg

Positive `diff_mean` means A is higher. 95 % CI by bootstrap over (scenario, seed) pairs; Wilcoxon signed-rank p-value (n is small, so treat it as indicative).

| group | metric | n | MA_mean | MA-NoNeg_mean | diff_mean | ci95_low | ci95_high | wilcoxon_p | better |
|---|---|---|---|---|---|---|---|---|---|
| all | served_rate | 15 | 0.771 | 0.729 | 0.042 | 0.007 | 0.075 | 0.041 | A |
| all | red_in_window_rate | 15 | 0.436 | 0.339 | 0.098 | 0.044 | 0.149 | 0.006 | A |
| all | unserved_critical_incidents | 15 | 4.400 | 5.000 | -0.600 | -1.133 | 0.000 | 0.081 | A |
| all | capability_match_rate | 15 | 0.941 | 0.889 | 0.052 | 0.020 | 0.086 | 0.012 | A |
| all | response_time_mean | 15 | 83.033 | 79.598 | 3.435 | -1.107 | 8.559 | 0.389 | B |
| all | time_critical_response_mean | 15 | 39.646 | 47.548 | -7.902 | -15.736 | 0.057 | 0.074 | A |
| all | ambulance_utilisation | 15 | 0.889 | 0.896 | -0.007 | -0.026 | 0.009 | 0.761 |  |
| S1 freeway pileup | served_rate | 5 | 0.821 | 0.726 | 0.095 | 0.063 | 0.126 | 0.062 | A |
| S1 freeway pileup | red_in_window_rate | 5 | 0.516 | 0.344 | 0.172 | 0.136 | 0.215 | 0.062 | A |
| S1 freeway pileup | unserved_critical_incidents | 5 | 2.600 | 3.800 | -1.200 | -1.600 | -1.000 | 0.062 | A |
| S1 freeway pileup | capability_match_rate | 5 | 0.937 | 0.842 | 0.095 | 0.032 | 0.158 | 0.250 | A |
| S1 freeway pileup | response_time_mean | 5 | 40.150 | 40.850 | -0.700 | -3.882 | 3.100 | 0.625 | A |
| S1 freeway pileup | time_critical_response_mean | 5 | 28.590 | 38.536 | -9.946 | -14.212 | -5.680 | 0.062 | A |
| S1 freeway pileup | ambulance_utilisation | 5 | 0.837 | 0.855 | -0.018 | -0.063 | 0.018 | 0.812 |  |
| S3 banquet food poisoning | served_rate | 5 | 0.881 | 0.875 | 0.006 | -0.037 | 0.044 | 1.000 | A |
| S3 banquet food poisoning | red_in_window_rate | 5 | 0.606 | 0.534 | 0.073 | -0.026 | 0.172 | 0.312 | A |
| S3 banquet food poisoning | unserved_critical_incidents | 5 | 3.800 | 4.000 | -0.200 | -1.400 | 1.200 | 1.000 | A |
| S3 banquet food poisoning | capability_match_rate | 5 | 0.944 | 0.919 | 0.025 | -0.025 | 0.069 | 0.375 | A |
| S3 banquet food poisoning | response_time_mean | 5 | 76.952 | 75.874 | 1.078 | -7.046 | 12.844 | 0.625 | B |
| S3 banquet food poisoning | time_critical_response_mean | 5 | 65.684 | 61.134 | 4.550 | -10.700 | 16.800 | 0.812 | B |
| S3 banquet food poisoning | ambulance_utilisation | 5 | 0.905 | 0.906 | -0.001 | -0.025 | 0.021 | 1.000 |  |
| S5 two major incidents at once | served_rate | 5 | 0.611 | 0.584 | 0.026 | -0.037 | 0.089 | 0.500 | A |
| S5 two major incidents at once | red_in_window_rate | 5 | 0.186 | 0.138 | 0.048 | -0.027 | 0.114 | 0.438 | A |
| S5 two major incidents at once | unserved_critical_incidents | 5 | 6.800 | 7.200 | -0.400 | -1.200 | 0.400 | 0.750 | A |
| S5 two major incidents at once | capability_match_rate | 5 | 0.942 | 0.905 | 0.037 | -0.000 | 0.074 | 0.250 | A |
| S5 two major incidents at once | response_time_mean | 5 | 131.998 | 122.070 | 9.928 | 4.478 | 17.260 | 0.062 | B |
| S5 two major incidents at once | time_critical_response_mean | 5 | 24.664 | 42.974 | -18.310 | -30.760 | -6.670 | 0.125 | A |
| S5 two major incidents at once | ambulance_utilisation | 5 | 0.925 | 0.927 | -0.002 | -0.018 | 0.012 | 1.000 |  |

## Paired difference: MA − B1

Positive `diff_mean` means A is higher. 95 % CI by bootstrap over (scenario, seed) pairs; Wilcoxon signed-rank p-value (n is small, so treat it as indicative).

| group | metric | n | MA_mean | B1_mean | diff_mean | ci95_low | ci95_high | wilcoxon_p | better |
|---|---|---|---|---|---|---|---|---|---|
| all | served_rate | 15 | 0.771 | 0.765 | 0.006 | -0.023 | 0.034 | 0.753 | A |
| all | red_in_window_rate | 15 | 0.436 | 0.412 | 0.024 | -0.044 | 0.089 | 0.507 | A |
| all | unserved_critical_incidents | 15 | 4.400 | 5.200 | -0.800 | -1.600 | 0.000 | 0.108 | A |
| all | capability_match_rate | 15 | 0.941 | 0.814 | 0.127 | 0.074 | 0.182 | 0.003 | A |
| all | response_time_mean | 15 | 83.033 | 88.279 | -5.245 | -17.318 | 5.684 | 0.909 | A |
| all | time_critical_response_mean | 15 | 39.646 | 56.671 | -17.025 | -45.076 | 5.474 | 0.478 | A |
| all | ambulance_utilisation | 15 | 0.889 | 0.900 | -0.011 | -0.031 | 0.008 | 0.330 |  |
| S1 freeway pileup | served_rate | 5 | 0.821 | 0.768 | 0.053 | 0.021 | 0.084 | 0.125 | A |
| S1 freeway pileup | red_in_window_rate | 5 | 0.516 | 0.384 | 0.132 | 0.057 | 0.204 | 0.125 | A |
| S1 freeway pileup | unserved_critical_incidents | 5 | 2.600 | 3.600 | -1.000 | -1.600 | -0.400 | 0.125 | A |
| S1 freeway pileup | capability_match_rate | 5 | 0.937 | 0.684 | 0.253 | 0.200 | 0.295 | 0.062 | A |
| S1 freeway pileup | response_time_mean | 5 | 40.150 | 33.482 | 6.668 | 2.684 | 10.652 | 0.062 | B |
| S1 freeway pileup | time_critical_response_mean | 5 | 28.590 | 31.444 | -2.854 | -7.784 | 1.380 | 0.625 | A |
| S1 freeway pileup | ambulance_utilisation | 5 | 0.837 | 0.864 | -0.027 | -0.065 | 0.016 | 0.312 |  |
| S3 banquet food poisoning | served_rate | 5 | 0.881 | 0.906 | -0.025 | -0.056 | 0.006 | 0.375 | B |
| S3 banquet food poisoning | red_in_window_rate | 5 | 0.606 | 0.662 | -0.056 | -0.160 | 0.071 | 0.625 | B |
| S3 banquet food poisoning | unserved_critical_incidents | 5 | 3.800 | 3.000 | 0.800 | -0.200 | 1.800 | 0.375 | B |
| S3 banquet food poisoning | capability_match_rate | 5 | 0.944 | 0.931 | 0.013 | -0.019 | 0.056 | 1.000 | A |
| S3 banquet food poisoning | response_time_mean | 5 | 76.952 | 65.954 | 10.998 | 2.844 | 17.336 | 0.125 | B |
| S3 banquet food poisoning | time_critical_response_mean | 5 | 65.684 | 47.766 | 17.918 | 0.850 | 33.836 | 0.250 | B |
| S3 banquet food poisoning | ambulance_utilisation | 5 | 0.905 | 0.902 | 0.003 | -0.010 | 0.018 | 1.000 |  |
| S5 two major incidents at once | served_rate | 5 | 0.611 | 0.621 | -0.010 | -0.068 | 0.042 | 0.875 | B |
| S5 two major incidents at once | red_in_window_rate | 5 | 0.186 | 0.190 | -0.004 | -0.091 | 0.081 | 1.000 | B |
| S5 two major incidents at once | unserved_critical_incidents | 5 | 6.800 | 9.000 | -2.200 | -3.200 | -1.200 | 0.062 | A |
| S5 two major incidents at once | capability_match_rate | 5 | 0.942 | 0.826 | 0.116 | 0.084 | 0.147 | 0.062 | A |
| S5 two major incidents at once | response_time_mean | 5 | 131.998 | 165.400 | -33.402 | -46.838 | -18.452 | 0.062 | A |
| S5 two major incidents at once | time_critical_response_mean | 5 | 24.664 | 90.804 | -66.140 | -118.240 | -18.100 | 0.125 | A |
| S5 two major incidents at once | ambulance_utilisation | 5 | 0.925 | 0.934 | -0.008 | -0.040 | 0.026 | 0.812 |  |

## Paired difference: MA-NoNeg − B1

Positive `diff_mean` means A is higher. 95 % CI by bootstrap over (scenario, seed) pairs; Wilcoxon signed-rank p-value (n is small, so treat it as indicative).

| group | metric | n | MA-NoNeg_mean | B1_mean | diff_mean | ci95_low | ci95_high | wilcoxon_p | better |
|---|---|---|---|---|---|---|---|---|---|
| all | served_rate | 15 | 0.729 | 0.765 | -0.037 | -0.057 | -0.016 | 0.011 | B |
| all | red_in_window_rate | 15 | 0.339 | 0.412 | -0.073 | -0.124 | -0.029 | 0.004 | B |
| all | unserved_critical_incidents | 15 | 5.000 | 5.200 | -0.200 | -0.933 | 0.467 | 0.469 | A |
| all | capability_match_rate | 15 | 0.889 | 0.814 | 0.075 | 0.028 | 0.125 | 0.012 | A |
| all | response_time_mean | 15 | 79.598 | 88.279 | -8.681 | -23.503 | 4.876 | 0.561 | A |
| all | time_critical_response_mean | 15 | 47.548 | 56.671 | -9.123 | -32.711 | 10.359 | 0.932 | A |
| all | ambulance_utilisation | 15 | 0.896 | 0.900 | -0.004 | -0.020 | 0.012 | 0.847 |  |
| S1 freeway pileup | served_rate | 5 | 0.726 | 0.768 | -0.042 | -0.074 | -0.011 | 0.250 | B |
| S1 freeway pileup | red_in_window_rate | 5 | 0.344 | 0.384 | -0.040 | -0.120 | 0.000 | 1.000 | B |
| S1 freeway pileup | unserved_critical_incidents | 5 | 3.800 | 3.600 | 0.200 | 0.000 | 0.600 | 1.000 | B |
| S1 freeway pileup | capability_match_rate | 5 | 0.842 | 0.684 | 0.158 | 0.105 | 0.242 | 0.062 | A |
| S1 freeway pileup | response_time_mean | 5 | 40.850 | 33.482 | 7.368 | 5.134 | 9.868 | 0.062 | B |
| S1 freeway pileup | time_critical_response_mean | 5 | 38.536 | 31.444 | 7.092 | -0.658 | 12.610 | 0.125 | B |
| S1 freeway pileup | ambulance_utilisation | 5 | 0.855 | 0.864 | -0.009 | -0.041 | 0.021 | 1.000 |  |
| S3 banquet food poisoning | served_rate | 5 | 0.875 | 0.906 | -0.031 | -0.050 | -0.013 | 0.125 | B |
| S3 banquet food poisoning | red_in_window_rate | 5 | 0.534 | 0.662 | -0.129 | -0.232 | -0.058 | 0.062 | B |
| S3 banquet food poisoning | unserved_critical_incidents | 5 | 4.000 | 3.000 | 1.000 | 0.400 | 1.600 | 0.125 | B |
| S3 banquet food poisoning | capability_match_rate | 5 | 0.919 | 0.931 | -0.012 | -0.056 | 0.031 | 0.875 | B |
| S3 banquet food poisoning | response_time_mean | 5 | 75.874 | 65.954 | 9.920 | -3.508 | 22.304 | 0.312 | B |
| S3 banquet food poisoning | time_critical_response_mean | 5 | 61.134 | 47.766 | 13.368 | -7.800 | 36.768 | 0.625 | B |
| S3 banquet food poisoning | ambulance_utilisation | 5 | 0.906 | 0.902 | 0.004 | -0.017 | 0.023 | 0.812 |  |
| S5 two major incidents at once | served_rate | 5 | 0.584 | 0.621 | -0.037 | -0.079 | 0.011 | 0.312 | B |
| S5 two major incidents at once | red_in_window_rate | 5 | 0.138 | 0.190 | -0.052 | -0.122 | -0.005 | 0.125 | B |
| S5 two major incidents at once | unserved_critical_incidents | 5 | 7.200 | 9.000 | -1.800 | -2.600 | -0.800 | 0.125 | A |
| S5 two major incidents at once | capability_match_rate | 5 | 0.905 | 0.826 | 0.079 | 0.032 | 0.132 | 0.125 | A |
| S5 two major incidents at once | response_time_mean | 5 | 122.070 | 165.400 | -43.330 | -57.496 | -28.148 | 0.062 | A |
| S5 two major incidents at once | time_critical_response_mean | 5 | 42.974 | 90.804 | -47.830 | -91.510 | -4.150 | 0.312 | A |
| S5 two major incidents at once | ambulance_utilisation | 5 | 0.927 | 0.934 | -0.006 | -0.031 | 0.020 | 0.625 |  |

## LLM usage per run (mean)

| policy | llm_calls | llm_failures | fallbacks | partial_fills | fallback_rate | tokens_in | tokens_out | agent_escalations | mean_rounds | rule_retries | rule_violations_kept | accept_mismatch | redirects | messages | wall_seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| MA | 187.200 | 0.867 | 0.867 | 2.600 | 0.004 | 144046.067 | 20927.933 | 5.467 | 1.083 | 37.733 | 20.000 | 3.400 | 0.600 | 212.933 | 209.053 |
| MA-NoNeg | 157.733 | 1.133 | 1.133 | 2.533 | 0.006 | 120922.133 | 17513.667 | 0.000 | 1.000 | 28.733 | 19.133 | 3.533 | 0.000 | 179.667 | 156.600 |

## Role-rule checks

An agent that breaks a rule of its own prompt is told which rule and answers once more; the second answer is used either way. `fixed_by_retry` = share of violations the second answer corrected.

| policy | agent | violations | fixed_by_retry |
|---|---|---|---|
| MA | Dispatch | 316 | 0.259 |
| MA | HospitalCoordination | 236 | 0.771 |
| MA | ResourceAllocation | 14 | 0.357 |
| MA-NoNeg | Dispatch | 227 | 0.013 |
| MA-NoNeg | HospitalCoordination | 202 | 0.698 |

## Transport decisions vs references

`changed_by_negotiation` = final destination differs from Dispatch's first proposal.

| policy | decisions | same_as_rule | same_as_nearest | changed_by_negotiation |
|---|---|---|---|---|
| MA | 349 | 0.688 | 0.585 | 0.298 |
| MA-NoNeg | 349 | 0.625 | 0.542 | 0.175 |
