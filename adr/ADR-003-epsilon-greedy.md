# ADR-003: Use Epsilon-Greedy Behaviour Policy

- **Status:** Accepted
- **Date:** 2026-12-21

## Context

The agent must balance exploration of unfamiliar actions and exploitation of current Q-value estimates.

## Decision

Use epsilon-greedy action selection during training. Compare:
- fixed epsilon = 0.20;
- decaying epsilon from 1.00 to 0.05.

Break greedy ties randomly among all maximal actions. During evaluation, set epsilon to zero.

## Consequences

- Behaviour is simple to explain and inspect.
- Fixed and decaying schedules can be compared experimentally.
- Exact decay interpolation must be verified against the assignment.
- Evaluation is not contaminated by deliberate exploratory actions.
