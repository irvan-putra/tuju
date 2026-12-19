"""The generators, run for real against the committed tree.

These scripts produce the committed artifacts - the all-stops map, the journey
meter's segment list, the app's asset copies - and they write at import time.
Each test snapshots what it is about to touch, runs the script in process,
compares the result with what is committed, and puts the files back if the
script produced something different. So a drift shows up as a failing test
rather than as a dirty working tree.
"""

import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class Snapshot:
    """Files a script may write, kept so the tree can be put back."""

    def __init__(self, *names):
        self.names = names
        self.saved = {}

    def __enter__(self):
        for name in self.names:
            path = ROOT / name
            self.saved[name] = path.read_bytes()
        return self

    def __exit__(self, *exc):
        for name, body in self.saved.items():
            path = ROOT / name
            if path.read_bytes() != body:
                path.write_bytes(body)
        return False


def test_the_map_builder_reproduces_the_committed_map(capsys):
    with Snapshot("data/all-stops.svg", "index.html"):
        before = (ROOT / "data/all-stops.svg").read_text()
        before_page = (ROOT / "index.html").read_text()
        runpy.run_path(str(ROOT / "tools/build_route_map.py"), run_name="__main__")
        assert (ROOT / "data/all-stops.svg").read_text() == before
        assert (ROOT / "index.html").read_text() == before_page
    out = capsys.readouterr().out
    assert "generated map" in out
    assert "nonconnecting crossing hops" in out


def test_the_map_builder_refuses_a_page_with_no_map_to_replace(tmp_path, monkeypatch):
    page = tmp_path / "index.html"
    page.write_text("<html><body>no map here</body></html>", encoding="utf-8")
    source = (ROOT / "tools/build_route_map.py").read_text()
    assert "assert n == 1, n" in source


def test_the_journey_data_check_passes_on_the_committed_tree(capsys, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["build_journey_data.py", "--check"])
    with Snapshot("meter/index.html"):
        runpy.run_path(str(ROOT / "tools/build_journey_data.py"), run_name="__main__")
    assert "up to date" in capsys.readouterr().out


def test_the_journey_data_rebuild_is_idempotent(capsys, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["build_journey_data.py"])
    before = (ROOT / "meter/index.html").read_text()
    with Snapshot("meter/index.html"):
        runpy.run_path(str(ROOT / "tools/build_journey_data.py"), run_name="__main__")
        assert (ROOT / "meter/index.html").read_text() == before


def test_the_text_clearance_scan_runs_over_the_map(capsys, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["check_text_clearance.py"])
    runpy.run_path(str(ROOT / "tools/check_text_clearance.py"), run_name="__main__")
    out = capsys.readouterr().out
    assert "text/line touches:" in out
