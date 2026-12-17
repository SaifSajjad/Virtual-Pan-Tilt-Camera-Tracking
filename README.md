# Virtual Pan-Tilt Camera Tracking Using Reinforcement Learning and Computer Vision

**Launch-path repair:** The maintained workspace is `C:\Users\jamsh\Documents\ChatGPT\RL project`. Run `.\.venv311\Scripts\python.exe demo.py` there, or use `run_demo.bat`. The older `Documents\RL Project` launchers now forward here. The native title includes `Stitch HUD`, and startup prints the actual UI, interpreter and project paths. See [LAUNCH_FIX.md](LAUNCH_FIX.md) for native screenshots and verification limits.

**Stitch redesign:** `python demo.py` now opens the four-page Stitch-inspired Pygame dashboard. See [STITCH_REDESIGN.md](STITCH_REDESIGN.md) for responsive/DPI behavior, source changes, screenshots, verification and limitations. F11 toggles fullscreen and Escape restores windowed mode. Backend algorithms, Q-tables, verified results and Step 1 precision features are unchanged; new evidence is in `results/stitch_redesign/`.

**Step 1 precision display update:** See [PRECISION_STEP1.md](PRECISION_STEP1.md) for the separate camera/detection/precision definitions, parameter changes, backup and test evidence. Run `python demo.py --precision 20` or use the 15/20/30/40 px live buttons. Camera dimensions, controller behavior, Q-tables and historical 40-pixel scoring are unchanged. New evidence is under `results/precision_step1/`; no retraining or further optimization was performed.

A software-only semester project with one virtual camera, manually implemented tabular Q-learning, OpenCV HSV target detection, and a Pygame demonstration interface. There is no webcam, hardware, external dataset, pretrained policy, Gym, or neural-network dependency.

**Group members**

- Saif Ur Rehman — 70148404
- Syed Aun Ali Kazmi — 70149156
- Hafiz Muhammad Qasim — 70145793

Submission deadline: **10 December 2026**. See [AI_ASSISTANCE.md](AI_ASSISTANCE.md) for the transparent declaration of ChatGPT/Codex assistance.

## Install and launch

Use **Python 3.11**, the tested interpreter. From the extracted project directory:

```text
python -m venv .venv
```

Activate on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Activate on Linux/macOS:

```bash
source .venv/bin/activate
```

Then run:

```text
python -m pip install -r requirements.txt
python demo.py
```

In the already configured working workspace, Windows users can run `./.venv311/Scripts/python.exe demo.py` or double-click `run_demo.bat`. The clean ZIP excludes virtual environments; a fresh machine needs installation. Tested direct dependencies are pinned: NumPy 2.2.6, OpenCV 4.11.0.86, Pygame 2.6.1, Matplotlib 3.10.3. `requirements-lock.txt` records the complete tested environment. Windows was executed and verified; other OS environments were not executed here.

## Demonstration controls

The responsive interface fits panels to the actual client/work area while preserving the 4:3 camera and simulator aspect ratios. Compact windows use smaller spacing and typography. The left view is a human simulator overview, **not a second camera** or policy input. The right view is the only camera feed, with contour bounding box and centre crosshair.

- Controllers: **Baseline**, **Original RL**, **Improved RL**, and an explicitly experimental **Efficiency trial**.
- **Improved RL remains the default.** The optional movement trial did not pass its promotion criteria.
- Start, Pause, Resume, Reset; Slow/Fast/Circular/Random motion; 0.5x/1x/2x/4x playback speed.
- Playback speed changes timing only. Target speed per step, camera action size and scoring stay unchanged.
- Current/mean error, success, loss, visibility, actual movement count, original cumulative reward, current action, actual direction indicator, progress and live error graph.
- **Model Comparison** reads actual CSV experiments, with means, standard deviations and motion breakdown. **Performance Analytics** reads saved training logs; **Project Information** explains the system. Recorded scores are separate from the live demo; unavailable historical precision is N/A.
- Space pause/resume; R reset; B baseline; O original RL; I improved RL; 1–4 motion; Tab cycles pages; F11 fullscreen. Escape exits fullscreen first, then dismisses an open dropdown or exits windowed mode.

Changing controller or motion resets the same demo path (seed 900001). Learned modes use preselected seed 42, never the best-performing seed. Missing models/results show a clear message rather than invented scores. Use `python demo.py --legacy` to start with original RL, or `python demo.py --results` to open the results screen.

## System architecture

```text
Synthetic or saved target trajectory
    -> 800 x 600 world + one movable 400 x 300 camera
    -> BGR camera image -> OpenCV HSV segmentation
    -> detected error + camera-compensated velocity + known camera position
    -> proportional controller OR manually learned Q-table
    -> one of five actions -> camera/environment transition
    -> unchanged simulator reward and evaluation metrics
```

The simulator alone knows true target coordinates. Truth is used for reward/metrics and the human overview. Learned action selection uses visual observations and the camera's own known position, not hidden target truth or future trajectory points.

## Files and outputs

| Module | Responsibility |
|---|---|
| `environment.py` | Synthetic trajectories, world/camera rendering, movement limits, observations and original scoring. |
| `vision.py` | HSV red segmentation and largest-contour detection; explicit invalid-image errors. |
| `baseline.py` | Unchanged quantized proportional controller. |
| `agent.py` | Original 730-state manual Q-learning, persistence and validation. |
| `improved_agent.py` | Fine reachable/predictive state, symmetry sharing, Q-learning and training-only distance potential. |
| `train.py`, `evaluate.py`, `experiment.py` | Historical original three-seed training, evaluation and learning-rate experiment. |
| `improve.py`, `improved_evaluate.py` | Version-2 validation, independent training, frozen selection and fresh evaluation. |
| `efficient_policy.py`, `final_optimize.py` | Bounded, disclosed movement-margin policy experiment; no further training. |
| `trajectories.py`, `replay.py`, `reproducibility.py` | Saved coordinates, canonical hashes, exact-input replay and hash investigation. |
| `demo.py`, `ui_data.py` | Responsive interface, strict model/result loading, live and measured-results screens. |
| `release_graphs.py` | Submission graphs from actual existing logs only. |
| `smoke_test.py`, `improved_smoke_test.py`, `tests/` | Training/persistence, numerical, environment, vision, replay and policy tests. |
| `verify_submission.py` | Portable package/model/replay/fairness audit. |
| `build_submission.py` | Explicit clean ZIP selection and content manifest. |

```text
models/
  q_seed*_alpha*.npz               # 9 original tables: 3 seeds x 3 alphas
  improved/q_seed*_alpha0.1.npz    # 3 verified improved tables
results/
  *.csv, *.json, *.png            # preserved original measurements
  improved/                       # preserved V2 measurements and training logs
  final_optimization/             # new validation/test paths and policy experiment
  submission_qa/                  # current UI, replay, tests, audit and graphs
archive/                          # working-tree backups, excluded from submission ZIP
submission/                       # clean deliverable ZIP
```

The clean ZIP excludes archives, virtual environments, caches, pilot/checkpoint models and redundant old UI screenshots. Required models, logs, raw metrics, protocol/freeze records and saved replay inputs are included. Original working files are not deleted.

## MDP and state representation

The underlying simulation contains target/camera position and target motion. The agent sees a discrete approximation, so the observation is not fully Markov: exact position, boundary context, motion phase and future random turns are not all represented.

**Actions:** stay, left, right, up, down. Movement is 12 pixels on one axis per step; no diagonal or faster action is available. The camera top-left is clipped to x=0..400, y=0..300 for every controller. Camera centre can only reach x=200..600, y=150..450, so edge targets cannot always be centred even while visible.

**Original state:** 9 bins per error axis, 3 bins per motion axis and one lost state, giving 730 rows x 5 actions.

**Improved state:** error-magnitude thresholds 2, 6, 12, 24, 48 and 96 pixels; velocity thresholds -6, -1.5, 1.5 and 6 pixels/step. The largest error axis is first and reflections transform velocity/actions consistently. The table has 1226 rows x 5 actions, including one lost state; some rows are unreachable. Reflection/axis sharing is an approximate sample-efficiency assumption, not exact rotational invariance of the rectangular simulator.

A one-step prediction uses detected error plus estimated velocity. Reachable error clips the desired camera correction to remaining legal displacement. This is a state feature, not an action mask or a baseline fallback. Fine central bins are retained unchanged for the final release; a new discretization would invalidate verified tables and require additional training.

## Vision and velocity

`vision.py` converts BGR to HSV, unions red hue intervals 0..10 and 170..179 with saturation >=120 and value >=80, rejects contours smaller than 8 pixels of area, and estimates the largest blob's centre/radius. No detection returns `None`. It is intentionally simple for a clean synthetic world.

Velocity is estimated from detected world positions:

```text
detected_world = detected_camera_pixels + actual_camera_top_left
velocity = (current_detected_world - previous_detected_world) / elapsed_steps
```

Thus camera movement is compensated, including blocked commands. Across a loss interval, reacquisition yields average motion over elapsed steps. Tests verify all actions, a clipped camera command and reacquisition. Partial ball visibility can bias the detected centre; the algorithm does not replace that with hidden truth.

## Q-learning and reward

Both agents implement the update directly in NumPy:

```text
Q(s,a) <- Q(s,a) + alpha * [r + gamma * max Q(s',a') - Q(s,a)]
```

At terminal transitions, the future value is zero. Training uses epsilon-greedy actions; evaluation is deterministic greedy selection with no learning. Every seed has its own zero-initialized Q-table and independent random generator.

The original benchmark reward is unchanged for all controllers. Let d be true Euclidean target-to-camera-centre error after a step:

```text
if detected: reward = 1 - min(d/250, 2)
else:        reward = -3
if detected and d <= 40: reward += 0.5
if action != stay:      reward -= 0.08
```

The improved training candidate adds a distance potential: `Phi = -norm(reachable current error)/12`, `Phi(lost)=-30`, and `r_train = r_original + gamma*Phi(next)-Phi(current)`. Terminal Phi(next) is zero. Logs retain both learning return and original return. Final reported rewards always use the ORIGINAL formula. Potential-based invariance reasoning requires a fully observed Markov model; it does not guarantee convergence for this coarse observation table.

## Baseline

The baseline computes `u = 0.4 * detected_error`, applies an explicit 8-pixel deadband, and selects the nearest of the same five velocity vectors. Fixed 12-pixel actions introduce an additional quantization threshold near 15 pixels at this gain. It stays without detection. Its source hash, action capabilities, camera limits and scoring are unchanged throughout optimization.

## Training and validation

| Study | Budget per training seed | Configuration |
|---|---|---|
| Original | 300 x 240 = 72,000 transitions | seeds 42,123,456; gamma .95; alpha .1 main; epsilon .90 to .05 |
| Original alpha experiment | Same budget for every alpha/seed | alpha .01,.1,.5, three independent seeds each |
| Improved V2 | 1200 x 360 = 432,000 transitions | same three independent seeds; alpha .1; gamma .9; epsilon .35 exponentially to .01 |
| Final movement study | No extra training | Reuses all three frozen V2 tables; tests Q-value movement margins .05,.15,.3 |

V2 validation compared finer raw-error state, reachable/predictive state and potential shaping. Configuration selection used pilot seed 42; common duration selection averaged all three final training seeds at 400/800/1200 episodes. The 1200-episode checkpoint was selected on validation. Full explanations and limitations are in [IMPROVEMENTS.md](IMPROVEMENTS.md).

Splits: training trajectory seeds <900000; V2 validation 1100000..1100003, V2 test 2000000..2000011; final movement validation 3000000..3000003 and fresh test 4000000..4000011. The original test 1000000..1000011 was already observed and is never reused to tune the final movement policy.

The final movement margin subtracts a fixed cost from moving Q-values at action selection. It is **policy-level suppression**, not a newly trained model or potential-based training reward. Every physical action remains possible. Validation freezes the margin and model hashes before new test paths are generated. Promotion requires at least 10% fewer actual moves, error <=+2 px, success >=-1 percentage point, loss <=+0.2 percentage point, and original reward >=-10, as predeclared in `submission_protocol.json`. No candidate qualified on validation; the descriptive best fallback was still evaluated and not promoted. No tuning occurred after final testing.

## Actual measured results

Historical verified V2 test: mean error **69.28 px**, success **40.03%**, loss **0.064%**, movements **319.43**, original return **411.96**. These figures remain intact in `results/improved/`.

The NEW paired final movement test contains 48 stored trajectories x 480 steps. Every RL version includes all three training seeds (144 episodes); baseline has 48 episodes. Compare versions within this table: new paths explain differences from the historical numbers.

| Controller | Error px | Success % | Loss % | Actual moves | Original return |
|---|---:|---:|---:|---:|---:|
| Baseline | 82.03 | 40.30 | 3.854 | 157.88 | 338.84 |
| Original RL | 114.19 | 10.92 | 4.566 | 258.27 | 199.45 |
| Improved RL, retained default | 75.16 | 35.72 | 0.760 | 322.14 | 381.84 |
| Efficiency trial, margin .3 | 74.23 | 35.70 | 0.447 | 316.55 | 387.85 |

The movement trial reduced actual moves only about **1.7%**, below the 10% requirement. It did not increase success beyond the baseline. Therefore the verified improved model remains the default. Keeping an unsuccessful optimization visible is part of a fair experiment.

All five metrics are unchanged: error includes lost frames, success requires detection AND error <=40 px, loss means no HSV detection, movements count actual position changes, and reward is the original per-episode sum. Success/loss are not complements. Extra reversal counts include legitimate target turns and are diagnostics, not replacements for the original metrics. Standard deviations are in CSVs, graphs and the results screen; shared trajectories mean they are not independent confidence intervals.

[Final measured report](results/final_optimization/RESULTS.md) · [Verified V2 report](results/improved/RESULTS.md) · [Original report](results/RESULTS.md). Professional individual and combined plots are under `results/submission_qa/graphs/` and `results/final_optimization/`. Historical alpha plots are explicitly labelled as the original experiment; no new alpha tuning was performed against the fresh test.

## Reproducibility and hash differences

Paths use `pathlib` relative to the source directory; source code contains no machine-specific absolute paths. Test/validation coordinate arrays are saved as NPZ without pickle. New semantic hashes use a shape/dtype header and explicit little-endian float64 C-order bytes. Tests verify that big/little endian arrays hash identically and corrupt arrays are rejected.

Legacy hashes used native-endian bytes and lacked a shape/dtype header. Floating-point trigonometry and library builds can also change regenerated path bits across platforms. The investigation matched all historical hashes on the tested Windows machine and saved those coordinates. It does **not** claim cross-OS bitwise regeneration was executed. Replay saved coordinates for identical inputs; outputs near numeric/vision thresholds can still depend on library/platform details. NPZ container timestamps are not semantic path hashes.

```text
python replay.py --verify-sample
python replay.py --controller "Improved RL" --seed 42 --pattern slow --trajectory-seed 4000000
```

The verified sample replays 40 controller episodes: all four patterns, every controller version and all independent seeds on the first stored test seed. No replay call retrains or replaces the verified result tables.

## Tests and quality assurance

```text
python -m unittest discover -s tests -v
python smoke_test.py
python improved_smoke_test.py
python demo.py --self-test
python verify_submission.py
```

Tests cover numerical Q updates, persistence and invalid models, motion compensation, HSV hue wrapping, camera bounds, action transforms, terminal shaping, deterministic training, policy-only movement margins, hash endianness, immutable replay, corrupt input rejection, result validation, UI scaling, all modes/patterns, speeds and start/pause/resume/reset. The real Pygame window was launched and inspected in addition to headless UI testing. Current evidence is under `results/submission_qa/`.

Historical archive auditors (`verify_results.py`, `verify_improvements.py`) are retained for the full working tree. Use `verify_submission.py` for the clean ZIP, which intentionally excludes backups and redundant checkpoints. Training scripts are historical reproduction tools and may write their historical outputs; do not rerun them in the verified submission folder. Use a fresh experiment copy and disjoint outputs for future training. Current frozen final evaluators refuse to overwrite completed studies.

## Limitations and viva preparation

- **Why can visible targets still fail success?** Success means centred within 40 px; edge geometry can prevent centring, and visible off-centre targets are neither successful nor lost.
- **Why can baseline success exceed RL success while RL has lower mean error?** Threshold success and mean error measure different aspects. Losses and large errors affect mean error; a controller can remain visible but moderately off-centre. Report all metrics.
- **Why does the improved agent move more?** The learned policy can oscillate between nearby table states. Its state omits exact continuous dynamics and a lost-direction history. The bounded margin study did not resolve this enough to justify replacement.
- **Why not keep tuning?** The fresh test is now observed. Further tuning against it would contaminate evaluation; the deadline also favours stability over an extensive search.
- **Is it fair to give the policy camera position?** Camera pose is known to the software and is provided in the same observation to both controllers. Hidden target/future coordinates are not policy inputs.
- **Is the baseline weakened?** No. Its file hash and physics are unchanged. Saved paired paths ensure identical target inputs.
- **Why Q-learning?** The table and update can be inspected and explained without pretrained weights or deep-learning frameworks.
- **Why HSV?** It directly isolates the synthetic red target. Real distractors/lighting would need more robust vision; no real-world robustness claim is made.
- **Why three seeds?** To expose exploration/training variation; they are all retained, not cherry-picked. Three seeds and a small validation set do not establish universal superiority.
- **Are shaping rewards compared with baseline rewards?** No. Shaping is training-only; all final returns use the original environment reward.
- **What does the movement margin change?** It subtracts a cost from moving action values at inference, encouraging stay. That is a disclosed policy change, evaluated as a separate controller.
- **What does pan/tilt mean here?** A rectangular camera view translates over a 2D world. This is a virtual abstraction, not optical perspective, physical motors or a hardware deployment.

See [EXECUTION.md](EXECUTION.md) for the demonstration checklist and [AI_ASSISTANCE.md](AI_ASSISTANCE.md) for disclosure. No result is fabricated, and no controller is claimed to dominate every metric.
