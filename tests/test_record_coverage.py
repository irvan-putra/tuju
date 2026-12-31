#!/usr/bin/env python3
"""The record-and-push step each gate run ends with, exercised against a real remote.

Two jobs of one push record into the same coverage-history.json, and two pushes
can land at the same moment, so one of them is rejected. What has to be true is
that the rejected run still lands its point: retrying on the same commit cannot
do it, because that commit's parent is the old head, so the retry has to move
onto the remote's head first. These tests build a bare remote and two clones of
it, and drive ci/record-coverage.sh the way the workflows do.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "ci" / "record-coverage.sh"
APPENDER = ROOT / "tools" / "coverage_point.py"

JACOCO = """<?xml version="1.0" encoding="UTF-8"?>
<report name="tuju">
  <counter type="INSTRUCTION" missed="1" covered="3"/>
  <counter type="BRANCH" missed="2" covered="2"/>
  <counter type="METHOD" missed="0" covered="4"/>
  <counter type="LINE" missed="1" covered="7"/>
</report>
"""

# A second measurement: two jobs of the same push measure different suites, so the losing run's
# point is a different measurement. Since the keying change a point is refused by what it measured,
# so two runs with identical figures would record one point and the second would have nothing to
# push - which is correct, but it is not what this test is about.
JACOCO_SECOND = JACOCO.replace('missed="1" covered="7"', 'missed="0" covered="8"')

IDENTITY = {
    "GIT_AUTHOR_NAME": "irvan-putra",
    "GIT_AUTHOR_EMAIL": "irvan.putra@gmail.com",
    "GIT_COMMITTER_NAME": "irvan-putra",
    "GIT_COMMITTER_EMAIL": "irvan.putra@gmail.com",
}


def run_git(where, *args, check=True):
    done = subprocess.run(
        ["git", *args],
        cwd=where,
        capture_output=True,
        text=True,
        env={**os.environ, **IDENTITY, "GIT_TERMINAL_PROMPT": "0"},
    )
    if check and done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {done.stderr}")
    return done


def seed_remote(tmp_path):
    """A bare remote whose main carries an empty coverage history, and two clones of it."""
    origin = tmp_path / "origin.git"
    run_git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    seed = tmp_path / "seed"
    run_git(tmp_path, "init", "-q", "-b", "main", str(seed))
    (seed / "coverage-history.json").write_text(
        json.dumps({"started": "2026-12-26", "points": []}, indent=1) + "\n",
        encoding="utf-8",
    )
    run_git(seed, "add", "coverage-history.json")
    run_git(seed, "commit", "-q", "-m", "seed the coverage history")
    run_git(seed, "push", "-q", str(origin), "main")
    first = tmp_path / "first"
    second = tmp_path / "second"
    for clone in (first, second):
        run_git(tmp_path, "clone", "-q", str(origin), str(clone))
    return origin, first, second


def record(clone, run_id, attempts=None, jacoco=JACOCO):
    """Run the step the way a workflow does: record this run's point, then push it."""
    xml = clone / "jacoco.xml"
    xml.write_text(jacoco, encoding="utf-8")
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    if attempts is not None:
        env["COVERAGE_ATTEMPTS"] = str(attempts)
    return subprocess.run(
        [
            "sh",
            str(SCRIPT),
            sys.executable,
            str(APPENDER),
            "--jacoco",
            str(xml),
            "--history",
            "coverage-history.json",
            "--run-id",
            str(run_id),
            "--now",
            f"2026-12-26T10:{run_id % 60:02d}:00Z",
        ],
        cwd=clone,
        capture_output=True,
        text=True,
        env=env,
    )


def points(origin, tmp_path):
    """The run ids in the remote's history, read from a fresh clone of it."""
    reader = tmp_path / f"reader-{len(list(tmp_path.iterdir()))}"
    run_git(tmp_path, "clone", "-q", str(origin), str(reader))
    doc = json.loads((reader / "coverage-history.json").read_text(encoding="utf-8"))
    return [str(point["run_id"]) for point in doc["points"]]


def test_a_run_that_loses_the_push_still_lands_its_point(tmp_path):
    origin, first, second = seed_remote(tmp_path)

    # The first job records and pushes while the second is still working.
    won = record(first, 1001)
    assert won.returncode == 0, won.stderr
    assert "attempt 1" in won.stdout

    # The second job's push is rejected: its commit sits on the head the first one replaced.
    lost = record(second, 1002, jacoco=JACOCO_SECOND)
    assert lost.returncode == 0, lost.stderr
    assert "attempt 2" in lost.stdout

    assert points(origin, tmp_path) == ["1001", "1002"]
    # Both records are on the remote's own line of history, not one replacing the other.
    subjects = run_git(origin, "log", "--format=%s", "main").stdout.splitlines()
    assert subjects == [
        "chore: record this run's coverage",
        "chore: record this run's coverage",
        "seed the coverage history",
    ]


def test_a_run_that_cannot_push_fails_instead_of_looking_green(tmp_path):
    origin, first, second = seed_remote(tmp_path)
    assert record(first, 1001).returncode == 0

    gave_up = record(second, 1002, attempts=1)

    assert gave_up.returncode == 1
    assert "no coverage point was recorded" in gave_up.stderr
    assert points(origin, tmp_path) == ["1001"]


def test_a_second_run_of_the_same_id_records_nothing(tmp_path):
    origin, first, _ = seed_remote(tmp_path)
    assert record(first, 1001).returncode == 0

    again = record(first, 1001)

    assert again.returncode == 0, again.stderr
    assert "this run is already recorded" in again.stdout
    assert points(origin, tmp_path) == ["1001"]
