# 4. Environment Specification

## 4.1 Grid model

- Dimensions: 5 rows × 5 columns.
- Exactly three wall cells.
- Two allowed start cells.
- One conveyor entry cell `A`.
- One conveyor destination cell `B`.
- One goal/depot cell `G`.

Coordinates are deliberately not assigned in this document. They must be selected only after checking all constraints in the original assignment and validating reachability.

## 4.2 Configuration

The environment should receive a configuration object containing:
- grid dimensions;
- wall coordinates;
- allowed start coordinates;
- `A`, `B`, and `G` coordinates;
- cooldown reload value (`2` or `1`);
- maximum episode steps (reported as 50; verify);
- reward configuration.

Validate at construction time:
- every coordinate is inside the grid;
- walls are unique;
- special cells do not overlap unless explicitly allowed;
- start cells are traversable;
- `A`, `B`, and `G` are traversable;
- exactly three walls are configured;
- both starts can reach the depot under the transition rules;
- route-length constraints from the assignment are satisfied.

## 4.3 Reset contract

`reset(seed)` should:
1. initialize the random generator from the supplied seed;
2. select one of the two permitted starts according to the assignment's rule;
3. initialize cooldown to its specified initial value;
4. reset the episode step counter;
5. return the initial observation and diagnostic information.

The initial cooldown value and whether start selection is uniform are TBD until verified.

## 4.4 Step contract

`step(action)` should:
1. validate the action identifier;
2. calculate the intended adjacent cell;
3. apply the assignment's wall and boundary behaviour;
4. determine whether the movement enters `A`;
5. apply the conveyor availability and cooldown ordering;
6. update the robot's position, including automatic transfer if triggered;
7. calculate the reward;
8. increment the episode step counter;
9. set `terminated` for true task completion/failure;
10. set `truncated` when the external step limit is reached without a terminal event;
11. return observation, reward, `terminated`, `truncated`, and diagnostic info.

The exact behaviour for attempting to move into a wall or outside the grid is TBD.

## 4.5 Episode endings

- `terminated=True`: the task reached a genuine terminal state, such as reaching the depot (and any explicitly specified failure state).
- `truncated=True`: an external episode limit was reached before a terminal state.

Do not collapse these two flags into one internal concept. The Q-learning target and evaluation logic must handle them deliberately.

## 4.6 Observation

The observation must encode `(row, column, cooldown)` without ambiguity. A tuple or a stable integer encoding is acceptable. During development, prefer the tuple because it is easier to inspect.

If Gymnasium is used, define an observation space and action space that accurately describe the observations and actions. If the assignment expects a custom environment, retain a simple interface compatible with Gymnasium's `reset` and `step` conventions.

## 4.7 Diagnostics

The `info` dictionary should optionally expose interpretable transition details for tests and debugging, for example:
- previous position;
- intended position;
- whether movement was blocked;
- whether transfer triggered;
- cooldown before and after;
- selected start identifier.

Do not use diagnostic fields as hidden inputs to the agent.
