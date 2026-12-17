"""Proportional feedback with a deadband and the same five discrete actions."""
import numpy as np
from environment import ACTION_DELTAS


class ProportionalController:
    def __init__(self, gain=.4, deadband=8.):
        self.gain, self.deadband = gain, deadband

    def act(self, observation):
        if not observation.detected:
            return 0
        if np.max(np.abs(observation.error)) <= self.deadband:
            return 0
        # Desired continuous camera velocity, in pixels per simulation step.
        command = self.gain*observation.error
        # Quantize to the closest of the five permitted velocity vectors.
        # A command smaller than half a camera step can quantize to stay.
        distances = np.sum((ACTION_DELTAS-command)**2, axis=1)
        return int(np.argmin(distances))
