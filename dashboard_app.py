"""Native app/event loop; presentation is separate from simulation behavior."""
import argparse
import os
from pathlib import Path
os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')
import pygame
from dashboard_window import enable_dpi_awareness, WindowHost
from dashboard_renderer import DashboardRenderer
from dashboard_data import RecordedData
from dashboard_session import SimulationSession, PAGES
from precision import PRECISION_OPTIONS, DEFAULT_PRECISION


class DemoApp(SimulationSession):
    def __init__(self, prefer_improved=True, size=(1440, 900), precision_tolerance=DEFAULT_PRECISION):
        enable_dpi_awareness()
        pygame.init()
        self.host = WindowHost(size)
        pygame.display.set_caption('PanTilt AI | Stitch HUD | Virtual Camera Tracking')
        super().__init__(prefer_improved, precision_tolerance)
        self.data = RecordedData()
        self.renderer = DashboardRenderer()
        self.popup = None
        self.alive = True
        self._fullscreen_key_down = False
        if self.model_errors:
            self.status = ' | '.join(self.model_errors.values())

    @property
    def screen(self):
        return self.host.screen

    @property
    def buttons(self):
        return self.renderer.buttons

    @property
    def model_edition(self):
        return 'improved' if self.mode in ('Improved RL', 'Efficient RL') else 'original'

    @property
    def agent(self):
        return self.controllers.get('Improved RL')

    def command(self, name):
        if name == 'Fullscreen':
            self.host.toggle_fullscreen()
            self.popup = None
        elif name.startswith('dropdown_'):
            key = name[9:]
            self.popup = None if self.popup == key else key
        elif name.startswith('option_'):
            self.popup = None
            self.command(name[7:])
        elif name.startswith('source_'):
            self.data.source = name[7:]
            self.data.reload()
        elif name.startswith('filter_'):
            self.data.pattern = name[7:]
        elif name.startswith('training_'):
            self.data.training_source = name[9:]
            self.data.load_training()
        else:
            super().command(name)
            if name.startswith('page_'):
                self.popup = None

    def draw(self):
        self.renderer.draw(self.screen, self, self.data, self.host.geometry['dpi'], self.host.fullscreen, self.popup)
        pygame.display.flip()

    def render_snapshot(self, size, page=None, dpi=96):
        old_page = self.page
        if page:
            self.page = page
        surface = pygame.Surface(size)
        self.renderer.draw(surface, self, self.data, dpi, False, None)
        self.page = old_page
        return surface

    def handle_event(self, event):
        from launch_support import record_native_event
        record_native_event(self,event)
        if event.type == pygame.QUIT:
            self.alive = False
        elif event.type == pygame.VIDEORESIZE:
            self.host.resize(event.size if hasattr(event,'size') else (event.w,event.h))
            self.popup = None
        elif event.type in (getattr(pygame,'WINDOWDISPLAYCHANGED',-1001),getattr(pygame,'WINDOWMOVED',-1002)):
            # Moving between monitors can change both usable bounds and DPI.
            self.host.clamp()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # Global fullscreen must work even while a selector popup is open.
            fullscreen_button = self.buttons.get('Fullscreen')
            if fullscreen_button and fullscreen_button.collidepoint(event.pos):
                self.command('Fullscreen')
                return
            if self.popup:
                for key, rect in self.buttons.items():
                    if key.startswith('option_') and rect.collidepoint(event.pos):
                        self.command(key)
                        return
                self.popup = None
                return
            for key, rect in self.buttons.items():
                if rect.collidepoint(event.pos):
                    self.command(key)
                    return
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_F11:
                if not self._fullscreen_key_down:
                    self._fullscreen_key_down = True
                    self.command('Fullscreen')
            elif event.key == pygame.K_ESCAPE:
                if self.host.fullscreen:
                    self.command('Fullscreen')
                elif self.popup:
                    self.popup = None
                else:
                    self.alive = False
            elif event.key == pygame.K_SPACE:
                self.command('Pause' if self.running else 'Resume')
            elif event.key == pygame.K_TAB:
                self.command('page_'+PAGES[(PAGES.index(self.page)+1)%len(PAGES)])
            else:
                shortcuts = {pygame.K_r:'Reset',pygame.K_b:'mode_Baseline',pygame.K_o:'mode_Original RL',
                             pygame.K_i:'mode_Improved RL',pygame.K_l:'mode_Improved RL',
                             pygame.K_1:'pattern_slow',pygame.K_2:'pattern_fast',
                             pygame.K_3:'pattern_circular',pygame.K_4:'pattern_random'}
                if event.key in shortcuts:
                    self.command(shortcuts[event.key])
        elif event.type == pygame.KEYUP and event.key == pygame.K_F11:
            self._fullscreen_key_down = False
        elif event.type == getattr(pygame,'WINDOWFOCUSLOST',-1003):
            self._fullscreen_key_down = False


def dimensions(value):
    try:
        width,height = (int(part) for part in value.lower().split('x'))
        if width<640 or height<480:
            raise ValueError()
        return width,height
    except ValueError as error:
        raise argparse.ArgumentTypeError('Use WIDTHxHEIGHT, at least 640x480') from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test',action='store_true')
    parser.add_argument('--native-self-test',action='store_true')
    parser.add_argument('--legacy',action='store_true')
    parser.add_argument('--frames',type=int,default=0)
    parser.add_argument('--autostart',action='store_true')
    parser.add_argument('--mode',choices=('Baseline','Original RL','Improved RL','Efficient RL'))
    parser.add_argument('--results',action='store_true',help='Compatibility alias for Model Comparison')
    parser.add_argument('--page',choices=PAGES,default=PAGES[0])
    parser.add_argument('--pattern',choices=('slow','fast','circular','random'),default='slow')
    parser.add_argument('--precision',choices=PRECISION_OPTIONS,type=int,default=DEFAULT_PRECISION)
    parser.add_argument('--size',type=dimensions,default=(1440,900),help='Window client request, clamped to work area')
    parser.add_argument('--fullscreen',action='store_true')
    parser.add_argument('--capture-size',type=dimensions,help='Explicit offscreen layout render, not a native-display test')
    parser.add_argument('--screenshot',type=Path)
    args=parser.parse_args()
    if args.frames<0:
        parser.error('--frames must be nonnegative')
    if args.self_test:
        os.environ['SDL_VIDEODRIVER']='dummy'
        os.environ['SDL_AUDIODRIVER']='dummy'
        from dashboard_checks import interface_test
        interface_test()
        return
    if args.native_self_test:
        from dashboard_checks import native_test
        native_test()
        return
    if args.capture_size:
        os.environ['SDL_VIDEODRIVER']='dummy'
        os.environ['SDL_AUDIODRIVER']='dummy'
        if args.screenshot is None:
            parser.error('--capture-size requires --screenshot')
    app=DemoApp(not args.legacy,args.size,args.precision)
    from launch_support import record_launch
    record_launch(app)
    if args.mode: app.command('mode_'+args.mode)
    app.command('pattern_'+args.pattern)
    if args.autostart: app.command('Start')
    app.command('page_'+(PAGES[2] if args.results else args.page))
    try:
        if args.capture_size:
            # Capture actual backend state at a reproducible step; never illustrative statistics.
            if app.page==PAGES[0] and args.autostart:
                for _ in range(150): app.update()
            image=app.render_snapshot(args.capture_size)
            args.screenshot.parent.mkdir(parents=True,exist_ok=True)
            pygame.image.save(image,str(args.screenshot))
            return
        if args.fullscreen: app.command('Fullscreen')
        clock=pygame.time.Clock()
        frames=0
        while app.alive:
            elapsed=clock.tick(60)/1000.
            for event in pygame.event.get(): app.handle_event(event)
            app.advance(elapsed)
            app.draw()
            frames+=1
            if args.frames and frames>=args.frames: break
        if args.screenshot:
            args.screenshot.parent.mkdir(parents=True,exist_ok=True)
            pygame.image.save(app.screen,str(args.screenshot))
    finally:
        pygame.quit()
