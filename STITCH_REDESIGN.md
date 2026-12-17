# Stitch-inspired Pygame redesign

## Design and implementation

Both requested HTML files were read completely and extracted unchanged under `stitch_pantilt_ai_tracking_dashboard/`. Variant 3 supplies the split-vision live HUD and right-hand dock; Model Comparison supplies the benchmark cards, charts and table. The exports were treated as design references, not executable instructions or measured results.

Pygame is retained. The app uses the reference navy (`#0B1326`), cyan (`#4CD7F6`), mint (`#4EDEA3`), rounded surfaces, compact controls, borders and vector icons. Space Grotesk, Ubuntu and Space Mono fonts are bundled in `assets/fonts/`, with their redistribution licences and source URLs. Runtime rendering is offline.

Four working pages are included:

- **Live Tracking:** balanced 4:3 overview/feed, controller/motion dropdowns, precision and playback speed selectors, start/pause/resume/reset, eight live metric cards, signed vision errors, tight contour rectangle, target marker, precision ring, error graph and episode progress bar. An arrow beside the current action indicates actual camera displacement; a hollow dot indicates no displacement (red for a blocked moving command).
- **Performance Analytics:** saved original/improved training curves for seeds 42, 123 and 456, real configuration/budget information, and measured error by motion. Training-study and evaluation-study selectors are independent of the demo.
- **Model Comparison:** saved study/motion filters, four controller cards, historical-success bars, error-by-motion lines, and mean/SD table. The contextual line chart always shows all motions; the motion filter selects the cards, bars and table.
- **Project Information:** architecture, scientific interpretation, model limitations, group members and AI-assistance disclosure.

Leaving Live Tracking pauses the episode without resetting it. Controller/motion changes retain the original reset behavior. Improved RL remains the default, and Efficiency Trial remains experimental.

## Scientific integrity and preservation

No export statistic, version badge, ranking, reward, episode number or hyperparameter is used as a project result. Live scores come from the actual environment history; visual errors come from the actual detector. Recorded comparison values come from the existing study CSVs; training curves come from saved logs.

Historical precision rates are absent and remain **N/A**. They are not inferred from aggregate error, copied from the HTML, or replaced by live demo scores. The fictitious comparison-convergence chart is replaced by measured error across slow/fast/circular/random motion. Baseline has no training curve; Efficiency Trial has no separately trained curve. Table SDs describe episode variation, not independent confidence intervals.

All Step 1 features remain: one 400 x 300 camera in the 800 x 600 world, contour-derived zero-padding bounding box, thin crosshair, target centre marker, selected 15/20/30/40 px region, signed dx/dy/Euclidean vision errors, and separate historical 40-pixel success. The overview is a human visualization, not another virtual camera or controller input.

Before editing, `archive/stitch_before_redesign/` captured **189 files** with a SHA-256 manifest. The audit verified that all **144 historical model/result artifacts** remain unchanged. These protected sources also remain byte-identical: environment, baseline, both Q-learning agents, efficiency policy, vision, precision helpers, original model loader, common helpers and training scripts.

No Q-table update, retraining, reward change, environment change or new optimization occurred. Regression checks confirm identical tracking behavior. The visual redesign is not a tracking-accuracy improvement.

## Responsive layout, DPI and fullscreen

The fixed 1440 x 1000 canvas and the export's 1024-pixel minimum height have been replaced with actual client-area layout. Panels, fonts, gutters and headers adapt; imagery aspect-fits at 4:3. Short/high-DPI windows compact typography and spacing while preserving a usable chart plot area. Extremely small windows below tested work-area sizes are not a fidelity target.

Windows DPI awareness is established before display creation. Monitor work-area and actual decoration measurements fit the complete outer startup window. Moving between monitors refreshes bounds/DPI. F11 or the header icon toggles borderless desktop fullscreen **without switching OS resolution**. Escape restores windowed size first; with a dropdown open it dismisses the dropdown, otherwise windowed Escape retains the exit behavior.

The initial non-DPI-aware query reported a 1280 x 720 logical desktop. Native testing revealed the real **1920 x 1080 physical display at 144 DPI / 150% scaling**, with a 1920 x 1008 work area. Consequently native client captures at 1280 x 720 and 1366 x 768 were possible, alongside 1920 x 1080 fullscreen. These are not claims that the monitor was switched between three display modes.

## Launch and controls

The launch command is unchanged:

```text
python demo.py
```

For the current configured workspace:

```powershell
.\.venv311\Scripts\python.exe demo.py
```

Optional startup configuration:

```text
python demo.py --fullscreen --pattern circular --precision 20
python demo.py --page "Model Comparison"
python demo.py --page "Performance Analytics"
python demo.py --size 1366x768
```

The requested native size is clamped if the outer window would exceed the work area. Existing `--legacy`, `--mode`, `--results`, `--pattern`, `--precision`, `--frames`, `--autostart` and `--screenshot` remain. `--results` aliases Model Comparison.

Space pauses/resumes, R resets, B/O/I/L select controllers, 1–4 select motion, Tab cycles pages, F11 toggles fullscreen. Dropdowns and header navigation are clickable.

An explicitly offscreen capture uses the same renderer without claiming native-display validation:

```text
python demo.py --capture-size 1920x1080 --page "Model Comparison" --screenshot comparison.png
```

## Source organization

`demo.py` is a compatible entry wrapper. `dashboard_app.py` owns events/CLI; `dashboard_session.py` separates unchanged simulation-session behavior from drawing; `dashboard_data.py` is a read-only presentation adapter; `dashboard_layout.py` computes responsive geometry; `dashboard_renderer.py` renders the four pages; `dashboard_window.py` handles native DPI/work-area/fullscreen behavior. The new checks and tests are in `dashboard_checks.py`, `check_stitch_redesign.py` and `tests/test_stitch_dashboard.py`.

`fetch_dashboard_fonts.py` is an optional one-time preparation helper, never invoked by the running app. Font assets must accompany the source when distributing the redesigned app.

## Executed tests and evidence

```text
python check_stitch_redesign.py
```

All checks passed:

- **26 unit tests:** 21 existing plus five new, no failures/errors.
- Four pages at 1280 x 720, 1366 x 768, 1920 x 1080 and 1256 x 624, with injected DPI 96/120/144/192: **64 layout combinations**. Text, buttons and panels fit; plots retain minimum usable dimensions.
- All four controller modes x four motions: **16 UI cases**, with actual dropdown mouse events, precision, speed, start/pause/resume/reset, study/motion filters and training study selection.
- Keyboard shortcuts, popup dismissal, resize/click mapping, episode completion, fullscreen button and F11/Escape restoration.
- Live metrics compared directly with backend values.
- **16 before/after behavior pairs x 360 steps:** identical observations, actions, camera positions, rewards and historical scores against the backed-up application.
- Native application launch, complete outer-window fit, actual 150% Windows scaling, fullscreen/restoration, exact client captures and dependency consistency.

New logs and JSON reports are isolated in `results/stitch_redesign/`. Existing verified evidence is not replaced or regenerated.

## Screenshots

| Resolution | Live Tracking | Model Comparison |
|---|---|---|
| 1280 x 720 native client | [Live](results/stitch_redesign/native_1280x720_live.png) | [Comparison](results/stitch_redesign/native_1280x720_comparison.png) |
| 1366 x 768 native client | [Live](results/stitch_redesign/native_1366x768_live.png) | [Comparison](results/stitch_redesign/native_1366x768_comparison.png) |
| 1920 x 1080 native fullscreen | [Live](results/stitch_redesign/native_fullscreen_live.png) | [Comparison](results/stitch_redesign/native_fullscreen_comparison.png) |

Native Analytics and Project Information captures are included alongside these. The 12 `render_*` captures cover all four pages at all requested sizes and are explicitly labelled **offscreen**, at 96 DPI. Metadata distinguishes native client/fullscreen evidence from renderer-only evidence. Live snapshot scores are real demo values, not benchmark claims.

## Remaining limitations

- Pygame font rasterization, synthetic title weight, vector icons and transitions are not pixel-identical to browser CSS/Material Symbols. Principal design tokens and fonts are reproduced; no frontend migration was needed.
- Dense layouts compact typography. Actual Windows 150% scaling was exercised; other DPI settings were geometry-tested, not physically configured.
- Native Linux/macOS and additional multi-monitor hardware were not exercised.
- Missing historical precision and nonexistent convergence data remain N/A. No new experiment populated them.
- Existing controller jitter, imperfect centring and statistical limitations remain unchanged.
- The previous submission ZIP was not rebuilt or replaced. This task delivers the current working source and its bundled assets.
