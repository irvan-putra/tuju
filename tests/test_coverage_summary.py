#!/usr/bin/env python3
"""Unit tests for the Android coverage summary the gate prints.

Synthetic JaCoCo CSVs only: the point is that a real report prints its numbers, and that a
report with no rows fails instead of dividing by zero.
"""

import io
import os
import runpy
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import coverage_summary  # noqa: E402

HEADER = (
    "GROUP,PACKAGE,CLASS,INSTRUCTION_MISSED,INSTRUCTION_COVERED,BRANCH_MISSED,"
    "BRANCH_COVERED,LINE_MISSED,LINE_COVERED,COMPLEXITY_MISSED,COMPLEXITY_COVERED,"
    "METHOD_MISSED,METHOD_COVERED\n"
)


def run(tmp_path, text):
    """Run the summary over a CSV holding text, and return (exit code, printed output)."""
    csv = Path(tmp_path) / "jacocoTestReport.csv"
    if text is not None:
        csv.write_text(text, encoding="utf-8")
    out = io.StringIO()
    with redirect_stdout(out):
        code = coverage_summary.main(["coverage_summary.py", str(csv)])
    return code, out.getvalue()


def row(name, line_missed, line_covered, branch_missed, branch_covered):
    return (
        f"app,com.vanipy.tuju,{name},0,0,{branch_missed},{branch_covered},"
        f"{line_missed},{line_covered},0,0,0,0\n"
    )


def test_a_real_report_prints_each_class_and_the_totals(tmp_path):
    text = HEADER + row("MainActivity", 0, 10, 1, 3) + row("Route", 5, 15, 0, 0)
    code, out = run(tmp_path, text)

    assert code == 0
    assert "MainActivity" in out
    assert "lines    25/30 = 83.33%" in out
    assert "branches 3/4 = 75.00%" in out


def test_a_class_with_no_branches_counts_as_fully_covered(tmp_path):
    code, out = run(tmp_path, HEADER + row("Route", 0, 4, 0, 0))

    assert code == 0
    assert "branches 0/0 = 100.00%" in out


def test_a_class_with_no_lines_counts_as_fully_covered(tmp_path):
    code, out = run(tmp_path, HEADER + row("Route", 0, 0, 0, 1))

    assert code == 0
    assert "lines    0/0 = 100.00%" in out


def test_a_report_with_no_rows_fails_rather_than_dividing_by_zero(tmp_path):
    code, out = run(tmp_path, HEADER)

    assert code == 1
    assert "no classes measured" in out


def test_a_missing_report_says_the_tests_did_not_run(tmp_path):
    code, out = run(tmp_path, None)

    assert code == 0
    assert "the unit tests did not run" in out


def test_main_without_an_argument_looks_where_the_build_puts_the_report():
    saved = Path.cwd()
    with tempfile.TemporaryDirectory() as empty:
        os.chdir(empty)
        try:
            out = io.StringIO()
            with redirect_stdout(out):
                code = coverage_summary.main(["coverage_summary.py"])
        finally:
            os.chdir(saved)

    assert code == 0
    assert "no coverage report at android/app/build" in out.getvalue()


def test_the_script_runs_from_the_command_line(tmp_path):
    csv = Path(tmp_path) / "jacocoTestReport.csv"
    csv.write_text(HEADER + row("Route", 0, 4, 0, 1), encoding="utf-8")
    saved = sys.argv
    sys.argv = ["coverage_summary.py", str(csv)]
    stopped = None
    try:
        with redirect_stdout(io.StringIO()):
            runpy.run_path(
                str(ROOT / "tools" / "coverage_summary.py"), run_name="__main__"
            )
    except SystemExit as exit_request:
        stopped = exit_request
    finally:
        sys.argv = saved

    assert stopped is not None
    assert stopped.code == 0
