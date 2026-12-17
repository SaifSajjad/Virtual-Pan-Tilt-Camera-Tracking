"""Presentation/session state. Controllers and environment are imported unchanged."""
import numpy as np
from common import summarize
from environment import TrackingEnvironment, ACTION_NAMES
from ui_data import load_controllers
from vision import detect_ball_details
from precision import DEFAULT_PRECISION, validate_precision, precision_rate, detected_errors

PAGES = ('Live Tracking', 'Performance Analytics', 'Model Comparison', 'Project Information')
MODE_LABELS = {'Efficient RL': 'Efficiency Trial'}


class SimulationSession:
    def __init__(self, prefer_improved=True, precision_tolerance=DEFAULT_PRECISION):
        self.controllers, self.model_errors, default = load_controllers()
        self.mode = default if prefer_improved else 'Original RL'
        if self.mode not in self.controllers:
            self.mode = 'Baseline'
        self.pattern, self.speed = 'slow', 1.
        self.precision_tolerance = validate_precision(precision_tolerance)
        self.page = PAGES[0]
        self.reset()

    def reset(self):
        self.env = TrackingEnvironment(self.pattern, 900001, steps=900)
        self.infos, self.action, self.actual_delta = [], 0, np.zeros(2)
        self.running, self.accumulator = False, 0.
        self.status = 'Ready. Controls change the demo only; no online learning.'

    def command(self, name):
        if name.startswith('mode_'):
            mode = name[5:]
            if mode not in self.controllers:
                self.status = self.model_errors.get(mode, 'Controller unavailable')
                return
            self.mode = mode
            self.reset()
        elif name.startswith('pattern_'):
            self.pattern = name[8:]
            self.reset()
        elif name.startswith('precision_'):
            self.precision_tolerance = validate_precision(int(name[10:]))
            self.status = 'Precision is a display/measurement setting; historical success remains 40 px.'
        elif name.startswith('speed_'):
            self.speed = float(name[6:])
        elif name.startswith('page_'):
            page = name[5:]
            page = {'Live': PAGES[0], 'Results': PAGES[2]}.get(page, page)
            if page not in PAGES:
                raise ValueError('Unknown navigation page')
            self.page = page
            if page != PAGES[0]:
                self.running, self.accumulator = False, 0.
                self.status = 'Demo paused while browsing recorded information.'
        elif name == 'Reset':
            self.reset()
        elif name in ('Start', 'Resume'):
            if self.page == PAGES[0] and self.env.t < self.env.steps:
                self.running = True
                self.status = 'Running. Vision supplies controller inputs; simulator truth supplies scores.'
            elif self.env.t >= self.env.steps:
                self.status = 'Episode complete. Reset to replay the same path.'
        elif name == 'Pause':
            self.running, self.accumulator = False, 0.
            self.status = 'Paused. Resume continues this episode.'

    def update(self):
        if not self.running or self.page != PAGES[0]:
            return
        self.action = self.controllers[self.mode].act(self.env.observation)
        previous = self.env.camera.copy()
        _, _, done, info = self.env.step(self.action)
        self.actual_delta = self.env.camera-previous
        self.infos.append(info)
        if done:
            self.running, self.accumulator = False, 0.
            self.status = 'Episode complete. No online training occurred.'

    def advance(self, elapsed):
        if self.running and self.page == PAGES[0]:
            self.accumulator += min(max(elapsed, 0.), .25)*30*self.speed
            while self.accumulator >= 1 and self.running:
                self.accumulator -= 1
                self.update()

    def metrics(self):
        detection = detect_ball_details(self.env.frame())
        summary = summarize(self.infos) if self.infos else None
        return dict(detection=detection, visual_errors=detected_errors(detection),
                    mean_error=summary['mean_error_px'] if summary else None,
                    historical_success=summary['success_rate'] if summary else None,
                    precision=precision_rate(self.infos, self.precision_tolerance),
                    loss=summary['loss_rate'] if summary else None,
                    movements=summary['camera_movements'] if summary else 0,
                    reward=summary['cumulative_reward'] if summary else 0.,
                    action=ACTION_NAMES[self.action], progress=self.env.t/self.env.steps,
                    truth_error=float(np.linalg.norm(self.env.ball-(self.env.camera+[200, 150]))))
