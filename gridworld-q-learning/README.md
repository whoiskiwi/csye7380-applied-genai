# GridWorld Q-learning with Gymnasium

Assignment: build an RL agent that learns to navigate a 5 × 5 grid world from a start position to a goal while avoiding obstacles, using Q-learning in Gymnasium. It builds on last week's assignment, [My First RL Agent with Gymnasium](../gymnasium-first-rl-agent/), reusing its Gymnasium loop, epsilon-greedy exploration, and tabular Q-learning.

## Contents

[`gridworld_q_learning.ipynb`](gridworld_q_learning.ipynb) is self-contained and saved with all executed outputs, plots, and conclusions.

- **Environment:** a 5 × 5 grid, start `(0, 0)`, goal `(4, 4)`, and fixed obstacles at `(1, 1)`, `(2, 2)`, `(3, 3)`. Coordinates are `(row, column)`.
- **Actions and rewards:** Up/Down/Left/Right; goal `+10`, other valid moves `-1`, obstacle/boundary attempts `-5`. Invalid moves leave the position unchanged and consume a step. The goal reward replaces the ordinary movement cost.
- **Episode end:** reaching the goal or taking 50 actions. The notebook documents this interpretation of the assignment's step limit and uses Gymnasium's `TimeLimit` wrapper.
- **Experiment:** fresh agents trained for 500, 1,000, and 2,000 episodes, each repeated with five seeds and the same hyperparameters and exploration schedule. Budget comparisons share trajectory prefixes for each seed.
- **Required plots:** cumulative reward within each episode, 100-episode moving average reward, and steps to goal over 100 greedy evaluation trials per trained agent. Layout and learned-policy plots are also included.
- **Validation:** Gymnasium API checker, 84 state/action transition checks, timeout and Q-update checks, and a breadth-first-search shortest-path benchmark used only for evaluation.

## Results

| Training episodes | Final-100 training return, mean ± SD across seeds | Evaluation success | Evaluation return | Steps to goal |
|---:|---:|---:|---:|---:|
| 500 | +0.81 ± 0.32 | 100% | +3.00 | 8 |
| 1,000 | +2.13 ± 0.14 | 100% | +3.00 | 8 |
| 2,000 | +2.00 ± 0.27 | 100% | +3.00 | 8 |

All five training seeds learned an optimal eight-step route at every budget. Thus 500 episodes were already sufficient for this layout. The optimal return is `7 × (-1) + 10 = +3`. Training retains exploration, so its rewards remain noisier than greedy evaluation. A random-action baseline reached the goal in 24% of 100 trials, with mean return -111.51.

Evaluation starts and transitions are deterministic, so each trained greedy policy repeats the same route across its 100 trials. These trials demonstrate repeatability, rather than generalization to new maps. Steps to goal exclude failed trials; success rates and mean returns include them.

See the [comparison report](results/comparison.md), [experiment settings](results/experiment.json), and [CSV comparison](results/comparison.csv). The [`results/`](results/) folder also contains all five PNG figures, complete training/evaluation histories, and Q-tables. Run with Python 3.13.1, Gymnasium 1.2.3, NumPy 2.3.1, and Matplotlib 3.10.3.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
jupyter notebook gridworld_q_learning.ipynb
```

Choose **Run All** to regenerate the experiments, inline figures, and files under `results/`. Run from this folder so exports go to the same location.

For command-line execution with saved outputs:

```bash
jupyter nbconvert --to notebook --execute --inplace gridworld_q_learning.ipynb
```

Random seeds are fixed. Exact random trajectories may vary with dependency versions; the versions used are recorded in `results/experiment.json`.
