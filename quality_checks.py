"""Run the release checks and save actual pass/fail evidence in one place."""
import io
import json
import subprocess
import sys
import time
import unittest
from common import ROOT, write_json


def main():
    qa = ROOT/'results'/'submission_qa'
    qa.mkdir(parents=True, exist_ok=True)
    output = io.StringIO()
    suite = unittest.defaultTestLoader.discover(str(ROOT/'tests'))
    result = unittest.TextTestRunner(stream=output, verbosity=2).run(suite)
    checks = []
    commands = [('dependency consistency', ['-m', 'pip', 'check']),
                ('original smoke', ['smoke_test.py']),
                ('improved deterministic smoke', ['improved_smoke_test.py']),
                ('Pygame controls and resizing', ['demo.py', '--self-test']),
                ('saved-path replay, 40 episodes', ['replay.py', '--verify-sample']),
                ('model/fairness/preservation audit', ['verify_submission.py'])]
    for name, args in commands:
        started = time.perf_counter()
        completed = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True,
                                   encoding='utf-8', errors='replace')
        checks.append(dict(name=name, passed=completed.returncode == 0,
                           exit_code=completed.returncode, seconds=time.perf_counter()-started))
        output.write(f'\n{name}: exit {completed.returncode}\n{completed.stdout}{completed.stderr}\n')
        print(name, 'PASS' if completed.returncode == 0 else 'FAIL', flush=True)
    report = dict(passed=result.wasSuccessful() and all(c['passed'] for c in checks),
                  unit_tests=result.testsRun, unit_failures=len(result.failures),
                  unit_errors=len(result.errors), unit_skipped=len(result.skipped), checks=checks,
                  note='Actual execution. Native-window visual inspection evidence is stored separately.')
    write_json(qa/'test_report.json', report)
    (qa/'test_output.log').write_text(output.getvalue(), encoding='utf-8')
    print(json.dumps(report, indent=2))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
