"""Run all unit tests and Step 1 UI/regression checks, without any training."""
import json
import re
import subprocess
import sys
from common import ROOT, write_json


def main():
    out = ROOT/'results'/'precision_step1'
    out.mkdir(parents=True, exist_ok=True)
    checks = []
    commands = [('all existing and new unit tests', ['-m', 'unittest', 'discover', '-s', 'tests', '-v']),
                ('all four patterns and existing UI controls', ['demo.py', '--self-test']),
                ('unchanged models, controls and historical scores', ['verify_precision_step1.py']),
                ('pinned dependency consistency', ['-m', 'pip', 'check'])]
    unit_count = 0
    for index, (name, args) in enumerate(commands):
        result = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True,
                                text=True, encoding='utf-8', errors='replace')
        log = result.stdout+result.stderr
        (out/f'check_{index+1}.log').write_text(log, encoding='utf-8')
        if index == 0:
            matched = re.search(r'Ran (\d+) tests?', log)
            unit_count = int(matched.group(1)) if matched else 0
        checks.append(dict(name=name, passed=result.returncode == 0, exit_code=result.returncode))
        print(name, 'PASS' if result.returncode == 0 else 'FAIL', flush=True)
        if result.returncode:
            print(log, flush=True)
    report = dict(passed=all(c['passed'] for c in checks), unit_tests=unit_count,
                  checks=checks, training_executed=False,
                  note='No training, optimization or historical evaluation results were regenerated.')
    write_json(out/'test_report.json', report)
    print(json.dumps(report, indent=2))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
