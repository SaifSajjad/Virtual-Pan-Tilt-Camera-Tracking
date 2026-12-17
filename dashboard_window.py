"""DPI-aware work-area fitting and borderless fullscreen, without mode switching."""
import ctypes
import os
import sys


def enable_dpi_awareness():
    if sys.platform == 'win32':
        try:
            ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        except (AttributeError, OSError):
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except (AttributeError, OSError):
                pass


def screen_geometry(hwnd=None):
    """Return monitor/work-area bounds and DPI, in screen coordinates."""
    import pygame
    desktop = pygame.display.get_desktop_sizes()[0]
    result = dict(monitor=(0, 0, *desktop), work=(0, 0, *desktop), dpi=96)
    if sys.platform != 'win32':
        return result
    from ctypes import wintypes
    class MonitorInfo(ctypes.Structure):
        _fields_ = [('cbSize', wintypes.DWORD), ('rcMonitor', wintypes.RECT),
                    ('rcWork', wintypes.RECT), ('dwFlags', wintypes.DWORD)]
    user = ctypes.windll.user32
    try:
        user.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
        user.MonitorFromWindow.restype = wintypes.HANDLE
        info = MonitorInfo()
        info.cbSize = ctypes.sizeof(info)
        handle = user.MonitorFromWindow(hwnd or 0, 2)
        user.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MonitorInfo)]
        if user.GetMonitorInfoW(handle, ctypes.byref(info)):
            for name, rect in (('monitor', info.rcMonitor), ('work', info.rcWork)):
                result[name] = (rect.left, rect.top, rect.right-rect.left, rect.bottom-rect.top)
        if hwnd and hasattr(user, 'GetDpiForWindow'):
            user.GetDpiForWindow.argtypes = [wintypes.HWND]
            result['dpi'] = user.GetDpiForWindow(hwnd) or 96
        elif hasattr(user, 'GetDpiForSystem'):
            result['dpi'] = user.GetDpiForSystem() or 96
    except (OSError, ValueError, AttributeError):
        pass
    return result


def fit_client(requested, work, decoration=(16, 40)):
    """Pure helper, also exercised with small work areas in layout tests."""
    return (max(320, min(int(requested[0]), work[2]-decoration[0]-8)),
            max(240, min(int(requested[1]), work[3]-decoration[1]-8)))


class WindowHost:
    def __init__(self, requested=(1440, 900)):
        import pygame
        pygame.display.init()
        self.fullscreen = False
        self.geometry = screen_geometry()
        self.windowed_size = fit_client(requested, self.geometry['work'])
        self.windowed_position = None
        self.screen = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
        self.clamp()

    def hwnd(self):
        import pygame
        return pygame.display.get_wm_info().get('window')

    def clamp(self, position=None):
        """Measure actual decorations after creation instead of assuming their size."""
        import pygame
        self.geometry = screen_geometry(self.hwnd())
        if self.fullscreen or sys.platform != 'win32' or os.environ.get('SDL_VIDEODRIVER') == 'dummy':
            return
        from ctypes import wintypes
        user = ctypes.windll.user32
        rect = wintypes.RECT()
        user.GetWindowRect(wintypes.HWND(self.hwnd()), ctypes.byref(rect))
        work = self.geometry['work']
        extra_w = max(0, rect.right-rect.left-work[2]+8)
        extra_h = max(0, rect.bottom-rect.top-work[3]+8)
        if extra_w or extra_h:
            w, h = self.screen.get_size()
            self.screen = pygame.display.set_mode((max(320, w-extra_w), max(240, h-extra_h)), pygame.RESIZABLE)
            user.GetWindowRect(wintypes.HWND(self.hwnd()), ctypes.byref(rect))
        x, y = position or (rect.left, rect.top)
        x = max(work[0], min(x, work[0]+work[2]-(rect.right-rect.left)))
        y = max(work[1], min(y, work[1]+work[3]-(rect.bottom-rect.top)))
        if (int(x),int(y)) != (rect.left,rect.top):
            user.SetWindowPos(wintypes.HWND(self.hwnd()), 0, int(x), int(y), 0, 0, 0x0001|0x0004|0x0010)
        self.windowed_size = self.screen.get_size()

    def resize(self, requested):
        import pygame
        if not self.fullscreen:
            size = fit_client(requested, self.geometry['work'])
            self.screen = pygame.display.set_mode(size, pygame.RESIZABLE)
            self.clamp()

    def toggle_fullscreen(self):
        import pygame
        if not self.fullscreen:
            self.windowed_size = self.screen.get_size()
            if sys.platform == 'win32' and os.environ.get('SDL_VIDEODRIVER') != 'dummy':
                from ctypes import wintypes
                rect = wintypes.RECT()
                ctypes.windll.user32.GetWindowRect(wintypes.HWND(self.hwnd()), ctypes.byref(rect))
                self.windowed_position = (rect.left, rect.top)
            self.geometry = screen_geometry(self.hwnd())
            monitor = self.geometry['monitor']
            self.screen = pygame.display.set_mode(monitor[2:], pygame.NOFRAME)
            self.fullscreen = True
            if sys.platform == 'win32' and os.environ.get('SDL_VIDEODRIVER') != 'dummy':
                from ctypes import wintypes
                ctypes.windll.user32.SetWindowPos(wintypes.HWND(self.hwnd()), 0,
                                                  monitor[0], monitor[1], 0, 0, 0x0001|0x0004)
        else:
            self.fullscreen = False
            self.screen = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
            self.clamp(self.windowed_position)
        return self.screen
