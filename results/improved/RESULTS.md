# Updated measured comparison

Final test trajectories were not used for configuration or checkpoint selection. The original published results and all original models remain unchanged. Both RL versions are rerun on this NEW test set for a paired comparison; the historical original test is not reused for tuning.

Selected candidate: **potential_shaping**; common checkpoint: **1200 episodes × 360 steps**, seeds 42, 123, 456; alpha=0.1 throughout.

| Pattern | Controller | Error px | Success % | Loss % | Moves | Base reward |
|---|---|---:|---:|---:|---:|---:|
| slow | Baseline | 81.44 | 45.56 | 6.09 | 70.0 | 326.32 |
| slow | Original RL | 96.75 | 18.36 | 0.05 | 222.9 | 309.38 |
| slow | Improved RL | 68.99 | 46.16 | 0.15 | 281.5 | 427.84 |
| fast | Baseline | 107.92 | 34.55 | 9.84 | 171.8 | 199.84 |
| fast | Original RL | 149.06 | 7.59 | 14.86 | 236.0 | 2.84 |
| fast | Improved RL | 85.44 | 29.83 | 0.06 | 336.5 | 355.11 |
| circular | Baseline | 45.41 | 46.61 | 0.00 | 238.7 | 472.28 |
| circular | Original RL | 95.52 | 10.28 | 2.65 | 327.2 | 258.55 |
| circular | Improved RL | 45.06 | 43.29 | 0.00 | 353.8 | 466.73 |
| random | Baseline | 99.49 | 44.44 | 9.88 | 127.7 | 244.41 |
| random | Original RL | 131.00 | 12.27 | 10.60 | 234.4 | 100.54 |
| random | Improved RL | 77.64 | 40.84 | 0.04 | 305.9 | 398.17 |
| all | Baseline | 83.56 | 42.79 | 6.45 | 152.0 | 310.71 |
| all | Original RL | 118.08 | 12.12 | 7.04 | 255.1 | 167.83 |
| all | Improved RL | 69.28 | 40.03 | 0.06 | 319.4 | 411.96 |

## Independent training-seed variation on the new test

| Version | Seed | Error px | Success % | Loss % | Base reward |
|---|---|---:|---:|---:|---:|
| Original RL | 42 | 117.05 | 10.80 | 6.32 | 173.26 |
| Original RL | 123 | 125.04 | 7.79 | 9.18 | 116.94 |
| Original RL | 456 | 112.16 | 17.78 | 5.62 | 213.28 |
| Improved RL | 42 | 67.83 | 42.09 | 0.03 | 422.80 |
| Improved RL | 123 | 70.43 | 37.76 | 0.15 | 400.73 |
| Improved RL | 456 | 69.60 | 40.24 | 0.01 | 412.35 |

Mean error changed by 48.80 px relative to the original RL (positive means an improvement). Improved RL had the lowest mean error in this finite experiment.

The relative mean-error reduction versus original RL is 41.33%. Baseline success is 42.79% versus 40.03% for improved RL; baseline movements are 152.0 versus 319.4. Thus improved mean error and loss do not imply superiority on every metric. Success is a thresholded centring metric, whereas mean error includes all steps.

Benchmark reward is the ORIGINAL environment reward for every controller, never the shaped training return. Error includes lost frames; success requires HSV detection and error <=40 px. Moves are actual position changes. The baseline has 48 episodes; each RL version has 144, equally weighting the three training seeds. Episode SDs describe variation and are not independent confidence intervals because controllers share trajectories.

The mean geometric lower bound on error is 54.96 px. This is an additional diagnostic, computed by projecting the true target centre onto the feasible camera-centre rectangle; it ignores speed limits. It does not replace or subtract from any reported tracking error.

Original training used 300×240 steps per seed. Improved models receive more training and different features; this is a practical system improvement, not a controlled claim that one modification alone caused the final gain. The equal-budget pilot comparison and duration selection are in separate validation CSVs. Pilot configuration selection used seed 42 only, so selection may be noisy; the final report retains all three independent training seeds without cherry-picking.
