"""UI event tests, compatibility audit and honestly labelled render/native captures."""
import hashlib
import json
import os
import types
import pygame
from common import ROOT,write_json,summarize
from dashboard_app import DemoApp
from dashboard_session import SimulationSession,PAGES
from dashboard_renderer import DashboardRenderer
from dashboard_data import RecordedData
from precision import precision_rate

OUT=ROOT/'results'/'stitch_redesign'
BACKUP=ROOT/'archive'/'stitch_before_redesign'


def click(app,command):
    app.draw()
    rect=app.buttons[command]
    app.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=rect.center))


def choose(app,key,command):
    click(app,'dropdown_'+key)
    click(app,'option_'+command)
    assert app.popup is None


def interface_test():
    OUT.mkdir(parents=True,exist_ok=True)
    app=DemoApp()
    cases=[]
    try:
        for mode in app.controllers:
            for motion in ('slow','fast','circular','random'):
                choose(app,'mode','mode_'+mode)
                choose(app,'motion','pattern_'+motion)
                click(app,'Start')
                for _ in range(90): app.update()
                measured=app.metrics(); backend=summarize(app.infos)
                assert measured['mean_error']==backend['mean_error_px']
                assert measured['historical_success']==backend['success_rate']
                assert measured['reward']==backend['cumulative_reward']
                assert measured['movements']==backend['camera_movements']
                assert app.mode==mode and app.pattern==motion
                click(app,'Pause'); tick=app.env.t
                app.advance(.2)
                assert not app.running and app.env.t==tick
                click(app,'Start'); app.update()
                assert app.env.t==tick+1
                for tolerance in (15,20,30,40):
                    click(app,f'precision_{tolerance}')
                    assert app.precision_tolerance==tolerance
                    assert app.metrics()['precision']==precision_rate(app.infos,tolerance)
                    assert app.env.success_radius==40
                cases.append(dict(controller=mode,motion=motion,passed=True))
                click(app,'Reset')
                assert app.env.t==0 and not app.infos and not app.running
        for speed in (.5,1.,2.,4.):
            click(app,'Reset'); click(app,f'speed_{speed}'); click(app,'Start')
            app.advance(.2)
            assert app.env.t==int(6*speed)
        for page in PAGES:
            click(app,'page_'+page)
            assert app.page==page
            if page!=PAGES[0]: assert not app.running
        click(app,'page_Model Comparison')
        for source in ('Fresh test','Verified V2','Original study'):
            choose(app,'source','source_'+source)
            assert app.data.source==source and not app.data.error
            for motion in ('all','slow','fast','circular','random'):
                choose(app,'pattern','filter_'+motion)
                assert app.data.pattern==motion
        click(app,'page_Performance Analytics')
        for study in ('Original RL','Improved RL'):
            choose(app,'training','training_'+study)
            assert app.data.training_source==study and app.data.training
        click(app,'page_Live Tracking')
        app.command('Reset')
        app.command('Start'); app.env.t=app.env.steps-1; app.update()
        assert app.env.t==app.env.steps and not app.running
        app.command('Start'); assert not app.running
        # Resizing clamps to work area, preserves session state and click mapping.
        for size in ((960,600),(1280,720),(1920,1080)):
            app.handle_event(pygame.event.Event(pygame.VIDEORESIZE,size=size,w=size[0],h=size[1]))
            click(app,'Reset')
            assert app.env.t==0
        old_size=app.screen.get_size()
        app.handle_event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_F11))
        assert app.host.fullscreen
        app.draw()
        app.handle_event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE))
        assert not app.host.fullscreen and app.alive and app.screen.get_size()==old_size
        click(app,'Fullscreen'); assert app.host.fullscreen
        click(app,'Fullscreen'); assert not app.host.fullscreen
        # Keyboard shortcuts and outside-click dropdown dismissal.
        for key,mode in ((pygame.K_b,'Baseline'),(pygame.K_o,'Original RL'),(pygame.K_i,'Improved RL')):
            app.handle_event(pygame.event.Event(pygame.KEYDOWN,key=key)); assert app.mode==mode
        for key,motion in zip((pygame.K_1,pygame.K_2,pygame.K_3,pygame.K_4),('slow','fast','circular','random')):
            app.handle_event(pygame.event.Event(pygame.KEYDOWN,key=key)); assert app.pattern==motion
        app.handle_event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_SPACE)); assert app.running
        app.handle_event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_SPACE)); assert not app.running
        app.handle_event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_r)); assert app.env.t==0
        for _ in range(4): app.handle_event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_TAB))
        assert app.page==PAGES[0]
        click(app,'dropdown_mode')
        app.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=(0,0)))
        assert app.popup is None
        app.handle_event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE)); assert not app.alive
        report=dict(passed=True,cases=cases,precision_options=[15,20,30,40],
                    controls=['model/motion dropdowns','precision','speed','start/pause/resume/reset',
                              'four navigation pages','study/motion filters','training study',
                              'resize','F11/Escape','keyboard shortcuts','popup dismissal','completion'],
                    actual_live_metrics_checked=True)
        write_json(OUT/'ui_test.json',report)
        print('Stitch interface test passed:',len(cases),'controller/motion cases.')
        return report
    finally:
        pygame.quit()


def preservation_and_behavior():
    manifest=json.loads((BACKUP/'sha256_manifest.json').read_text())
    count=0
    for relative,expected in manifest.items():
        path=BACKUP/relative
        assert hashlib.sha256(path.read_bytes()).hexdigest()==expected
        if relative.startswith(('models/','results/')):
            assert hashlib.sha256((ROOT/relative).read_bytes()).hexdigest()==expected,relative
            count+=1
    protected=('environment.py','agent.py','improved_agent.py','baseline.py','efficient_policy.py',
               'vision.py','precision.py','ui_data.py','train.py','improve.py','common.py')
    for name in protected:
        assert (ROOT/name).read_bytes()==(BACKUP/name).read_bytes(),name
    legacy=types.ModuleType('stitch_reference_demo')
    legacy.__file__=str(BACKUP/'demo.py')
    exec(compile((BACKUP/'demo.py').read_text(encoding='utf-8'),legacy.__file__,'exec'),legacy.__dict__)
    old=legacy.DemoApp(size=(960,600))
    new=SimulationSession()
    pairs=[]
    try:
        for mode in new.controllers:
            for motion in ('slow','fast','circular','random'):
                for session in (old,new):
                    session.command('mode_'+mode); session.command('pattern_'+motion); session.command('Start')
                for _ in range(360):
                    assert old.env.observation.detected==new.env.observation.detected
                    assert old.env.observation.error.tolist()==new.env.observation.error.tolist()
                    assert old.env.observation.motion.tolist()==new.env.observation.motion.tolist()
                    old.update(); new.update()
                    assert old.action==new.action
                    assert old.env.camera.tolist()==new.env.camera.tolist()
                assert old.infos==new.infos
                pairs.append(dict(controller=mode,motion=motion,steps=360,identical=True))
    finally:
        pygame.quit()
    result=dict(passed=True,backup_files=len(manifest),unchanged_historical_artifacts=count,
                protected_source=list(protected),cases=pairs,training_performed=False)
    write_json(OUT/'preservation_behavior.json',result)
    print('Preservation and behavior passed:',len(pairs),'pairs;',count,'historical artifacts intact.')
    return result


def render_evidence():
    pygame.init()
    OUT.mkdir(parents=True,exist_ok=True)
    session,data,renderer=SimulationSession(),RecordedData(),DashboardRenderer()
    session.command('pattern_circular'); session.command('Start')
    for _ in range(150): session.update()
    captures=[]
    for size in ((1280,720),(1366,768),(1920,1080)):
        session.command('page_'+PAGES[0]); session.command('Resume')
        for page in PAGES:
            session.command('page_'+page)
            surface=pygame.Surface(size)
            renderer.draw(surface,session,data,96)
            filename=f"render_{size[0]}x{size[1]}_{('live','analytics','comparison','information')[PAGES.index(page)]}.png"
            pygame.image.save(surface,str(OUT/filename))
            assert all(surface.get_rect().contains(r) for r in renderer.panels)
            captures.append(dict(file=filename,size=list(size),page=page,
                                 evidence='offscreen renderer using actual session/recorded data',dpi=96))
    write_json(OUT/'render_captures.json',dict(captures=captures,native_display_test=False))
    pygame.quit()
    return captures


def native_test():
    """Exercise the actual native display path; never change the OS resolution."""
    OUT.mkdir(parents=True,exist_ok=True)
    app=DemoApp()
    try:
        app.command('pattern_circular'); app.command('Start')
        clock=pygame.time.Clock()
        for _ in range(60):
            for event in pygame.event.get(): app.handle_event(event)
            app.advance(clock.tick(60)/1000.)
            app.draw()
        pygame.image.save(app.screen,str(OUT/'native_windowed.png'))
        initial=app.screen.get_size()
        app.handle_event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_F11))
        assert app.host.fullscreen
        for _ in range(15):
            pygame.event.pump(); app.draw(); clock.tick(60)
        pygame.image.save(app.screen,str(OUT/'native_fullscreen_live.png'))
        fullscreen_size=app.screen.get_size()
        for page,filename in ((PAGES[2],'native_fullscreen_comparison.png'),(PAGES[1],'native_fullscreen_analytics.png'),
                              (PAGES[3],'native_fullscreen_information.png')):
            app.command('page_'+page); app.draw()
            pygame.image.save(app.screen,str(OUT/filename))
        app.handle_event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE))
        app.draw()
        assert not app.host.fullscreen and app.alive
        assert app.screen.get_size()==initial
        report=dict(passed=True,windowed_client=list(initial),fullscreen_client=list(fullscreen_size),
                    geometry=app.host.geometry,fullscreen_method='borderless; no display-mode switch',
                    F11_and_Escape_verified=True,restored_window_size=True,
                    high_resolution_note='Native evidence uses the actual physical fullscreen_client and DPI; render_* captures are separately labelled offscreen.')
        if os.name=='nt':
            import ctypes
            from ctypes import wintypes
            rect=wintypes.RECT()
            ctypes.windll.user32.GetWindowRect(wintypes.HWND(app.host.hwnd()),ctypes.byref(rect))
            work=app.host.geometry['work']
            bounds=[rect.left,rect.top,rect.right,rect.bottom]
            assert rect.left>=work[0] and rect.top>=work[1]
            assert rect.right<=work[0]+work[2] and rect.bottom<=work[1]+work[3]
            report['native_outer_bounds']=bounds
            report['outer_window_fits_work_area']=True
        write_json(OUT/'native_test.json',report)
        print(json.dumps(report,indent=2))
        return report
    finally:
        pygame.quit()


def native_size_captures():
    """On a sufficiently large physical monitor, capture exact native client sizes."""
    records=[]
    for size in ((1280,720),(1366,768)):
        app=DemoApp(size=size)
        try:
            if app.screen.get_size()!=size:
                records.append(dict(requested=list(size),available=False,actual=list(app.screen.get_size())))
                continue
            app.command('pattern_circular'); app.command('Start')
            for _ in range(150): app.update()
            for page in PAGES:
                app.command('page_'+page)
                for _ in range(5):
                    pygame.event.pump();app.draw()
                suffix=('live','analytics','comparison','information')[PAGES.index(page)]
                filename=f'native_{size[0]}x{size[1]}_{suffix}.png'
                pygame.image.save(app.screen,str(OUT/filename))
                records.append(dict(file=filename,size=list(size),page=page,dpi=app.host.geometry['dpi'],
                                    evidence='native window client; OS display resolution unchanged'))
        finally:
            pygame.quit()
    write_json(OUT/'native_size_captures.json',dict(captures=records))
    return records
