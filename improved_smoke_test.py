"""Deterministic short training/persistence checks without replacing artifacts."""
from pathlib import Path
import tempfile
import cv2
import numpy as np
from improve import train, protocol
from improved_agent import ImprovedQLearningAgent
from environment import make_trajectory, PATTERNS
from evaluate import run_episode


def main():
    cv2.setNumThreads(1)
    candidate = protocol()['candidates'][-1]
    with tempfile.TemporaryDirectory() as directory:
        first, logs, _ = train(42, candidate, 8, 80, Path(directory)/'first')
        second, repeat, _ = train(42, candidate, 8, 80, Path(directory)/'repeat')
        np.testing.assert_array_equal(first.q, second.q)
        assert logs == repeat
        assert first.visits.sum() == 640
        restored = ImprovedQLearningAgent.load(Path(directory)/'first'/'q_seed42_ep8.npz')
        np.testing.assert_array_equal(first.q, restored.q)
        for pattern in PATTERNS:
            metrics, _ = run_episode(restored, make_trajectory(pattern, 888888, 80))
            assert all(np.isfinite(v) for v in metrics.values())
    print('Improved smoke test passed: deterministic training, save/load, all four patterns.')


if __name__ == '__main__':
    main()
