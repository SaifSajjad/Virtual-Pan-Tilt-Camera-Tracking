"""Tests of the improved state/action symmetry and reward bookkeeping."""
import unittest
import tempfile
from pathlib import Path
import numpy as np
from environment import Observation, TrackingEnvironment, ACTION_DELTAS
from improved_agent import (ImprovedQLearningAgent, encode, correction,
                            learning_reward, potential, ERROR_EDGES)


class ImprovedTests(unittest.TestCase):
    def test_compensation_all_actions_and_reacquisition(self):
        for action in range(5):
            env = TrackingEnvironment(trajectory=[[400, 300], [403, 296]])
            obs, _, _, _ = env.step(action)
            np.testing.assert_allclose(obs.motion, [3, -4], atol=.01)
        env = TrackingEnvironment(trajectory=[[400, 300], [10, 10], [404, 306]])
        env.step(0)
        obs, _, _, _ = env.step(2)
        np.testing.assert_allclose(obs.motion, [2, 3], atol=.01)
        env = TrackingEnvironment(trajectory=[[550, 400], [553, 404]])
        env.camera[:] = [400, 300]
        obs, _, _, _ = env.step(4)  # Down command is blocked; use actual camera pose.
        np.testing.assert_allclose(obs.motion, [3, 4], atol=.01)

    def test_boundary_correction_and_centre_bins(self):
        obs = Observation(True, np.array([-120., 80.]), np.zeros(2), np.array([0, 300]))
        np.testing.assert_array_equal(correction(obs), [0, 0])
        self.assertTrue(np.allclose(ERROR_EDGES[:3], [2, 6, 12]))

    def test_action_maps_are_permutations_and_reflect(self):
        for x in (-30, 0, 30):
            for y in (-50, 0, 50):
                obs = Observation(True, np.array([x, y]), np.array([3., -2.]), np.array([200, 150]))
                _, mapping = encode(obs)
                self.assertEqual(sorted(mapping), list(range(5)))
        a = Observation(True, np.array([30., 10.]), np.array([3., -2.]))
        b = Observation(True, np.array([-30., 10.]), np.array([-3., -2.]))
        sa, ma = encode(a)
        sb, mb = encode(b)
        self.assertEqual(sa, sb)
        self.assertEqual(ma[2], 2)
        self.assertEqual(mb[2], 1)

    def test_terminal_shaping_and_q_update(self):
        obs = Observation(True, np.array([24., 0]), np.zeros(2))
        nxt = Observation(True, np.array([12., 0]), np.zeros(2))
        self.assertEqual(learning_reward(1., obs, nxt, True, .9, 1.), 3.)
        self.assertAlmostEqual(learning_reward(1., obs, nxt, False, .9, 1.), 2.1)
        self.assertEqual(learning_reward(1., obs, nxt, False, .9, 0.), 1.)
        agent = ImprovedQLearningAgent(alpha=.1)
        state, mapping = encode(obs)
        agent.update(obs, int(mapping[2]), 2., nxt, True)
        self.assertAlmostEqual(agent.q[state, 2], .2)
        self.assertEqual(agent.visits.sum(), 1)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'test.npz'
            agent.save(path, {'test': True})
            restored = ImprovedQLearningAgent.load(path)
            np.testing.assert_array_equal(agent.q, restored.q)
            self.assertEqual(restored.act(obs), agent.act(obs))

    def test_shaping_telescopes_with_terminal_zero(self):
        observations = [Observation(True, np.array([x, 0.]), np.zeros(2)) for x in (36, 24, 12, 6)]
        gamma = .9
        total = 0.
        for t in range(3):
            shaped = learning_reward(0., observations[t], observations[t+1], t == 2, gamma, 1.)
            total += gamma**t*shaped
        self.assertAlmostEqual(total, -potential(observations[0]))


if __name__ == '__main__':
    unittest.main()
