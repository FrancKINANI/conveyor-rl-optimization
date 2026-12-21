# ADR-001: Use Tabular Q-Learning

- **Status:** Accepted (assignment constraint)
- **Date:** 2026-12-21

## Context

The assignment explicitly requires Q-learning. The environment is a small discrete grid with a compact state representation and four actions.

## Decision

Implement tabular Q-learning with a Q-table.

## Consequences

Positive:
- Directly inspectable values.
- Small memory footprint.
- Straightforward hand calculations and debugging.
- Strong fit for teaching and explaining temporal-difference learning.

Trade-offs:
- Does not scale well to large or continuous state spaces.
- Values are specific to the chosen state representation and map.
- Unvisited state-action pairs remain poorly estimated.

Deep Q-Networks and policy-gradient methods are not part of the required baseline. They may be discussed as future work, not substituted for the requested algorithm.
