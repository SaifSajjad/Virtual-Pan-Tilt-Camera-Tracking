"""Identify exactly which entry/UI/backend is running; diagnostics stay local."""
from datetime import datetime, timezone
from pathlib import Path
import json
import os
import sys

UI_BUILD = 'STITCH_SPLIT_VISION_HUD'
ROOT = Path(__file__).resolve().parent


def record_launch(app):
    report = dict(ui_build=UI_BUILD, executable=sys.executable,
                  entry_point=str(Path(sys.argv[0]).resolve()),
                  project_root=str(ROOT), working_directory=str(Path.cwd()),
                  ui_module=str(ROOT/'dashboard_app.py'),
                  renderer=str(ROOT/'dashboard_renderer.py'),
                  forwarded_from=os.environ.get('PANTILT_FORWARDED_FROM'),
                  process_id=os.getpid(), native_driver=__import__('pygame').display.get_driver(),
                  client_size=list(app.screen.get_size()), desktop=app.host.geometry,
                  started_utc=datetime.now(timezone.utc).isoformat())
    out=ROOT/'results'/'launch_diagnostics'
    out.mkdir(parents=True,exist_ok=True)
    target=out/f'launch_{os.getpid()}.json'
    target.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(f'[PanTilt] UI: {UI_BUILD}',flush=True)
    print(f'[PanTilt] Project: {ROOT}',flush=True)
    print(f'[PanTilt] Python: {sys.executable}',flush=True)
    print(f'[PanTilt] Launch record: {target}',flush=True)
    app.launch_event_log=out/f'events_{os.getpid()}.jsonl'
    return target


def record_native_event(app,event):
    """Local diagnosis of real native input; inactive for normal unit instances."""
    import pygame
    target=getattr(app,'launch_event_log',None)
    if target is None:
        return
    interesting=(pygame.KEYDOWN,pygame.KEYUP,pygame.MOUSEBUTTONDOWN,pygame.VIDEORESIZE,
                 getattr(pygame,'WINDOWFOCUSGAINED',-1),getattr(pygame,'WINDOWFOCUSLOST',-2))
    if event.type not in interesting:
        return
    record=dict(event=pygame.event.event_name(event.type),focused=pygame.key.get_focused(),
                fullscreen=app.host.fullscreen,client=list(app.screen.get_size()),
                details={k:v if isinstance(v,(str,int,float,bool,list,tuple,type(None))) else str(v)
                         for k,v in event.dict.items()})
    if event.type in (pygame.KEYDOWN,pygame.KEYUP):
        record['key_name']=pygame.key.name(event.key)
    with target.open('a',encoding='utf-8') as stream:
        stream.write(json.dumps(record)+'\n')
