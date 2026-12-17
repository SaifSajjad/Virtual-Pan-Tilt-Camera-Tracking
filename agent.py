"""Tabular Q-learning implemented directly with NumPy."""
from pathlib import Path
import json
import numpy as np

# Nine bins per error axis, three per motion axis, and one lost state.
ERROR_EDGES = np.array([-100, -50, -24, -8, 8, 24, 50, 100])
STATE_COUNT = 9*9*3*3 + 1
LOST_STATE = STATE_COUNT-1


def encode_state(observation):
    if not observation.detected:
        return LOST_STATE
    x, y = np.searchsorted(ERROR_EDGES, observation.error, side="right")
    vx, vy = np.searchsorted([-1.5, 1.5], observation.motion, side="right")
    return int(((x*9+y)*3+vx)*3+vy)


class QLearningAgent:
    def __init__(self, alpha=.1, gamma=.95, seed=42):
        self.alpha, self.gamma = alpha, gamma
        self.rng = np.random.default_rng(seed)
        self.q = np.zeros((STATE_COUNT, 5), dtype=np.float64)
        self.visits = np.zeros((STATE_COUNT, 5), dtype=np.int64)

    def act(self, observation, epsilon=0.):
        state = encode_state(observation)
        if self.rng.random() < epsilon:
            return int(self.rng.integers(5))
        # Deterministic ties at evaluation; training explores tied actions.
        if epsilon > 0:
            choices = np.flatnonzero(self.q[state] == self.q[state].max())
            return int(self.rng.choice(choices))
        return int(np.argmax(self.q[state]))

    def update(self, observation, action, reward, next_observation, done):
        state, next_state = encode_state(observation), encode_state(next_observation)
        target = reward if done else reward+self.gamma*np.max(self.q[next_state])
        self.q[state, action] += self.alpha*(target-self.q[state, action])
        self.visits[state, action] += 1

    def save(self, path, metadata):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, q=self.q, visits=self.visits,
                            metadata=json.dumps(metadata), alpha=self.alpha,
                            gamma=self.gamma, schema_version=1)

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as data:
            if int(data['schema_version']) != 1 or data['q'].shape != (STATE_COUNT, 5):
                raise ValueError("Incompatible Q-table")
            agent = cls(float(data['alpha']), float(data['gamma']))
            agent.q = data['q'].copy()
            agent.visits = data['visits'].copy()
            if (not np.isfinite(agent.q).all() or agent.visits.shape != agent.q.shape or
                    not np.issubdtype(agent.visits.dtype, np.integer) or np.any(agent.visits < 0) or
                    not 0 < agent.alpha <= 1 or not 0 <= agent.gamma < 1):
                raise ValueError('Invalid Q-table values or training parameters')
        return agent
