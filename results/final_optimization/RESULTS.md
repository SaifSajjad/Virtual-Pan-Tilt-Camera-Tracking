# Final movement-efficiency experiment

Three existing, independently trained version-2 Q-tables are reused unchanged. This is a disclosed policy-level movement margin, not new Q-learning training. Original environment rewards and all original metrics remain unchanged. Configuration selection uses new validation paths; the final test uses fresh stored paths.

Selected margin: 0.3. Validation eligible: False. Default after the predeclared final gate: **Improved RL**.

| Pattern | Controller | Error px | Success % | Loss % | Moves | Original reward | Reversals |
|---|---|---:|---:|---:|---:|---:|---:|
| slow | Baseline | 77.25 | 42.81 | 0.000 | 84.58 | 405.75 | 3.08 |
| slow | Original RL | 104.15 | 14.51 | 0.793 | 210.67 | 275.67 | 108.92 |
| slow | Improved RL | 76.28 | 41.10 | 0.116 | 295.44 | 402.74 | 200.06 |
| slow | Efficient RL | 76.14 | 41.19 | 0.116 | 288.67 | 403.60 | 193.22 |
| fast | Baseline | 117.72 | 33.07 | 11.910 | 188.08 | 154.59 | 6.92 |
| fast | Original RL | 135.72 | 7.55 | 8.889 | 266.03 | 91.54 | 48.06 |
| fast | Improved RL | 97.78 | 25.05 | 2.905 | 335.25 | 284.43 | 123.47 |
| fast | Efficient RL | 94.06 | 25.46 | 1.655 | 333.94 | 307.88 | 118.86 |
| circular | Baseline | 46.12 | 45.94 | 0.000 | 236.75 | 469.19 | 8.17 |
| circular | Original RL | 90.79 | 9.53 | 0.955 | 329.89 | 285.95 | 92.58 |
| circular | Improved RL | 45.94 | 41.03 | 0.000 | 350.17 | 459.92 | 114.83 |
| circular | Efficient RL | 45.96 | 40.56 | 0.000 | 341.14 | 459.53 | 105.86 |
| random | Baseline | 87.04 | 39.38 | 3.507 | 122.08 | 325.84 | 10.50 |
| random | Original RL | 126.12 | 12.11 | 7.627 | 226.50 | 144.65 | 76.56 |
| random | Improved RL | 80.64 | 35.69 | 0.017 | 307.69 | 380.25 | 149.44 |
| random | Efficient RL | 80.76 | 35.59 | 0.017 | 302.44 | 380.39 | 144.64 |
| all | Baseline | 82.03 | 40.30 | 3.854 | 157.88 | 338.84 | 7.17 |
| all | Original RL | 114.19 | 10.92 | 4.566 | 258.27 | 199.45 | 81.53 |
| all | Improved RL | 75.16 | 35.72 | 0.760 | 322.14 | 381.84 | 146.95 |
| all | Efficient RL | 74.23 | 35.70 | 0.447 | 316.55 | 387.85 | 140.65 |

All controllers replay the same 48 saved trajectories, 480 steps each. Baseline: 48 episodes; each RL version: 144 episodes from all three training seeds. Standard deviations are in the CSV/graphs; shared paths mean these are not confidence intervals. Reversals count sign changes between successive nonzero moves on each axis, including legitimate target turns; stays do not reset direction memory. This diagnostic does not replace any original metric.

Historical version-2 figures (69.28 px, 40.03% success, 0.064% loss) use a different test set; compare controller versions within the new paired table, not across unrelated test samples. No claim of cross-platform bitwise regeneration is made: saved coordinates are the replay reference.
