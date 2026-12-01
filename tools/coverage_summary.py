"""Dependency-free line-coverage summary (standard library only).

Use this when pytest-cov is not installed:   python tools/coverage_summary.py
CI uses the real tool:                       pytest --cov=app --cov-report=term-missing
"""
import sys
import trace
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app"
PREFIX = str(APP) + "/"
hits = set()


def global_tracer(frame, event, arg):
    filename = frame.f_code.co_filename
    if not filename.startswith(PREFIX):
        return None

    def local_tracer(frame, event, arg):
        if event == "line":
            hits.add((filename, frame.f_lineno))
        return local_tracer
    return local_tracer


sys.settrace(global_tracer)
exit_code = pytest.main(["-q", "-p", "no:cacheprovider", str(ROOT / "tests")])
sys.settrace(None)

total_exec = total_hit = 0
print(f"\n{'File':<24}{'Stmts':>7}{'Miss':>7}{'Cover':>8}")
for path in sorted(APP.glob("*.py")):
    executable = set(trace._find_executable_linenos(str(path)))
    covered = executable & {line for (f, line) in hits if f == str(path)}
    total_exec += len(executable)
    total_hit += len(covered)
    pct = 100 * len(covered) / len(executable) if executable else 100
    print(f"app/{path.name:<20}{len(executable):>7}{len(executable) - len(covered):>7}{pct:>7.0f}%")
print(f"{'TOTAL':<24}{total_exec:>7}{total_exec - total_hit:>7}{100 * total_hit / total_exec:>7.0f}%")
sys.exit(exit_code)
