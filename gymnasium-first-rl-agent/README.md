# My First RL Agent with Gymnasium

Assignment: work through the Gymnasium [Basic Usage](https://gymnasium.farama.org/introduction/basic_usage/) guide and build a first reinforcement learning agent with the `gymnasium` package.

## Contents

[`gymnasium_first_rl_agent.ipynb`](gymnasium_first_rl_agent.ipynb) is saved with all outputs and plots.

1. **Part 1: Basic Usage (CartPole-v1).** Covers `make()`, `reset()`, `step()` and `render()`, action and observation spaces, wrappers, and a random agent as the baseline.
2. **Part 2: Training an Agent (Blackjack-v1).** A tabular Q-learning agent built as in [Training an Agent](https://gymnasium.farama.org/introduction/train_agent/), with learning curves, an evaluation against baselines, and a plot of the learned policy.

## Results

| Environment / agent | Result |
|---|---|
| CartPole, random agent (100 episodes) | 25.2 / 500 steps balanced on average |
| Blackjack, random agent | win 28.2%, average reward −0.393 |
| Blackjack, dealer's rule (hit < 17) | win 40.8%, average reward −0.077 |
| Blackjack, **Q-learning agent** | **win 42.7%, average reward −0.056** |

Each Blackjack policy was evaluated on the same 10,000 hands.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
jupyter notebook gymnasium_first_rl_agent.ipynb
```

All random seeds are fixed, so re-running reproduces the numbers above. Tested with Python 3.13 and gymnasium 1.4.0.

## Follow-up assignment

The next assignment, a custom 5 × 5 GridWorld solved with Q-learning, builds on this notebook and lives in [`../gridworld-q-learning/`](../gridworld-q-learning/).
