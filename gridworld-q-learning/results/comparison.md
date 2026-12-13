# GridWorld Q-learning comparison

| Training episodes | Last-100 training return (mean ± SD) | Eval success | Eval return (mean ± SD across seeds) | Steps to goal, successful only | Optimal route rate |
|---:|---:|---:|---:|---:|---:|
| 500 | +0.81 ± 0.32 | 100.0% | +3.00 ± 0.00 | 8.00 | 100.0% |
| 1,000 | +2.13 ± 0.14 | 100.0% | +3.00 ± 0.00 | 8.00 | 100.0% |
| 2,000 | +2.00 ± 0.27 | 100.0% | +3.00 ± 0.00 | 8.00 | 100.0% |
| Random baseline | — | 24.0% | -111.51 | 32.46 | 0.0% |

**Observed performance.** All three training budgets learned an optimal 8-step route from (0, 0) to (4, 4) for every tested training seed. Greedy evaluation success was 100%, with return +3 and no collisions. Thus 500 episodes were already sufficient in this experiment; 1,000 and 2,000 episodes did not improve the final start-to-goal evaluation score.

**Learning behavior.** The five-seed mean return over the final 100 training episodes was
+0.81,
+2.13, and
+2.00 for 500, 1,000, and 2,000 training episodes,
respectively. Early exploration causes boundary/obstacle penalties and timeouts; later the policy
uses learned Q-values more often. Training returns fluctuate because ε-greedy exploration remains
active. The final ε values are 0.082,
0.050, and 0.050, respectively.
Longer training does not guarantee a higher return in every individual episode or 100-episode window.

**Baseline.** Random actions reached the goal in 24.0% of 100 trials,
with mean return -111.51; their mean successful route length was
32.46 steps. Its failed trials still count in the success
rate and average return, and are excluded only from the successful-route length.

**Why the benchmark is optimal.** Any route from (0, 0) to (4, 4) requires at least eight cardinal
moves. BFS verifies an obstacle-free eight-move route. Its return is seven ordinary moves at -1
and one goal move at +10, totaling +3. Any collision or extra movement reduces that return.

**Limits of the comparison.** Five training seeds help reveal exploration variability, but are a
small sample. The 100 evaluation episodes per trained model repeat a deterministic route; they are
not 100 independent tests of generalization. These results apply to this fixed obstacle layout and
start/goal. Other obstacle placements, randomized starts, or stochastic actions would require new
experiments. Longer training may refine actions away from the evaluated route without changing
start-to-goal performance. The three training budgets share prefixes for each seed, so their
learning curves are intentionally paired.

**Connection to last week.** The environment, states, actions, and rewards have changed, while the
Gymnasium interaction loop, ε-greedy policy, Q-table update, and separation of training from
evaluation follow the same principles as the Blackjack agent.
