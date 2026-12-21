# ADR-004: Use Explicit Random Seeds and Run Metadata

- **Status:** Accepted
- **Date:** 2026-12-21

## Context

Exploration, tie-breaking, start selection and random baseline actions may depend on random-number generators. A single run is insufficient to characterize performance.

## Decision

Use seeds `11`, `22`, and `33` for independent runs as specified by the assignment notes. Use explicit generator objects and record the seed and configuration for every run.

## Consequences

- A run can be reproduced under the same code, dependency versions and random-call order.
- Multiple seeds expose sensitivity to stochastic experience.
- Report individual-seed results as well as aggregate mean and standard deviation.
- A seed does not guarantee reproducibility across arbitrary software changes or uncontrolled random sources.
