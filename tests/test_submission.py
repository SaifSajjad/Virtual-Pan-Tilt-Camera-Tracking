"""New replay, controller, data validation and portable hash regression tests."""
import csv
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
from trajectories import canonical_hash, save_suite, load_suite
from improved_agent import ImprovedQLearningAgent, encode
from efficient_policy import EfficientPolicy
from environment import Observation, TrackingEnvironment
from ui_data import read_results, METRICS
from vision import detect_ball


class SubmissionTests(unittest.TestCase):
    def test_hash_is_endian_independent(self):
        points = np.array([[100.25, 200.5], [102., 202.]])
        self.assertEqual(canonical_hash(points.astype('>f8')), canonical_hash(points.astype('<f8')))
        changed = points.copy()
        changed[0, 0] += .01
        self.assertNotEqual(canonical_hash(points), canonical_hash(changed))

    def test_saved_replay_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'paths.npz'
            save_suite(path, [999], 20)
            manifest, paths = load_suite(path)
            self.assertEqual(len(paths), 4)
            with self.assertRaises(FileExistsError):
                save_suite(path, [999], 20)
            points = paths['random_999']
            self.assertFalse(points.flags.writeable)
            a, b = TrackingEnvironment(trajectory=points), TrackingEnvironment(trajectory=points)
            for _ in range(20):
                self.assertEqual(a.step(0)[3], b.step(0)[3])
            with np.load(path, allow_pickle=False) as stored:
                changed = {key: stored[key].copy() for key in stored.files}
            changed['random_999'][0, 0] += 1
            corrupt = Path(directory)/'corrupt.npz'
            np.savez_compressed(corrupt, **changed)
            with self.assertRaises(ValueError):
                load_suite(corrupt)

    def test_disclosed_margin_is_policy_only(self):
        agent = ImprovedQLearningAgent()
        obs = Observation(True, np.array([-20., 8.]), np.array([2., 0]), np.array([200, 150]))
        state, mapping = encode(obs)
        agent.q[state, 2] = 1.
        agent.q[state, 0] = .9
        before = agent.q.copy()
        self.assertEqual(EfficientPolicy(agent, 0).act(obs), agent.act(obs))
        self.assertEqual(EfficientPolicy(agent, .2).act(obs), 0)
        np.testing.assert_array_equal(before, agent.q)
        self.assertEqual(int(mapping[2]), agent.act(obs))
        with self.assertRaises(ValueError):
            EfficientPolicy(agent, -1)

    def test_model_validation_rejects_nonfinite(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'bad.npz'
            agent = ImprovedQLearningAgent()
            agent.q[0, 0] = np.nan
            agent.save(path, {})
            with self.assertRaises(ValueError):
                ImprovedQLearningAgent.load(path)

    def test_results_and_bad_images_are_explicit_errors(self):
        for frame in (None, np.zeros((3, 3), np.uint8), np.zeros((3, 3, 3), float)):
            with self.assertRaises(ValueError):
                detect_ball(frame)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'results.csv'
            row = dict(controller='Measured', pattern='all')
            for metric in METRICS:
                row[metric], row[metric+'_std'] = .1, .02
            with path.open('w', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=row)
                writer.writeheader()
                writer.writerow(row)
            self.assertEqual(read_results(path)[0]['loss_rate'], .1)
            path.write_text('controller,pattern\nMissing,all\n')
            with self.assertRaises(KeyError):
                read_results(path)


if __name__ == '__main__':
    unittest.main()
