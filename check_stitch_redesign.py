"""Execute redesign QA, writing only to the redesign evidence directory."""
import json
import os
import re
import subprocess
import sys
from common import ROOT,write_json


def main():
    out=ROOT/'results'/'stitch_redesign'
    out.mkdir(parents=True,exist_ok=True)
    commands=[('all unit tests',['-m','unittest','discover','-s','tests','-v']),
              ('all UI controls',['demo.py','--self-test']),
              ('native work area and fullscreen',['demo.py','--native-self-test']),
              ('native exact-size captures',['-c','from dashboard_checks import native_size_captures; native_size_captures()']),
              ('backend preservation and render captures',['-c',
                "import os; os.environ['SDL_VIDEODRIVER']='dummy'; os.environ['SDL_AUDIODRIVER']='dummy'; from dashboard_checks import preservation_and_behavior,render_evidence; preservation_and_behavior(); render_evidence()"]),
              ('dependency consistency',['-m','pip','check'])]
    records=[]
    count=0
    for index,(name,args) in enumerate(commands):
        env=os.environ.copy()
        env['PYGAME_HIDE_SUPPORT_PROMPT']='1'
        # Do not inherit a test-only dummy video override into native checks.
        if name.startswith('native'):
            env.pop('SDL_VIDEODRIVER',None); env.pop('SDL_AUDIODRIVER',None)
        result=subprocess.run([sys.executable,*args],cwd=ROOT,env=env,capture_output=True,text=True,
                              encoding='utf-8',errors='replace')
        output=result.stdout+result.stderr
        (out/f'check_{index+1}.log').write_text(output,encoding='utf-8')
        if index==0:
            match=re.search(r'Ran (\d+) tests?',output)
            count=int(match.group(1)) if match else 0
        record=dict(name=name,passed=result.returncode==0,exit_code=result.returncode)
        records.append(record)
        print(name, 'PASS' if record['passed'] else 'FAIL',flush=True)
        if not record['passed']: print(output,flush=True)
    report=dict(passed=all(r['passed'] for r in records),unit_tests=count,
                checks=records,no_training=True,historical_results_not_regenerated=True,
                screenshots='Native client/fullscreen images and separately labelled offscreen renders are included.')
    write_json(out/'test_report.json',report)
    print(json.dumps(report,indent=2))
    return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
