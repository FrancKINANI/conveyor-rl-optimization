# ADR-005: Separate Environment Dynamics from the Learning Agent

- **Status:** Accepted
- **Date:** 2026-12-21

## Context

The environment defines what physically happens after an action. The agent defines how actions are selected and how Q-values are updated. Mixing these responsibilities makes debugging and scientific validation difficult.

## Decision

Implement the grid/conveyor environment as an independent component. Keep Q-learning, policies, training, evaluation and logging in separate modules.

## Consequences

- Environment rules can be tested without training.
- Multiple agents can use the same environment.
- The random baseline and Q-learning agent can be compared fairly.
- Transition bugs can be isolated from learning bugs.
