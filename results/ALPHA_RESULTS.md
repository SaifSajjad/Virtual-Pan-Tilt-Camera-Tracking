# Measured learning-rate experiment

Each alpha uses three independent seeds, 300 episodes per seed and 240 steps per training episode. All models are tested on the same 48 unseen paths of 480 steps. Main alpha 0.1 was fixed before evaluation.

| Alpha | Mean error px | Success % | Loss % | Movements | Reward |
|---|---:|---:|---:|---:|---:|
| 0.01 | 121.37 | 9.91 | 6.21 | 231.3 | 167.32 |
| 0.1 | 117.10 | 10.33 | 4.69 | 250.3 | 193.20 |
| 0.5 | 168.49 | 9.28 | 23.29 | 216.5 | -138.03 |

These descriptive results are specific to this budget and state representation. A larger alpha can learn faster but also make updates less stable. The test results do not change which model is used for the main comparison.
