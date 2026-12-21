# 6. Experimental Protocol

## 6.1 Research questions

- RQ1: Does Q-learning outperform a random policy in this environment?
- RQ2: How does fixed epsilon compare with decaying epsilon?
- RQ3: How does changing the conveyor cooldown reload from 2 to 1 affect navigation and performance?
- RQ4: Does performance vary substantially across random seeds?
- RQ5: What strategies does the learned greedy policy use around `A`, `B`, walls and the depot?

## 6.2 Experimental factors

| Factor | Levels |
|---|---|
| Agent | Random, Q-learning fixed epsilon, Q-learning decaying epsilon |
| Conveyor variant | Reload cooldown to 2; reload cooldown to 1 |
| Training seed | 11, 22, 33 |
| Training episodes | 1,500 |
| Learning rate | 0.10 |
| Discount factor | 0.95 |

This gives six Q-learning training runs per conveyor variant if both exploration strategies are trained under all three seeds: 2 strategies × 3 seeds × 2 variants = 12 trained policies. Random baseline runs are separate and should be repeated sufficiently to estimate its variability.

## 6.3 Reproducibility

Use explicit random-number generators rather than global uncontrolled randomness. Separate random streams where appropriate for:
- policy exploration and tie-breaking;
- environment start selection;
- random baseline actions;
- evaluation episodes.

Record the seed and all relevant configuration values with every run. Same seed plus same code, dependencies and call order should reproduce the same run.

## 6.4 Evaluation protocol

After training, freeze the Q-table and evaluate its greedy policy with epsilon zero. Do not update Q during evaluation.

Use the same evaluation conditions for all agents:
- same environment map;
- same conveyor variant;
- same start-selection protocol;
- same maximum episode length;
- same reward function.

The number of evaluation episodes must be copied from the assignment or explicitly chosen and justified. It is currently TBD.

## 6.5 Metrics

1. **Success rate** = successful episodes / total evaluation episodes.
2. **Mean episode return** = average cumulative reward over all evaluation episodes.
3. **Mean successful episode length** = average number of steps among successful episodes only.
4. Recommended additional diagnostic: failure/truncation rate.
5. Recommended additional diagnostic: variability across seeds (standard deviation and, if useful, confidence interval).

Always state the denominator. Mean successful steps must not silently include failed episodes.

## 6.6 Logs

At minimum, record per episode:
- run identifier;
- algorithm;
- conveyor variant;
- training seed;
- episode index;
- epsilon;
- cumulative reward;
- episode length;
- success flag;
- terminated flag;
- truncated flag.

Save a machine-readable CSV and preserve the configuration alongside it.

## 6.7 Plots

Recommended figures:
- training return versus episode, with a moving average;
- success rate over training windows if meaningful;
- evaluation metric comparison by agent and conveyor variant;
- per-seed points alongside aggregate mean;
- one or more annotated learned trajectories.

Avoid drawing strong conclusions from a single seed or a smoothed curve alone.

## 6.8 Analysis discipline

For each research question:
1. state the hypothesis before examining results;
2. show the relevant metric or figure;
3. compare the observed result with the hypothesis;
4. discuss plausible mechanisms;
5. mention uncertainty and limitations.

Do not claim that cooldown `1` is universally better than cooldown `2`: its effect depends on the geometry and how the transfer interacts with the route.
