# Conveyor RL Optimization

**Working title:** Reinforcement Learning for Delayed Conveyor Routing  
**Suggested repository:** `conveyor-rl-optimization`

A tabular reinforcement-learning study in which a grid-world robot must reach a depot while accounting for a conveyor-transfer mechanism with a cooldown counter.

> **Documentation status:** Initial engineering baseline. Requirements remembered from the assignment and decisions discussed with the student are recorded separately from assumptions that still require verification against the original Excel brief. Do not treat unresolved assumptions as final implementation rules.

## Project goals

1. Build a deterministic, testable environment that represents the assignment faithfully.
2. Implement tabular Q-learning with the required exploration schedules.
3. Compare learned agents with a random baseline.
4. Compare the two conveyor cooldown variants.
5. Make the experiments reproducible and the conclusions evidence-based.
6. Produce an implementation and report that the student can explain and defend.

## Documentation map

- `docs/01-project-charter.md` — purpose, scope, stakeholders and success criteria.
- `docs/02-requirements.md` — functional and non-functional requirements.
- `docs/03-problem-formalization.md` — MDP, states, actions, transitions and reward.
- `docs/04-environment-specification.md` — grid and `reset`/`step` contract.
- `docs/05-learning-agent.md` — Q-learning, policy and hyperparameters.
- `docs/06-experimental-protocol.md` — seeds, training, evaluation and metrics.
- `docs/07-validation-plan.md` — tests and acceptance gates.
- `docs/08-report-and-defense.md` — report structure and oral-defense preparation.
- `docs/open-questions.md` — decisions that must be verified before implementation.
- `adr/` — Architecture Decision Records.

## Current project status

**Phase:** requirements and system design.  
**Implementation status:** not started / not validated.  
**Grid coordinates:** intentionally not fixed yet.  
**Source of truth:** the professor's original assignment workbook. Re-check it before freezing any rule.

## Suggested setup

The intended implementation is Python 3 with NumPy, Gymnasium (or a small Gymnasium-compatible custom environment), and Matplotlib. Exact dependency versions should be pinned once the local Python environment is inspected.
