# 1. Project Charter

## 1.1 Context

The project models a robot moving in a bounded grid-world. The robot must reach a depot. A special cell `A` can trigger an automatic transfer to cell `B`, but only when a conveyor cooldown counter indicates that the transfer mechanism is available.

This small environment is useful for studying sequential decision-making under state-dependent transitions. A transfer may shorten a route in one situation and make it worse in another. The agent must learn a policy that accounts for both its location and the conveyor state.

## 1.2 Problem statement

Design, implement, test and evaluate a tabular Q-learning agent that navigates a 5 × 5 grid containing obstacles, two possible start positions, a depot and a delayed conveyor transfer mechanism.

The project includes two conveyor variants:
- Baseline: after a successful transfer, set the cooldown counter to `2`.
- Variant: after a successful transfer, set the cooldown counter to `1`.

The agent must be evaluated against a random policy and the results compared across variants and exploration strategies.

## 1.3 Why this problem has value

The educational value is not merely finding a path. It is learning a policy in an environment where:
- the same physical position can correspond to different decision situations;
- an action can trigger an automatic state transition;
- a resource has a cooldown / availability state;
- locally attractive actions can have poor long-term consequences;
- the quality of a policy must be measured over repeated, controlled experiments.

This is a deliberately simplified model of routing around a resource with limited availability. It is not a validated industrial control system and must not be presented as one.

## 1.4 Objectives

- Translate the assignment into an explicit MDP.
- Implement the environment independently of the learning algorithm.
- Verify transition rules with deterministic unit tests.
- Implement tabular Q-learning and epsilon-greedy action selection.
- Compare fixed-epsilon and decaying-epsilon training.
- Compare the two cooldown variants.
- Evaluate against a random baseline using common metrics.
- Explain the learned policy, limitations and experimental evidence.

## 1.5 Scope

### In scope
- 5 × 5 discrete grid.
- Exactly three walls, subject to confirmation against the assignment.
- Two possible start cells.
- Special cells `A`, `B`, and depot `G`.
- Four cardinal actions.
- Conveyor cooldown state.
- Q-learning table.
- Fixed and decaying epsilon schedules.
- Random baseline.
- Reproducible runs using the required seeds.
- Metrics, CSV logs, plots and written analysis.

### Out of scope unless the assignment explicitly requires it
- Physical robot or conveyor hardware.
- Real-time control or safety certification.
- Deep Q-Networks or neural policies.
- Multi-robot coordination.
- Stochastic conveyor failures.
- Generalization to arbitrary warehouse layouts.
- Claims of industrial readiness.

## 1.6 Success criteria

The project is successful when:
1. Every assignment requirement has a traceable implementation or documented reason for exclusion.
2. Environment transition tests pass, including edge cases around `A`, cooldown values and walls.
3. Q-learning runs for the required episode count and hyperparameters.
4. Runs are reproducible under the same seed and software setup.
5. The random baseline and learned policies are evaluated under the same protocol.
6. Results include per-seed values and aggregate statistics.
7. The report explains both successful behaviour and failure cases without overclaiming.
