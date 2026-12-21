# 3. Problem Formalization

## 3.1 Agent-environment interaction

At each decision step:
1. The agent receives the current state `s_t`.
2. It selects an action `a_t`.
3. The environment applies the movement and conveyor rules.
4. The environment returns the next state `s_(t+1)`, reward `r_(t+1)`, and episode-ending flags.
5. The agent updates its estimate and selects the next action.

The agent does not directly command the conveyor. It selects a cardinal movement; the environment applies any automatic transfer as part of the transition.

## 3.2 MDP definition

The task is represented as a Markov Decision Process:

`M = (S, A, P, R, gamma)`

- `S`: set of valid environment states.
- `A`: four cardinal movement actions.
- `P(s' | s, a)`: transition model.
- `R(s, a, s')`: reward rule.
- `gamma`: discount factor.

The environment is intended to be deterministic: for a fixed state and action, the next state and reward should be fixed. Confirm this against the assignment.

## 3.3 State representation

Proposed state:

` s = (row, column, cooldown) `

where:
- `row` and `column` identify the robot's grid cell;
- `cooldown ∈ {0, 1, 2}` in the baseline configuration.

The cooldown must be part of the state because identical physical positions with different cooldown values can have different transition outcomes. Omitting it would merge situations with different future dynamics and violate the Markov representation.

The episode step count is not automatically part of the state. If the 50-step limit is only an external time-limit truncation, it can remain episode bookkeeping. If the remaining time changes the optimal action or is part of the task's terminal rules, augment the state with remaining steps. This must be decided from the assignment's exact semantics.

## 3.4 Action space

Use stable action identifiers:

| ID | Action | Delta |
|---:|---|---|
| 0 | North | (-1, 0) |
| 1 | South | (+1, 0) |
| 2 | East | (0, +1) |
| 3 | West | (0, -1) |

The final action encoding should be kept consistent across environment, Q-table, tests, plots and report.

## 3.5 Conveyor transition semantics — proposed interpretation

The working interpretation discussed so far is:

- If the robot enters `A` while cooldown is `0`, it is immediately transferred to `B`; the cooldown is reloaded to the configured value (`2` baseline or `1` variant).
- If the robot makes a non-transfer step while cooldown is positive, the cooldown decreases by one.
- If cooldown is already `0` and a non-transfer step occurs, it remains `0`.
- A transfer is automatic and does not require a second agent action.

Important unresolved ordering question: when a movement enters `A` with cooldown `1`, does the environment first test availability (so no transfer, then cooldown becomes `0`), or decrement first (so the transfer triggers immediately)? Prior discussion adopted the first interpretation, but the workbook must be checked before implementation.

## 3.6 Reward and objective

The student's recollection is that each non-goal movement incurs `-1`. Under that rule, shorter successful paths accumulate a smaller negative return and are preferred, all else equal.

The exact reward for reaching the depot and any penalties for blocked actions must be transcribed from the assignment. The return for an episode is:

`G = sum_t gamma^t * r_(t+1)`

The agent seeks to maximize expected return, not to minimize steps directly. The reward design makes these objectives align if every extra step incurs a negative cost and terminal reward does not introduce a conflicting incentive.

## 3.7 Q-learning

For a non-terminal transition:

`Q(s,a) ← Q(s,a) + alpha [r + gamma max_a' Q(s',a') - Q(s,a)]`

For a true terminal transition, do not bootstrap from a next-state Q-value:

`Q(s,a) ← Q(s,a) + alpha [r - Q(s,a)]`

A time-limit truncation ends the current episode loop, but is conceptually different from reaching a terminal state. Whether bootstrapping is retained on truncation must follow the chosen Gymnasium semantics and assignment instructions.

## 3.8 Policy

The behaviour policy during training is epsilon-greedy:
- with probability `epsilon`, select a random valid action;
- otherwise select an action with maximal Q-value;
- break ties randomly among all maximal actions.

For evaluation, use a greedy policy (`epsilon = 0`) with random tie-breaking if multiple actions remain tied.
