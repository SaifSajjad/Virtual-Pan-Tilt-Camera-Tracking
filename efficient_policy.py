"""Disclosed policy-level movement cost applied to frozen Q-values.

No retraining, action masking, speed change, baseline fallback or target oracle.
All five actions remain possible. A nonnegative margin simply favours stay when
its Q-value is close to the best moving Q-value. This changes the policy and must
be evaluated as a separate controller, not silently labelled as plain Q-learning.
"""
import numpy as np
from improved_agent import encode


class EfficientPolicy:
    def __init__(self, agent, margin=.1):
        if not np.isfinite(margin) or margin < 0:
            raise ValueError('Movement margin must be finite and nonnegative')
        self.agent, self.margin = agent, float(margin)

    def act(self, observation):
        state, mapping = encode(observation, self.agent.lead, self.agent.reachable)
        values = self.agent.q[state].copy()
        values[1:] -= self.margin
        return int(mapping[int(np.argmax(values))])
