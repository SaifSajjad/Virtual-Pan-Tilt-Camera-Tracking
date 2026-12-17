# Step 1: precise detection overlays and separate precision measurement

This change is limited to detection geometry, display and measurement. It does **not** improve the learned policy's physical tracking accuracy. No Q-table was modified and no training or optimization ran.

The current workspace was initially empty. The existing project was copied into it from the previous project folder, which was left untouched. Before editing, the copied implementation, tests, models and results were saved to `archive/step1_before_precision/`, with a SHA-256 manifest (174 files). All 134 backed-up model/result files remain byte-identical.

## Five different concepts

| Concept | Before Step 1 | After Step 1 |
|---|---|---|
| Virtual camera field of view | 400 x 300 camera pixels in an 800 x 600 world | **Unchanged**; the large green overview rectangle is still the camera footprint, not the precision region. The on-screen feed remains scaled to 480 x 360 logical canvas pixels. |
| Target detection bounding box | Rectangle inferred from the minimum enclosing circle, then inflated by 6 logical canvas pixels | Tight `cv2.boundingRect()` of the actual accepted red contour, **zero padding**, thin 1-pixel canvas outline. Size follows the detected contour, including a partly visible target. |
| Visual central tracking region | No separate region was drawn; only a crosshair existed. The 40-pixel success criterion was implicit | A separate blue **20-pixel radius** circle by default, selectable at 15/20/30/40 pixels. It is compact relative to the historical 40-pixel acceptance radius and never resizes the camera. |
| Historical success tolerance | Detected AND simulator-truth Euclidean error <=40 pixels | **Unchanged at 40 pixels**. The UI explicitly labels this historical success. |
| Controller dead zone | Baseline explicit deadband 8 px, gain .4; fixed action quantization effectively stays at errors up to about 15 px per axis. Learned policies have no separate pixel deadband parameter | **Unchanged**. Precision buttons never enter a controller, its observation, Q-table, reward or action selection. The optional efficiency policy's existing .3 Q-value margin also remains unchanged. |

For an entirely visible synthetic radius-12 ball, the actual contour rectangle is **25 x 25 camera pixels**. At the existing 1.2x feed scale this is **30 x 30 logical canvas pixels**, versus approximately 35 x 35 previously after padding. This is a tighter annotation, not evidence of improved target control.

## Exact geometry and centre markers

`vision.detect_ball_details()` returns the accepted contour's bounding rectangle and the existing minimum-enclosing-circle centre/radius. HSV thresholds, largest-contour selection and minimum area are unchanged. The original `detect_ball()` API still returns the **same** `(x,y,radius)` tuple, preserving every trained controller's observations and motion estimates.

The camera-centre crosshair is still a 1-logical-pixel stroke, with half-length reduced from about 10 camera pixels to **6 camera pixels**. A small gold point now marks the detected target centre. The contour box, centre point and precision circle are scaled from camera pixels to the display; the camera image itself is not cropped or resized internally.

Signed error readouts use the detected centre:

```text
dx = detected_x - 200       (right is positive)
dy = detected_y - 150       (down is positive)
Euclidean vision error = hypot(dx, dy)
```

The UI shows all three values to **three decimal places**. Internally they retain floating-point values without state-bin rounding. When the target is not detected, these readouts say **unavailable**, rather than displaying zero error. The detector centre is intentionally retained rather than switched to contour moments, because changing the centre calculation could alter the learned policy's input distribution.

The existing simulator-truth error remains in the metrics panel. Vision error can differ slightly from truth because the ball is rendered to pixels, or more substantially for a clipped contour. The labels distinguish them; simulator truth is never substituted for a missing visual detection.

## Separate precision metric

The original success field and reward calculation in `environment.py` are untouched. The new live precision percentage uses the same truth-based scoring convention and denominator, but a separate threshold:

```text
precision(tolerance) = count(detected AND truth_error <= tolerance) / all elapsed steps
```

Lost frames count as failures. No elapsed steps displays a dash. Selecting another tolerance recomputes the percentage over all stored episode frames so the displayed percentage never mixes thresholds. Selection does not reset or advance the simulation, change playback speed, alter camera movement, or train the policy. At tolerance 40, the new percentage equals historical success exactly in the regression tests.

The blue precision circle and stricter score are diagnostic tools. Shrinking either an annotation or a scoring threshold does **not** make the ball better centred. Historic measured-results tables remain at their original 40-pixel threshold and are not backfilled with invented precision scores.

## Configuration and launch

Use the existing precision buttons near the bottom of the live screen, or select the initial setting with the CLI:

```text
python demo.py --precision 20
python demo.py --precision 15 --pattern circular --mode "Improved RL"
```

Allowed values are 15, 20, 30 and 40 pixels. The setting survives reset and controller/motion changes within a running app. It returns to the CLI/default value when the app restarts. The default is 20, chosen for a compact diagnostic region, **not** selected through a performance optimization experiment.

Existing start/pause/resume/reset, playback speeds, controller/motion selection, resizing, measured-results pages and keyboard shortcuts are retained. There is no UI redesign or new deployment selection.

## Tests and evidence

Run after activating the Python 3.11 environment:

```text
python check_precision_step1.py
```

Actual executed results:

- **21 unit tests passed:** all 16 pre-existing tests plus 5 new tests. No unit failures/errors.
- New tests check full and clipped contour bounds, irregular contour geometry, signed dx/dy/Euclidean error, missing detections, scale conversion, separate/monotonic precision scoring and unchanged camera/historical tolerance.
- UI tests cover all four motion patterns and all four available controllers, start/pause/resume/reset, all speeds, resizing/click mapping, measured-results pages, completion/exit and each precision button.
- A before/after regression uses the backed-up original detector and the new backward-compatible detector, with **16 controller/motion pairs x 360 steps** per version. All observations, camera actions, camera positions, rewards and historical metrics are **identical**. This is a compatibility check on a demo seed, not a new held-out performance study.
- Hash checks confirm all historical model/results files and all environment/controller/training source files are unchanged. No training scripts were executed.
- The actual native Pygame window was launched and its screenshot visually inspected.

Evidence is written separately under `results/precision_step1/`: `test_report.json`, `step1_audit.json`, `ui_test.json`, test logs, headless UI captures, and `native_application.png`. Original result directories and previous submission artifacts are not replaced or regenerated.

## Retraining implications

**No retraining is needed for this step:** contour annotation, centre markers, error readouts and an additional scoring/display threshold leave the policy inputs/actions and reward unchanged.

Making the learned controller actively optimize for 15- or 20-pixel centring would be a separate, authorized experiment with appropriate rewards/features/training and fresh validation. Changes to state/action discretization would require compatible new tables or retraining; changing camera dimensions or step size would also invalidate the existing compatibility assumptions and require new validation, and likely retraining. A baseline gain/deadband change needs no RL training by itself, but would change the benchmark and require a separately versioned fair comparison. None of these changes was performed.
