# ADR-002: Represent State as Position Plus Conveyor Cooldown

- **Status:** Accepted provisionally; verify cooldown semantics
- **Date:** 2026-12-21

## Context

The transition from cell `A` depends on the conveyor cooldown. Two identical robot positions with different cooldown values can produce different next states after the same action.

## Decision

Represent the state as `(row, column, cooldown)`.

Do not include the episode step count unless the remaining horizon changes the task dynamics or optimal decision, rather than acting only as an external truncation limit.

## Consequences

- The state representation preserves the Markov property for the proposed dynamics.
- The Q-table is larger than a position-only table but remains small.
- If the time horizon is part of the state-dependent task, the state must be augmented with remaining steps and the table size recalculated.
