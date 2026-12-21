# 5. Learning Agent Specification

## 5.1 Algorithm

Use tabular Q-learning as required by the assignment. The state-action value table stores an estimate for each state/action pair.

Proposed conceptual dimensions:
- valid grid positions × valid cooldown values;
- four action columns.

The exact table shape depends on the chosen state encoding. Do not assume every mathematically possible position/cooldown combination is reachable or needs a separate row.

## 5.2 Hyperparameters

| Parameter | Value | Meaning |
|---|---:|---|
| alpha | 0.10 | Learning rate |
| gamma | 0.95 | Discount factor |
| episodes | 1,500 | Training episodes per run |
| fixed epsilon | 0.20 | Fixed exploration probability |
| decaying epsilon start | 1.00 | Initial exploration |
| decaying epsilon end | 0.05 | Minimum exploration |
| seeds | 11, 22, 33 | Independent reproducibility runs |

The exact decay schedule (linear, exponential, or another schedule) must be taken from the assignment. If the workbook only gives endpoints, document and justify the selected interpolation rather than implying the formula was prescribed.

## 5.3 Q-table initialization

Initialize Q-values to zero unless the assignment says otherwise.

When exploiting, if several actions share the maximum Q-value, choose randomly among the tied actions. This prevents a fixed action ordering from creating an arbitrary directional bias.

## 5.4 Epsilon-greedy policy

Training:
- fixed-epsilon agent uses `epsilon = 0.20` throughout;
- decaying-epsilon agent starts at `1.00` and decreases to `0.05` according to the documented schedule.

Evaluation:
- use `epsilon = 0` so evaluation measures the learned greedy policy rather than ongoing exploration.

## 5.5 Random baseline

The random baseline chooses among valid actions without consulting Q-values. It must use the same environment, starts, episode cap, reward rules and evaluation seeds as the learned agents wherever practical.

Document whether the baseline is evaluated once per environment variant or separately per start. Do not compare agents under different task conditions.

## 5.6 Training loop responsibilities

The training loop should:
1. create a fresh environment and Q-table for each seed/configuration;
2. reset each episode using controlled random streams;
3. choose actions with the behaviour policy;
4. call the environment transition;
5. update only the visited `(state, action)` value;
6. stop the episode on termination or truncation;
7. log episode return, length, success and epsilon;
8. save the trained Q-table and run metadata.

## 5.7 Separation of concerns

Keep these components independent:
- environment dynamics;
- state/action encoding;
- policy/action selection;
- Q-learning update;
- training orchestration;
- evaluation;
- logging and visualization.
