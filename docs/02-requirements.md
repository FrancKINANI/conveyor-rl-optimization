# 2. Requirements Specification

## 2.1 Requirement labels

- **ASSIGNMENT**: requirement reported from the professor's assignment and to be checked against the original workbook.
- **AGREED**: design choice discussed and accepted during project preparation.
- **TBD**: must be resolved from the original assignment or by an explicit documented design decision.

## 2.2 Functional requirements

| ID | Requirement | Source / status |
|---|---|---|
| FR-01 | Represent a 5 × 5 grid. | ASSIGNMENT |
| FR-02 | Place exactly three wall cells. | ASSIGNMENT; coordinates TBD |
| FR-03 | Support two possible starting cells. | ASSIGNMENT; coordinates TBD |
| FR-04 | Represent conveyor entry cell `A`, transfer destination `B`, and goal/depot `G`. | ASSIGNMENT; coordinates TBD |
| FR-05 | Expose four cardinal actions: north, south, east, west. | ASSIGNMENT |
| FR-06 | Track the conveyor cooldown as part of the environment state. | AGREED / required by problem dynamics |
| FR-07 | Trigger an automatic transfer from `A` to `B` only when the cooldown is zero, subject to confirmation of event ordering. | AGREED interpretation; verify |
| FR-08 | Decrement a positive cooldown after a step that does not cause a transfer. | Reported assignment rule; verify exact ordering |
| FR-09 | Reload cooldown to `2` after a transfer in the baseline environment. | ASSIGNMENT |
| FR-10 | Support a variant that reloads cooldown to `1`. | ASSIGNMENT |
| FR-11 | Implement environment reset and one-step transition interfaces. | Engineering requirement |
| FR-12 | Implement tabular Q-learning. | ASSIGNMENT |
| FR-13 | Compare fixed epsilon `0.20` and decaying epsilon from `1.00` to `0.05`. | ASSIGNMENT |
| FR-14 | Compare against a random-action baseline. | ASSIGNMENT |
| FR-15 | Support 1,500 training episodes per run. | ASSIGNMENT |
| FR-16 | Support seeds `11`, `22`, and `33`. | ASSIGNMENT |
| FR-17 | Evaluate success rate, mean cumulative reward, and mean steps among successful episodes. | ASSIGNMENT |
| FR-18 | Enforce an episode cap of 50 steps as truncation, if confirmed by the workbook. | ASSIGNMENT memory; verify |
| FR-19 | Export episode-level data to CSV and produce a learning curve. | ASSIGNMENT deliverable |
| FR-20 | Demonstrate at least one trajectory and one Q-value update. | ASSIGNMENT deliverable |

## 2.3 Reward requirements

The student recalls that a non-terminal movement receives `-1`. This is consistent with the stated objective of preferring shorter successful routes.

The exact goal reward, any wall/boundary penalty, and whether special transitions have additional rewards are **TBD** and must be read from the workbook. Do not silently invent these values.

The implementation must centralize reward values in one configuration object rather than scatter numeric literals through the code.

## 2.4 Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-01 | Deterministic environment transitions for a fixed state and action, unless the assignment explicitly specifies stochasticity. |
| NFR-02 | Reproducible random-number generation using explicit per-run seeds. |
| NFR-03 | Environment logic must be independent from Q-learning logic. |
| NFR-04 | Transition rules must be unit-tested before training. |
| NFR-05 | Training and evaluation must be separate procedures. |
| NFR-06 | Evaluation of a learned policy must use greedy action selection (`epsilon = 0`) unless the assignment specifies otherwise. |
| NFR-07 | Every experiment must record configuration, seed and metrics. |
| NFR-08 | Code and documentation must distinguish terminal success/failure from time-limit truncation. |
| NFR-09 | Grid coordinates and rules must be configurable rather than hard-coded in multiple modules. |
| NFR-10 | Conclusions must be supported by measured results. |

## 2.5 Deliverables checklist

- [ ] Executable Python implementation or notebook.
- [ ] Explicit grid configuration.
- [ ] Environment implementation and tests.
- [ ] Q-learning implementation.
- [ ] Fixed-epsilon and decaying-epsilon agents.
- [ ] Random baseline.
- [ ] CSV example / experiment logs.
- [ ] Learning curve.
- [ ] Comparative results for both conveyor variants.
- [ ] Written analysis.
- [ ] Example trajectory.
- [ ] Worked Q-learning update.
- [ ] Oral explanation of design decisions and limitations.
