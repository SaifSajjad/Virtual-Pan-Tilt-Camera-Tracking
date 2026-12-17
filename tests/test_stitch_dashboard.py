"""Scientific data, session invariants and no-clipping dashboard geometry tests."""
import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import pygame
import numpy as np
from dashboard_session import SimulationSession,PAGES
from dashboard_renderer import DashboardRenderer,formatted
from dashboard_data import RecordedData,number
from dashboard_layout import DashboardLayout,aspect_fit
from dashboard_window import fit_client
from common import summarize
from precision import precision_rate
from ui_data import SOURCES


class StitchDashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_every_page_fits_all_resolutions_and_dpi(self):
        session,data,renderer=SimulationSession(),RecordedData(),DashboardRenderer()
        sizes=((1280,720),(1366,768),(1920,1080),(1256,624))
        for size in sizes:
            for dpi in (96,120,144,192):
                for page in PAGES:
                    session.page=page
                    surface=pygame.Surface(size)
                    renderer.draw(surface,session,data,dpi)
                    viewport=surface.get_rect()
                    for kind,rects in (('panel',renderer.panels),('button',renderer.buttons.values()),('text',renderer.text_bounds)):
                        for rect in rects:
                            self.assertTrue(viewport.contains(rect),f'{size} dpi={dpi} {page} {kind} {rect}')
                    for chart in renderer.chart_bounds:
                        self.assertGreaterEqual(chart.h,60,f'Unreadable chart: {size} {dpi} {page} {chart}')
                        self.assertGreaterEqual(chart.w,120)

    def test_live_metrics_match_backend(self):
        s=SimulationSession()
        s.command('Start')
        for _ in range(60): s.update()
        values=s.metrics(); actual=summarize(s.infos)
        self.assertEqual(values['mean_error'],actual['mean_error_px'])
        self.assertEqual(values['historical_success'],actual['success_rate'])
        self.assertEqual(values['loss'],actual['loss_rate'])
        self.assertEqual(values['reward'],actual['cumulative_reward'])
        self.assertEqual(values['movements'],actual['camera_movements'])
        self.assertEqual(values['precision'],precision_rate(s.infos,20))
        self.assertEqual(values['progress'],60/900)

    def test_controls_and_navigation_do_not_change_physics(self):
        a,b=SimulationSession(),SimulationSession()
        for session in (a,b): session.command('Start')
        for t in range(80):
            a.command(f'precision_{(15,20,30,40)[t%4]}')
            a.update(); b.update()
        self.assertEqual(a.infos,b.infos)
        self.assertEqual(a.env.camera.tolist(),b.env.camera.tolist())
        a.command('page_Performance Analytics')
        old_t=a.env.t
        a.advance(.2)
        self.assertFalse(a.running)
        self.assertEqual(a.env.t,old_t)
        a.command('page_Live Tracking'); a.command('Resume'); a.update()
        self.assertEqual(a.env.t,old_t+1)

    def test_data_is_recorded_and_missing_values_are_na(self):
        data=RecordedData()
        self.assertTrue(data.rows)
        self.assertTrue(all(r['precision_rate'] is None for r in data.rows))
        self.assertEqual(formatted(None),'N/A')
        self.assertIsNone(number('nan'))
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'partial.csv'
            path.write_text('controller,pattern,mean_error_px\nBaseline,all,12.5\n')
            with patch.dict(SOURCES,{'Fresh test':path}):
                data.reload()
                self.assertEqual(data.rows[0]['mean_error_px'],12.5)
                self.assertIsNone(data.rows[0]['success_rate'])
            with patch.dict(SOURCES,{'Fresh test':Path(directory)/'missing.csv'}):
                data.reload()
                self.assertTrue(data.error)
                self.assertFalse(data.rows)

    def test_aspect_ratios_and_work_area_fit(self):
        rect=aspect_fit(pygame.Rect(5,7,390,200))
        self.assertLess(abs(rect.w/rect.h-4/3),.01)
        self.assertTrue(pygame.Rect(5,7,390,200).contains(rect))
        width,height=fit_client((1920,1080),(0,0,1280,672))
        self.assertLess(width,1280)
        self.assertLess(height,672)
        self.assertGreater(DashboardLayout((1280,720),192).scale,1)


if __name__=='__main__': unittest.main()
