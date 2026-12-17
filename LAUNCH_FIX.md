# Launch and native-window diagnostic repair

## Root cause and scope

Two project folders existed. The maintained workspace,
`C:\Users\jamsh\Documents\ChatGPT\RL project`, has the Stitch interface:
`demo.py -> dashboard_app.py -> dashboard_renderer.py`.
The other folder, `C:\Users\jamsh\Documents\RL Project`, still had an inline
legacy `demo.py` (23,996 bytes), a fixed 1440 x 1000 drawing canvas, a default
1280 x 889 window, and no F11 handler. Its separate batch launcher ran that
legacy implementation. This is a confirmed alternate path to the reported old
interface, clipping and absent fullscreen handling. No running process from the
user's earlier launch was available, so that past launch cannot be proved.

The literal command `..venv311\Scripts\python.exe demo.py` does not resolve to an
existing interpreter here. The tested PowerShell command is:

```powershell
Set-Location 'C:\Users\jamsh\Documents\ChatGPT\RL project'
.\.venv311\Scripts\python.exe demo.py
```

## Changes

- Backed up both launch implementations under `archive/launch_path_fix/` before
  editing them. `protected_sha256.json` records 190 existing protected files.
- Current `demo.py` explicitly resolves its own project import path.
- Current `run_demo.bat` selects the local interpreter and absolute entry point,
  anchors the working directory, forwards arguments and preserves exit status.
- The older folder's `demo.py` and `run_demo.bat` now forward to this workspace.
  The original legacy source remains in the backup.
- `dashboard_app.py` uses a distinctive `Stitch HUD` native title, guards F11
  against repeated keydown toggles, releases the guard on keyup/focus loss, and
  routes the fullscreen button before open-selector dismissal. Escape restores
  windowed mode before considering application exit.
- `launch_support.py` writes local per-process launch metadata and selected
  native input events to `results/launch_diagnostics/`. These identify the actual
  interpreter, entry point, renderer, desktop geometry and received input.
- Added three fullscreen event-routing regression tests. No UI redesign,
  controller changes, training or changes to recorded scientific results.

## Verification and evidence

- All **29 unit tests passed** (26 existing plus 3 new). See
  `results/launch_diagnostics/unit_tests.txt`.
- Existing full interface checks passed for **16 controller/motion combinations**,
  all four precision options, speeds, pause/resume/reset, navigation, recorded
  data selectors and backend metric agreement. These are programmatic event
  tests, not physical keyboard evidence. Outputs were redirected to the new
  diagnostics directory to preserve the earlier verification files.
- Behavior comparison passed for **16 controller/motion pairs**, 360 steps each,
  with identical observations, actions, camera positions and metric records
  against the saved pre-redesign implementation. 144 historical artifacts were
  also checked by that existing audit.
- SHA-256 verification found **zero changes in 190 protected files**, including
  models, recorded results and simulator/controller source.
- Current batch launch, old-folder batch launch and old-folder direct Python
  launch each ran successfully for two native frames and selected the current
  Stitch build. Per-process launch JSON provides the resolved paths.
- The actual native application was launched with the command above (PID 21112;
  Windows display driver). Desktop: 1920 x 1080 physical pixels, work area
  1920 x 1008, DPI 144 (150%). The existing DPI-aware work-area fitting code was
  retained; it already measures window decorations and clamps restored windows.
- Physically clicked the fullscreen button to enter 1920 x 1080 borderless
  fullscreen and clicked it again to restore. All four navigation pages were
  physically opened and inspected. Native maximize generated a real resize event
  and a fitted 1890 x 944 client. The complete live title, graph, progress bar and
  metric cards were visible in the native captures, including after resize.
- Native screenshots are Windows window captures, not offscreen Pygame renders:
  [Fullscreen live dashboard](results/launch_diagnostics/actual_native_fullscreen.png),
  [Model comparison](results/launch_diagnostics/actual_native_comparison.png),
  [Resized live dashboard](results/launch_diagnostics/actual_native_resized_live.png).
  The computer-use tool returns DPI-scaled image dimensions; these are not claims
  of three separate physical display resolutions.

## Remaining physical keyboard check

The native automation tool's F11/Escape/Space attempts produced **no Pygame
keydown/keyup events**; mouse actions did produce real native events. Consequently
the event-handler tests pass and the native fullscreen button is verified, but
physical F11/Escape verification remains pending a manual keyboard check. This is
not reported as a successful physical keyboard test. The app remains open for
that check; input evidence is in `results/launch_diagnostics/events_21112.jsonl`.

Only the available 1920 x 1080 display at 150% scaling was physically inspected in
this repair. Existing layout tests cover 1280 x 720, 1366 x 768 and 1920 x 1080 at
96/120/144/192 DPI; those checks do not establish physical execution on additional
monitors or display settings.
