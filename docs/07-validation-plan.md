# 7. Validation and Test Plan

## 7.1 Validation philosophy

Validate the environment before training. A learning curve cannot establish that the transition logic is correct. Incorrect dynamics can still produce a stable-looking policy.

## 7.2 Configuration tests

- Grid dimensions are exactly 5 × 5.
- Exactly three unique walls exist.
- Both starts are valid traversable cells.
- `A`, `B`, and `G` are valid traversable cells.
- No forbidden coordinate overlap exists.
- Both starts can reach the depot.
- Required route-length constraints are satisfied under the assignment's definition of a step.

## 7.3 Transition unit tests

Create deterministic tests for:
1. ordinary movement to an open cell;
2. movement blocked by a wall;
3. movement beyond each grid boundary;
4. entering `A` with cooldown `0`;
5. entering `A` with cooldown `1`;
6. entering `A` with cooldown `2`;
7. moving elsewhere with cooldown `0`;
8. moving elsewhere with cooldown `1`;
9. moving elsewhere with cooldown `2`;
10. successful transfer places the robot at `B`;
11. transfer reloads the correct variant value;
12. reaching the depot ends the episode;
13. the step cap truncates rather than falsely reporting success;
14. terminal and truncation flags are not both set unless the API explicitly permits the edge case.

Expected outputs must be calculated from the final verified assignment rules, not guessed.

## 7.4 Q-learning tests

- Q-table has the expected dimensions and initialization.
- Greedy action selection returns a maximal action.
- Ties are broken among maximal actions.
- Exploration selects from the permitted action set.
- Non-terminal update uses `r + gamma * max(Q[next_state])`.
- True terminal update does not bootstrap.
- Truncation handling follows the documented time-limit convention.
- The update changes only the visited state-action entry.

## 7.5 Reproducibility tests

Run a short training twice with the same seed and configuration. Compare:
- episode logs;
- final Q-table;
- evaluation outcomes.

Then run with a different seed and verify that the random streams can produce different experience sequences.

## 7.6 Acceptance gates

**Gate A — Environment approved:** all configuration and transition tests pass.

**Gate B — Agent approved:** hand-calculated Q updates match code output.

**Gate C — Experiment approved:** all required runs complete and logs are present.

**Gate D — Report approved:** every conclusion is supported by results and limitations are stated.
