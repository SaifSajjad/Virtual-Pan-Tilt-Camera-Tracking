"""Small deterministic regression tests. Run: python -m unittest discover -s tests."""
import unittest
import cv2
import numpy as np
from environment import TrackingEnvironment, make_trajectory
from vision import detect_ball
from agent import QLearningAgent, encode_state, LOST_STATE
from baseline import ProportionalController
from environment import Observation


class EnvironmentVisionTests(unittest.TestCase):
    def test_bounds_and_determinism(self):
        for pattern in ("slow", "fast", "circular", "random"):
            a = make_trajectory(pattern, 999, 500)
            np.testing.assert_array_equal(a, make_trajectory(pattern, 999, 500))
            self.assertTrue(np.all(a >= [14, 14]))
            self.assertTrue(np.all(a <= [786, 586]))
        env = TrackingEnvironment(steps=80)
        for _ in range(80):
            env.step(1)
        self.assertEqual(env.camera[0], 0)
        self.assertEqual(env.frame().shape, (300, 400, 3))
        for action, axis, expected in ((2, 0, 400), (3, 1, 0), (4, 1, 300)):
            env = TrackingEnvironment(steps=80)
            for _ in range(80):
                env.step(action)
            self.assertEqual(env.camera[axis], expected)

    def test_detector_and_loss(self):
        frame = np.zeros((300, 400, 3), np.uint8)
        self.assertIsNone(detect_ball(frame))
        cv2.circle(frame, (123, 87), 12, (0, 0, 255), -1)
        np.testing.assert_allclose(detect_ball(frame)[:2], (123, 87), atol=.1)
        frame[:] = 0
        cv2.circle(frame, (123, 87), 12, (255, 0, 0), -1)
        self.assertIsNone(detect_ball(frame))
        env = TrackingEnvironment(trajectory=[[400, 300], [20, 20]])
        _, reward, done, info = env.step(0)
        self.assertTrue(done)
        self.assertTrue(info['lost'])
        self.assertLess(reward, 0)

    def test_red_hue_wrap_and_reward(self):
        hsv = np.zeros((300, 400, 3), np.uint8)
        cv2.circle(hsv, (200, 150), 12, (179, 255, 255), -1)
        self.assertIsNotNone(detect_ball(cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)))
        env = TrackingEnvironment(trajectory=[[400, 300], [400, 300]])
        _, reward, _, info = env.step(0)
        self.assertAlmostEqual(reward, 1.5)
        self.assertTrue(info['success'])
        env.reset()
        _, reward, _, info = env.step(2)
        self.assertAlmostEqual(reward, 1-12/250+.5-.08)
        self.assertEqual(info['movements'], 1)

    def test_motion_compensates_camera(self):
        env = TrackingEnvironment(trajectory=[[400, 300], [403, 304]])
        obs, _, _, _ = env.step(2)
        np.testing.assert_allclose(obs.motion, [3, 4], atol=.1)

    def test_q_update_and_baseline(self):
        agent = QLearningAgent(alpha=.5)
        obs = Observation(True, np.array([80., 0]), np.zeros(2))
        agent.update(obs, 2, 2., obs, True)
        self.assertEqual(agent.q[encode_state(obs), 2], 1.)
        agent.update(obs, 2, 2., obs, False)
        self.assertAlmostEqual(agent.q[encode_state(obs), 2], 1.975)
        self.assertEqual(agent.act(obs), 2)
        self.assertEqual(ProportionalController().act(obs), 2)
        moderate = Observation(True, np.array([30., 0]), np.zeros(2))
        self.assertEqual(ProportionalController(gain=.1).act(moderate), 0)
        self.assertEqual(ProportionalController(gain=.4).act(moderate), 2)
        self.assertEqual(encode_state(Observation(False, np.zeros(2), np.zeros(2))), LOST_STATE)

    def test_controller_cannot_change_trajectory(self):
        a = TrackingEnvironment('random', 101, 80)
        b = TrackingEnvironment('random', 101, 80)
        for _ in range(80):
            a.step(1)
            b.step(4)
            np.testing.assert_array_equal(a.ball, b.ball)


if __name__ == '__main__':
    unittest.main()
