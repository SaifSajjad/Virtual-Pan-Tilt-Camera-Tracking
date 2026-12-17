"""Step 1 geometry and measurement checks; no policy training."""
import unittest
import cv2
import numpy as np
from environment import TrackingEnvironment
from vision import detect_ball, detect_ball_details
from precision import (PRECISION_OPTIONS, DEFAULT_PRECISION, precision_rate,
                       validate_precision, detected_errors, image_rect_to_view)


class PrecisionStep1Tests(unittest.TestCase):
    def test_tight_contour_box_has_no_padding(self):
        frame = np.zeros((300, 400, 3), np.uint8)
        cv2.circle(frame, (123, 87), 12, (0, 0, 255), -1)
        result = detect_ball_details(frame)
        self.assertEqual(result.bbox, (111, 75, 25, 25))
        self.assertEqual(detect_ball(frame), (*result.center, result.radius))
        # A partially clipped target is bounded by its VISIBLE contour, not an inferred circle.
        frame[:] = 0
        cv2.circle(frame, (0, 0), 12, (0, 0, 255), -1)
        result = detect_ball_details(frame)
        self.assertEqual(result.bbox, (0, 0, 13, 13))

    def test_bounding_box_uses_actual_irregular_contour(self):
        frame = np.zeros((300, 400, 3), np.uint8)
        polygon = np.array([[100, 100], [139, 100], [125, 109], [100, 119]], np.int32)
        cv2.fillPoly(frame, [polygon], (0, 0, 255))
        ys, xs = np.where(frame[:, :, 2] == 255)
        result = detect_ball_details(frame)
        self.assertEqual(result.bbox, (int(xs.min()), int(ys.min()),
                                       int(xs.max()-xs.min()+1), int(ys.max()-ys.min()+1)))

    def test_precision_metrics_are_separate_and_monotonic(self):
        infos = [dict(error_px=e, lost=lost) for e, lost in
                 [(15, False), (20, False), (30, False), (40, False), (5, True), (41, False)]]
        unchanged = [i.copy() for i in infos]
        rates = [precision_rate(infos, t) for t in PRECISION_OPTIONS]
        np.testing.assert_allclose(rates, [1/6, 2/6, 3/6, 4/6])
        self.assertEqual(infos, unchanged)
        self.assertEqual(rates, sorted(rates))
        self.assertIsNone(precision_rate([], DEFAULT_PRECISION))
        with self.assertRaises(ValueError):
            validate_precision(25)

    def test_signed_unquantized_visual_errors_and_lost_target(self):
        frame = np.zeros((300, 400, 3), np.uint8)
        cv2.circle(frame, (203, 146), 12, (0, 0, 255), -1)
        np.testing.assert_allclose(detected_errors(detect_ball_details(frame)), [3, -4, 5])
        self.assertIsNone(detected_errors(None))
        self.assertIsNone(detect_ball_details(np.zeros_like(frame)))

    def test_display_rect_scales_edges_and_does_not_change_camera(self):
        self.assertEqual(image_rect_to_view((111, 75, 25, 25), (936, 258, 480, 360)),
                         (1069, 348, 30, 30))
        env = TrackingEnvironment(steps=2)
        self.assertEqual((env.camera_width, env.camera_height), (400, 300))
        self.assertEqual(env.success_radius, 40)
        obs, _, _, info = env.step(0)
        self.assertEqual(info['success'], obs.detected and info['error_px'] <= 40)


if __name__ == '__main__':
    unittest.main()
