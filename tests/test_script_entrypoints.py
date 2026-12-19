"""The tools as scripts, and the map's row alignment.

Each script has an entry point that only the command line exercises, and the
map builder has a function the committed data does not reach. Both are covered
here: the scripts are run the way a person runs them, and the alignment is
called through the namespace the script itself defines.
"""

import json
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
            self.saved[name] = (ROOT / name).read_bytes()
        return self

    def __exit__(self, *exc):
        for name, body in self.saved.items():
            path = ROOT / name
            if path.read_bytes() != body:
                path.write_bytes(body)
        return False


def test_merged_rows_aligns_a_pair_and_keeps_the_rest_apart():
    with Snapshot("data/all-stops.svg", "index.html"):
        namespace = runpy.run_path(
            str(ROOT / "tools/build_route_map.py"), run_name="__main__"
        )
    globals_of_script = namespace["merged_rows"].__globals__
    globals_of_script["GX"] = {
        "stops": {
            "A": {"lat": -6.2, "lon": 106.8, "name": "Alpha"},
            "B": {"lat": -6.3, "lon": 106.9, "name": "Bravo"},
        },
        "name_points": {
            "alpha": [{"lat": -6.2001, "lon": 106.8001}],
            "charlie": [{"lat": -6.4, "lon": 107.0}],
        },
    }
    rows = namespace["merged_rows"](
        [{"id": "A", "name": "Alpha"}, {"id": "B", "name": "Bravo"}],
        ["Charlie", "Alpha"],
    )
    outbound = [row[0] for row in rows if row[0]]
    returning = [row[1] for row in rows if row[1]]
    assert outbound == ["Alpha", "Bravo"]
    assert returning == ["Alpha", "Charlie"]
    paired = [row for row in rows if row[0] and row[1]]
    assert paired and isinstance(paired[0][2], int)


def test_import_stops_writes_the_segments_it_was_given(tmp_path, monkeypatch, capsys):
    sys.path.insert(0, str(ROOT / "tests"))
    from tests.test_feed_tools import feed_bytes

    feed = tmp_path / "feed.zip"
    feed.write_bytes(feed_bytes())
    monkeypatch.setattr(sys, "argv", ["import_stops.py", str(feed)])
    with Snapshot("data/route-stops.json"):
        runpy.run_path(str(ROOT / "tools/import_stops.py"), run_name="__main__")
        written = json.loads(
            (ROOT / "data/route-stops.json").read_text(encoding="utf-8")
        )
    assert written["segments"]
    assert "route-stops.json" in capsys.readouterr().out


def test_refresh_gtfs_extract_runs_as_a_script(tmp_path, monkeypatch, capsys):
    import io

    from tests.test_feed_tools import feed_bytes

    class Response(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    blob = feed_bytes()
    monkeypatch.setattr("urllib.request.urlopen", lambda url, timeout: Response(blob))
    with Snapshot("data/gtfs-extract.json"):
        runpy.run_path(str(ROOT / "tools/refresh_gtfs_extract.py"), run_name="__main__")
        written = json.loads(
            (ROOT / "data/gtfs-extract.json").read_text(encoding="utf-8")
        )
    assert written["stops"]
    assert "wrote" in capsys.readouterr().out


def test_the_walk_router_runs_as_a_script(tmp_path, capsys, monkeypatch):
    svg = tmp_path / "empty.svg"
    svg.write_text(
        '<svg viewBox="0 0 400 400" xmlns="http://www.w3.org/2000/svg"><g id="empty"></g></svg>',
        encoding="utf-8",
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "route_walk_links.py",
            "50",
            "50",
            "50",
            "50",
            "--svg",
            str(svg),
            "--cell",
            "50",
        ],
    )
    runpy.run_path(str(ROOT / "tools/route_walk_links.py"), run_name="__main__")
    captured = capsys.readouterr()
    assert captured.out.startswith("M ")
    assert "corners=" in captured.err


def test_the_layout_score_runs_as_a_script(capsys, monkeypatch):
    monkeypatch.setattr(
        sys, "argv", ["score_route_map.py", str(ROOT / "data/all-stops.svg")]
    )
    runpy.run_path(str(ROOT / "tools/score_route_map.py"), run_name="__main__")
    out = capsys.readouterr().out
    assert "crossings=" in out or "layout score" in out


def test_the_packer_runs_as_a_script(tmp_path, capsys, monkeypatch):
    spec = {
        "width": 600,
        "blocks": [
            {"id": "a", "w": 100, "h": 60, "ports": {}},
            {"id": "b", "w": 80, "h": 40, "ports": {}},
        ],
        "links": [],
    }
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["pack_columns.py", str(path)])
    runpy.run_path(str(ROOT / "tools/pack_columns.py"), run_name="__main__")
    assert capsys.readouterr().out
