# Open Questions and Verification Register

This register prevents assumptions from silently becoming requirements. Resolve each item by checking the original assignment workbook or recording an explicit, justified design decision.

| ID | Question | Current status | Required action |
|---|---|---|---|
| OQ-01 | Exact coordinates of the three walls, two starts, `A`, `B`, and depot | Not specified in current documentation | Re-open workbook; if free choice, design and validate map |
| OQ-02 | Exact reward for reaching the depot | Unknown | Transcribe exact value |
| OQ-03 | Is every non-goal movement rewarded `-1`? | Student recalls `-1` | Verify wording and exceptions |
| OQ-04 | Penalty/reward for attempting to move into a wall or outside the grid | Unknown | Verify |
| OQ-05 | Initial cooldown at episode reset | Unknown | Verify |
| OQ-06 | Exact event ordering when entering `A` with cooldown `1` | Prior interpretation: test cooldown before decrement; no transfer, then decrement to zero | Verify explicitly |
| OQ-07 | Does a successful transfer count as one movement/step or a separate step? | Working interpretation: one agent action/step; transfer is automatic within transition | Verify |
| OQ-08 | Does cooldown decrement on a blocked movement? | Unknown | Verify |
| OQ-09 | Exact epsilon decay formula | Endpoints known (1.00 to 0.05); schedule unknown | Verify or document chosen schedule |
| OQ-10 | Exact evaluation episode count | Unknown | Verify |
| OQ-11 | Are starts selected randomly, alternated, or evaluated separately? | Unknown | Verify |
| OQ-12 | Is 50 steps an episode truncation limit? | Reported in prior project notes | Verify |
| OQ-13 | Meaning of the 6–16 step route constraint | Reported as route-length requirement | Verify whether shortest path, selected path or all starts |
| OQ-14 | Are invalid actions excluded or executed as blocked moves with penalty? | Design proposal: preserve all four actions and encode the specified blocked-move rule; earlier discussion considered masking | Decide from assignment |
| OQ-15 | Is the environment deterministic? | Working assumption: yes | Verify |

## Freeze criteria

Do not freeze the environment specification or implement final transition logic until OQ-02 through OQ-08 and OQ-12 through OQ-14 are resolved. Map coordinates can be chosen only after all structural and path-length constraints are understood.
