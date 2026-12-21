# 8. Report and Oral Defense

## 8.1 Suggested report structure

1. **Introduction** — practical abstraction and project objective.
2. **Problem definition** — grid, conveyor, cooldown and constraints.
3. **MDP formulation** — states, actions, transitions, rewards and episode endings.
4. **Method** — Q-learning, epsilon-greedy and hyperparameters.
5. **Implementation** — architecture, environment API and tests.
6. **Experimental protocol** — variants, seeds, baseline and metrics.
7. **Results** — tables, plots and learned trajectories.
8. **Discussion** — interpretation, unexpected behaviour and failure analysis.
9. **Limitations** — simplified deterministic grid, small state space, map dependence.
10. **Conclusion and future work** — what was learned and what could be extended.

## 8.2 Questions the student should be able to answer

- Why is the cooldown part of the state?
- What would go wrong if the state contained only the robot's position?
- Why is the transfer an environment transition rather than a fifth agent action?
- What is the difference between a policy and a learning algorithm?
- What does each Q-table entry estimate?
- Why does Q-learning use the maximum next-state Q-value?
- What is the difference between exploration and exploitation?
- Why compare fixed and decaying epsilon?
- Why use multiple seeds?
- Why evaluate with epsilon zero?
- Why distinguish termination from truncation?
- How can a transfer be beneficial in one state and harmful in another?
- What evidence supports the conclusion that one agent is better?
- What are the limitations of the model?

## 8.3 Demonstration plan

The final demonstration should include:
- the configured grid and legend;
- one hand-traced episode;
- one transfer with cooldown zero;
- one attempted entry into `A` while cooldown is positive;
- one manually calculated Q update;
- a learned greedy trajectory;
- a compact comparison of agents and conveyor variants.
