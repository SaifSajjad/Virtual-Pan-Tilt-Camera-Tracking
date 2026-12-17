"""Deterministic synthetic world and a single translating virtual camera."""
from dataclasses import dataclass
import cv2
import numpy as np

ACTION_NAMES = ("stay", "left", "right", "up", "down")
ACTION_DELTAS = np.array(((0, 0), (-12, 0), (12, 0), (0, -12), (0, 12)))
PATTERNS = ("slow", "fast", "circular", "random")
# Reuse an immutable background; every observation still runs full HSV detection.
CAMERA_BACKGROUND = np.full((300, 400, 3), (30, 24, 20), np.uint8)
CAMERA_BACKGROUND.flags.writeable = False


def make_trajectory(pattern, seed, steps):
    """Precompute motion independently of all controller actions."""
    if pattern not in PATTERNS:
        raise ValueError(f"Unknown pattern: {pattern}")
    rng = np.random.default_rng(seed)
    position = np.array([400., 300.]) + rng.uniform(-60, 60, 2)
    angle = rng.uniform(0, 2 * np.pi)
    velocity = np.array([np.cos(angle), np.sin(angle)])
    velocity *= 3 if pattern == "slow" else 8
    phase = rng.uniform(0, 2 * np.pi)
    path = []
    for t in range(steps + 1):
        if pattern == "circular":
            # Start near the centre, then smoothly expand into an ellipse.
            ramp = min(t / 60., 1.)
            position = np.array([400 + 265*ramp*np.cos(phase+t*.027),
                                 300 + 195*ramp*np.sin(phase+t*.027)])
        elif t:
            if pattern == "random" and t % 20 == 0:
                angle = rng.uniform(0, 2*np.pi)
                velocity = rng.uniform(3, 9)*np.array([np.cos(angle), np.sin(angle)])
            position += velocity
            for axis, upper in enumerate((786, 586)):
                if position[axis] < 14 or position[axis] > upper:
                    position[axis] = np.clip(position[axis], 14, upper)
                    velocity[axis] *= -1
        path.append(position.copy())
    return np.array(path)


@dataclass
class Observation:
    detected: bool
    error: np.ndarray
    motion: np.ndarray
    # Camera position is known proprioception, available equally to both modes.
    # It is never the simulator's hidden target position.
    camera: np.ndarray | None = None


class TrackingEnvironment:
    width, height = 800, 600
    camera_width, camera_height = 400, 300
    radius = 12
    success_radius = 40

    def __init__(self, pattern="slow", seed=42, steps=360, trajectory=None):
        self.pattern, self.seed = pattern, seed
        self.trajectory = (make_trajectory(pattern, seed, steps) if trajectory is None
                           else np.array(trajectory, dtype=float, copy=True))
        if (self.trajectory.ndim != 2 or self.trajectory.shape[1] != 2 or
                len(self.trajectory) < 2 or not np.isfinite(self.trajectory).all()):
            raise ValueError("A trajectory needs at least two finite (x, y) positions")
        self.steps = len(self.trajectory)-1
        self.reset()

    def reset(self):
        self.camera = np.array([200, 150], dtype=int)
        self.t = 0
        self.last_world_detection = None
        self.last_detection_time = None
        self.observation = self.observe()
        return self.observation

    @property
    def ball(self):
        return self.trajectory[self.t]

    def frame(self):
        """BGR camera image. No world coordinates are given to the detector."""
        frame = CAMERA_BACKGROUND.copy()
        center = np.rint(self.ball-self.camera).astype(int)
        cv2.circle(frame, tuple(center), self.radius, (0, 0, 255), -1)
        return frame

    def world_frame(self):
        """Overview for human visualization only; never used by controllers."""
        frame = np.full((600, 800, 3), (30, 24, 20), np.uint8)
        for x in range(0, 800, 50):
            cv2.line(frame, (x, 0), (x, 599), (44, 37, 30))
        for y in range(0, 600, 50):
            cv2.line(frame, (0, y), (799, y), (44, 37, 30))
        cv2.circle(frame, tuple(np.rint(self.ball).astype(int)), self.radius, (0, 0, 255), -1)
        return frame

    def observe(self):
        from vision import detect_ball
        detection = detect_ball(self.frame())
        if detection is None:
            return Observation(False, np.zeros(2), np.zeros(2), self.camera.copy())
        center = np.array(detection[:2])
        world = center + self.camera
        motion = np.zeros(2)
        if self.last_world_detection is not None and self.t > self.last_detection_time:
            motion = (world-self.last_world_detection)/(self.t-self.last_detection_time)
        self.last_world_detection = world
        self.last_detection_time = self.t
        return Observation(True, center-np.array([200, 150]), motion, self.camera.copy())

    def step(self, action):
        if not 0 <= action < 5:
            raise ValueError("Action must be an integer from 0 to 4")
        if self.t >= self.steps:
            raise RuntimeError("Episode finished; call reset()")
        previous = self.camera.copy()
        self.camera = np.clip(self.camera+ACTION_DELTAS[action], [0, 0], [400, 300])
        moved = bool(np.any(self.camera != previous))
        self.t += 1
        self.observation = self.observe()
        # Ground truth is used only for scoring, never as a controller input.
        error = float(np.linalg.norm(self.ball-(self.camera+[200, 150])))
        visible = self.observation.detected
        reward = (1- min(error/250, 2) if visible else -3.)
        reward += .5 if visible and error <= self.success_radius else 0
        reward -= .08 * (action != 0)  # Also penalizes futile boundary commands.
        info = dict(error_px=error, success=visible and error <= self.success_radius,
                    lost=not visible, movements=int(moved), move_commands=int(action != 0),
                    reward=float(reward))
        return self.observation, float(reward), self.t == self.steps, info
