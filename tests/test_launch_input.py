"""Regression tests for fullscreen routing; native checks are reported separately."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock
import pygame
from dashboard_app import DemoApp


class LaunchInputTests(unittest.TestCase):
    def setUp(self):
        self.app = DemoApp.__new__(DemoApp)
        self.app.host = SimpleNamespace(fullscreen=False)
        def toggle():
            self.app.host.fullscreen = not self.app.host.fullscreen
        self.app.host.toggle_fullscreen = Mock(side_effect=toggle)
        self.app.renderer = SimpleNamespace(buttons={'Fullscreen': pygame.Rect(10, 10, 30, 30)})
        self.app.popup = None
        self.app.alive = True
        self.app._fullscreen_key_down = False

    def key(self, kind, key, **kwargs):
        self.app.handle_event(pygame.event.Event(kind, key=key, **kwargs))

    def test_f11_toggles_once_per_press_and_escape_restores(self):
        self.key(pygame.KEYDOWN, pygame.K_F11, repeat=False)
        self.assertTrue(self.app.host.fullscreen)
        self.key(pygame.KEYDOWN, pygame.K_F11, repeat=True)
        self.assertEqual(self.app.host.toggle_fullscreen.call_count, 1)
        self.key(pygame.KEYUP, pygame.K_F11)
        self.key(pygame.KEYDOWN, pygame.K_ESCAPE)
        self.assertFalse(self.app.host.fullscreen)
        self.assertTrue(self.app.alive)
        self.key(pygame.KEYDOWN, pygame.K_F11)
        self.assertTrue(self.app.host.fullscreen)

    def test_focus_loss_does_not_leave_f11_latched(self):
        self.key(pygame.KEYDOWN, pygame.K_F11)
        self.app.handle_event(pygame.event.Event(pygame.WINDOWFOCUSLOST))
        self.key(pygame.KEYDOWN, pygame.K_F11)
        self.assertFalse(self.app.host.fullscreen)

    def test_fullscreen_button_works_with_open_selector(self):
        self.app.popup = 'mode'
        self.app.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(20, 20)))
        self.assertTrue(self.app.host.fullscreen)
        self.assertIsNone(self.app.popup)


if __name__ == '__main__':
    unittest.main()
