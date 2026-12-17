"""Exercise train/save/load/evaluate without replacing full experiment outputs."""
from pathlib import Path
import tempfile
import numpy as np
from train import train_one
from agent import QLearningAgent
from baseline import ProportionalController
from environment import make_trajectory, PATTERNS
from evaluate import run_episode


def main():
    agent, logs = train_one(42, episodes=8, steps=80, output=False)
    assert len(logs) == 8 and agent.visits.sum() == 640
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory)/'smoke.npz'
        agent.save(path, {'smoke': True})
        restored = QLearningAgent.load(path)
        np.testing.assert_array_equal(agent.q, restored.q)
        for pattern in PATTERNS:
            trajectory = make_trajectory(pattern, 1000099, 80)
            for controller in (restored, ProportionalController()):
                metrics, _ = run_episode(controller, trajectory)
                assert all(np.isfinite(v) for v in metrics.values())
                assert 0 <= metrics['loss_rate'] <= 1
    print('Smoke test passed: training, persistence, both controllers, four patterns.')


if __name__ == '__main__':
    main()
