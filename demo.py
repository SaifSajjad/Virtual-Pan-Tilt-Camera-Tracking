"""Canonical Stitch UI entry point; resolves imports from this project folder."""
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path[:1]:
    sys.path.insert(0, str(PROJECT_ROOT))
from dashboard_app import DemoApp, main


def self_test(prefer_improved=True):
    """Compatibility entry for the existing test workflow; emits new evidence only."""
    from dashboard_checks import interface_test
    return interface_test()


if __name__ == '__main__':
    main()
