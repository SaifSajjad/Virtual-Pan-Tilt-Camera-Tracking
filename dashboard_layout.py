"""Responsive pixel geometry. No fixed 1024-pixel minimum height."""
from dataclasses import dataclass
import pygame


@dataclass
class DashboardLayout:
    size: tuple
    dpi: int = 96

    def __post_init__(self):
        w, h = self.size
        # Honor DPI/readability where possible, compact to the available client area.
        desired = max(self.dpi/96., min(w/1280., h/720.))
        # Reserve enough vertical room for real chart plotting areas, not only
        # their card borders. A short, high-DPI client uses compact typography.
        self.scale = max(.65, min(desired, w/1080., h/700.))
        self.pad = max(8, round(12*self.scale))
        self.gap = max(6, round(10*self.scale))
        self.header_height = round((84 if w < 1080*self.scale else 56)*self.scale)
        self.header = pygame.Rect(self.pad, self.pad, w-2*self.pad, self.header_height)
        self.footer_height = round(22*self.scale)
        self.body = pygame.Rect(self.pad, self.header.bottom+self.gap, w-2*self.pad,
                                h-self.header.bottom-self.gap-self.footer_height-self.pad)

    def live(self):
        b, gap, u = self.body, self.gap, self.scale
        right_w = round(b.w*.335)
        left = pygame.Rect(b.x, b.y, b.w-right_w-gap, b.h)
        right = pygame.Rect(left.right+gap, b.y, right_w, b.h)
        vision_h = min(round(left.h*.61), round((left.w-gap)/2*.75+66*u))
        controls_h = round(188*u)
        controls_h = min(controls_h, round(right.h*.43))
        overview = pygame.Rect(left.x, left.y, (left.w-gap)//2, vision_h)
        feed = pygame.Rect(overview.right+gap, left.y, left.right-overview.right-gap, vision_h)
        graph = pygame.Rect(left.x, left.y+vision_h+gap, left.w, left.h-vision_h-gap)
        controls = pygame.Rect(right.x, right.y, right.w, controls_h)
        metrics = pygame.Rect(right.x, controls.bottom+gap, right.w, right.bottom-controls.bottom-gap)
        return dict(overview=overview, feed=feed, graph=graph, controls=controls, metrics=metrics)


def aspect_fit(container, aspect=4/3):
    w = min(container.w, round(container.h*aspect))
    h = round(w/aspect)
    return pygame.Rect(container.centerx-w//2, container.centery-h//2, w, h)
