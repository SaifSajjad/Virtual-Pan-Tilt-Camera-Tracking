# Demonstration and verification

Use Python **3.11**. From the extracted project folder, create and activate a virtual environment, then install `requirements.txt`. Activation commands for Windows and Linux/macOS are in README.md.

```text
python -m pip install -r requirements.txt
python demo.py
```

The existing working folder also has a ready environment; on Windows use `./.venv311/Scripts/python.exe demo.py`. The submission ZIP excludes virtual environments, so installation is required on a fresh computer.

For the viva:

1. Start with **Improved RL**, which remains the default after the bounded optimization study.
2. Select Slow, Fast, Circular or Random. Select Start, Pause, Resume or Reset.
3. Compare Baseline, Original RL and Improved RL. Controller changes replay the same demo seed and reset metrics.
4. Select 0.5x, 1x, 2x or 4x. Speed changes playback timing, not per-step physics or action size.
5. Open **Measured results**. Show Fresh test, Verified V2 and Original study. Scores are read from saved CSVs; they do not come from the current demo episode.
6. Efficiency trial is an experimental action-value margin. It did not satisfy the predeclared promotion gate; do not describe it as a newly trained superior agent.

Keyboard: Space pause/resume, R reset, B baseline, O original, I improved, 1–4 motion, Tab live/results, Escape exit. Resize the window to scale the interface; aspect ratio is preserved with letterboxing.

Verification:

```text
python -m unittest discover -s tests -v
python smoke_test.py
python improved_smoke_test.py
python demo.py --self-test
python replay.py --verify-sample
python verify_submission.py
```

`demo.py --self-test` uses SDL's dummy driver and writes new UI evidence under `results/submission_qa/`. `verify_submission.py` checks packaged inputs/models/metrics without requiring backup folders. Historical `verify_results.py` and `verify_improvements.py` are working-tree archive audits, not the portable release audit.

Replay one stored test path without regenerating it:

```text
python replay.py --controller "Improved RL" --seed 42 --pattern circular --trajectory-seed 4000000
```

The completed final test is frozen. Do not rerun optimization against its results or overwrite its outputs. A future experiment needs a new protocol, new validation/test seeds and a new output directory.
