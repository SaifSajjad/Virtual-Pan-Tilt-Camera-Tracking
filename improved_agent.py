"""A small symmetry-shared Q-table using fine, reachable tracking errors.

This is still manual tabular Q-learning. Reflection/axis sharing reduce sample
cost; the policy never calls the proportional controller or reads hidden truth.
"""
import json
from pathlib import Path
import numpy as np

ERROR_EDGES = np.array([2., 6., 12., 24., 48., 96.])
MOTION_EDGES = np.array([-6., -1.5, 1.5, 6.])
STATE_COUNT = 7*7*5*5 + 1
LOST_STATE = STATE_COUNT-1
# Maps canonical actions back to the shared physical action set.
DELTAS = ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1))


def correction(observation, lead=0., reachable=True):
    """Estimate desired camera displacement from vision and known camera pose."""
    error = observation.error + lead*observation.motion
    if reachable and observation.camera is not None:
        error = np.clip(error, -observation.camera, np.array([400, 300])-observation.camera)
    return error


def encode(observation, lead=1., reachable=True):
    """Canonicalize reflections and axis order, returning state and action map.

    Error magnitudes are nonnegative; the largest-error axis is first.
    Velocity components undergo the SAME transform, preserving their signs
    relative to error. Inverse action mapping preserves physical capabilities.
    """
    if not observation.detected:
        return LOST_STATE, np.arange(5)
    error = correction(observation, lead, reachable)
    axes = np.array([0, 1]) if abs(error[0]) >= abs(error[1]) else np.array([1, 0])
    signs = np.where(error[axes] < 0, -1, 1)
    magnitudes = np.abs(error[axes])
    velocity = observation.motion[axes]*signs
    ex, ey = np.searchsorted(ERROR_EDGES, magnitudes, side='right')
    vx, vy = np.searchsorted(MOTION_EDGES, velocity, side='right')
    state = int(((ex*7+ey)*5+vx)*5+vy)
    mapping = [0]
    for dx, dy in DELTAS[1:]:
        canonical_axis = 0 if dx else 1
        world_axis = axes[canonical_axis]
        direction = (dx or dy)*signs[canonical_axis]
        mapping.append((2 if direction > 0 else 1) if world_axis == 0 else
                       (4 if direction > 0 else 3))
    return state, np.array(mapping)


class ImprovedQLearningAgent:
    schema_version = 2

    def __init__(self, alpha=.1, gamma=.9, seed=42, lead=1., reachable=True):
        self.alpha, self.gamma = alpha, gamma
        self.lead, self.reachable = lead, reachable
        self.rng = np.random.default_rng(seed)
        self.q = np.zeros((STATE_COUNT, 5), dtype=np.float64)
        self.visits = np.zeros_like(self.q, dtype=np.int64)

    def act(self, observation, epsilon=0.):
        state, mapping = encode(observation, self.lead, self.reachable)
        if self.rng.random() < epsilon:
            canonical_action = int(self.rng.integers(5))
        elif epsilon:
            choices = np.flatnonzero(self.q[state] == np.max(self.q[state]))
            canonical_action = int(self.rng.choice(choices))
        else:
            canonical_action = int(np.argmax(self.q[state]))
        return int(mapping[canonical_action])

    def update(self, observation, action, reward, next_observation, done):
        state, mapping = encode(observation, self.lead, self.reachable)
        next_state, _ = encode(next_observation, self.lead, self.reachable)
        canonical_action = int(np.flatnonzero(mapping == action)[0])
        target = reward if done else reward+self.gamma*np.max(self.q[next_state])
        self.q[state, canonical_action] += self.alpha*(target-self.q[state, canonical_action])
        self.visits[state, canonical_action] += 1

    def save(self, path, metadata):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, q=self.q, visits=self.visits,
                            alpha=self.alpha, gamma=self.gamma, lead=self.lead,
                            reachable=self.reachable, schema_version=self.schema_version,
                            metadata=json.dumps(metadata))

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as data:
            if int(data['schema_version']) != 2 or data['q'].shape != (STATE_COUNT, 5):
                raise ValueError('Incompatible improved Q-table')
            agent = cls(float(data['alpha']), float(data['gamma']),
                        lead=float(data['lead']), reachable=bool(data['reachable']))
            agent.q, agent.visits = data['q'].copy(), data['visits'].copy()
            if (not np.isfinite(agent.q).all() or agent.visits.shape != agent.q.shape or
                    not np.issubdtype(agent.visits.dtype, np.integer) or np.any(agent.visits < 0) or
                    not 0 < agent.alpha <= 1 or not 0 <= agent.gamma < 1 or
                    not np.isfinite(agent.lead)):
                raise ValueError('Invalid improved Q-table values or training parameters')
        return agent


def potential(observation):
    """Distance potential uses only present vision and camera pose, no future path."""
    if not observation.detected:
        return -30.
    return -float(np.linalg.norm(correction(observation, lead=0., reachable=True)))/12.


def learning_reward(base_reward, observation, next_observation, done, gamma, shaping):
    """Potential-based shaping; terminal potential MUST be zero.

    The benchmark reward in environment.py is never changed. Training logs keep
    both returns. Policy-invariance theory applies to a fully observed MDP;
    our discretized observations remain approximate, so validation is essential.
    """
    if not shaping:
        return base_reward
    future = 0. if done else potential(next_observation)
    return base_reward + shaping*(gamma*future-potential(observation))
