"""OpenCV HSV segmentation; red wraps around both ends of the hue scale."""
from dataclasses import dataclass
import cv2
import numpy as np


@dataclass(frozen=True)
class BallDetection:
    """Display geometry derived from the SAME accepted contour as the policy.

    Centre/radius retain the existing minEnclosingCircle calculation, so adding
    the bounding rectangle does not change observations used by trained agents.
    bbox is OpenCV's (left, top, width, height), with no visual padding.
    """
    center: tuple[float, float]
    radius: float
    bbox: tuple[int, int, int, int]


def detect_ball_details(frame):
    """Return contour-based geometry, or None; does not change segmentation."""
    if (not isinstance(frame, np.ndarray) or frame.dtype != np.uint8 or
            frame.ndim != 3 or frame.shape[2] != 3 or not frame.size):
        raise ValueError('Vision expects a nonempty uint8 BGR image with three channels')
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, np.array([0, 120, 80]), np.array([10, 255, 255]))
    mask |= cv2.inRange(hsv, np.array([170, 120, 80]), np.array([179, 255, 255]))
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    contour = max(contours, key=cv2.contourArea)
    if cv2.contourArea(contour) < 8:
        return None
    (x, y), radius = cv2.minEnclosingCircle(contour)
    bbox = tuple(int(value) for value in cv2.boundingRect(contour))
    return BallDetection((float(x), float(y)), float(radius), bbox)


def detect_ball(frame):
    """Backward-compatible controller API: identical (x, y, radius) or None."""
    detection = detect_ball_details(frame)
    if detection is None:
        return None
    return (*detection.center, detection.radius)
