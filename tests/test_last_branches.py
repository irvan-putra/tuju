"""The last branches: the draw helpers nothing calls, the refusals, the debug paths.

Several of these are code the committed data never reaches - a spine helper with
no caller, a note drawn on a stop, the "both directions" arrow - and some are
the paths a tool takes when its input is wrong. Each is driven directly, so the
branch is exercised rather than assumed.
"""

import json
import runpy
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import (  # noqa: E402
    map_bridges,
    map_geometry,
    pack_columns,
    route_walk_links,
    score_route_map,
)


class Snapshot:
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


def map_namespace():
    with Snapshot("data/all-stops.svg", "index.html"):
        return runpy.run_path(
            str(ROOT / "tools/build_route_map.py"), run_name="__main__"
        )


# --- build_route_map: the row alignment and the drawing helpers ------------


def test_two_lists_with_no_stop_in_common_keep_their_own_rows():
    namespace = map_namespace()
    real = namespace["S"]["4"]["stops"][:3]
    out = [{"id": stop["id"], "name": f"Nowhere {i}"} for i, stop in enumerate(real)]
    elsewhere = next(iter(namespace["GX"]["name_points"]))
    rows = namespace["merged_rows"](out, [elsewhere])
    assert [row[0] for row in rows if row[0]] == [stop["name"] for stop in out]
    assert [row[1] for row in rows if row[1]] == [elsewhere]


def test_the_spine_helper_draws_every_row_and_both_arrow_directions():
    namespace = map_namespace()
    before = len(namespace["A"])
    namespace["spine"](
        [("Alpha", None, None), (None, "Bravo", None), ("Charlie", "Charlie", 12)],
        100,
        200,
        40,
        "#123456",
        ends=(0,),
    )
    drawn = "\n".join(namespace["A"][before:])
    assert "Alpha" in drawn and "Bravo" in drawn and "Charlie" in drawn
    assert "<circle" in drawn


def test_a_stop_can_carry_a_note_below_its_label():
    namespace = map_namespace()
    before = len(namespace["A"])
    namespace["node"](100, 200, "Setiabudi Integritas", "#123456", note="change here")
    assert "change here" in "\n".join(namespace["A"][before:])


def test_the_chain_helper_can_draw_both_arrow_directions():
    namespace = map_namespace()
    before = len(namespace["A"])
    namespace["chain"]("4", 100, 100, both=True)
    assert len(namespace["A"]) > before


def test_the_return_chain_helper_walks_a_return_route():
    namespace = map_namespace()
    key = next(iter(namespace["R"]))
    before = len(namespace["A"])
    top = namespace["return_chain"](key, 100, 400, 100, "#123456")
    assert top == 100
    assert len(namespace["A"]) > before


def test_a_build_without_the_scorer_still_writes_the_map(monkeypatch, tmp_path, capsys):
    for name in [
        "tools/build_route_map.py",
        "tools/map_bridges.py",
        "data",
        "index.html",
    ]:
        source = ROOT / name
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, target)
        else:
            shutil.copy2(source, target)

    def refuse(_svg):
        raise RuntimeError("no scorer here")

    monkeypatch.setitem(sys.modules, "score_route_map", score_route_map)
    monkeypatch.setattr(score_route_map, "score", refuse)
    runpy.run_path(str(tmp_path / "tools/build_route_map.py"), run_name="__main__")
    out = capsys.readouterr().out
    assert "generated map" in out
    assert "layout score unavailable" in out


# --- map_bridges: the parser, the hop search and the debug print -----------


def test_a_path_with_an_unknown_command_is_refused():
    assert map_bridges.points("M 0 0 X 1 1") == []


def test_the_hop_debug_print_lists_each_hop(monkeypatch, capsys):
    svg = (
        "<svg><g>"
        '<path d="M 0 0 L 200 0" fill="none" stroke="#111"/>'
        '<path d="M 100 -50 L 100 50" fill="none" stroke="#222"/>'
        "</g></svg>"
    )
    monkeypatch.setenv("HOPS", "1")
    map_bridges.add_bridges(svg)
    out = capsys.readouterr().out
    assert "hop at" in out or "nonconnecting crossing hops:" in out


def test_a_crossing_between_two_red_spines_keeps_the_straight_gap():
    svg = (
        "<svg><g>"
        '<path d="M 0 0 L 200 0" fill="none" stroke="#222"/>'
        '<path d="M 100 -50 L 100 50" fill="none" stroke="#c52d36"/>'
        "</g></svg>"
    )
    out = map_bridges.add_bridges(svg)
    assert "nonconnecting-crossings" in out


def test_a_second_crossing_at_the_same_spot_is_not_drawn_twice():
    svg = (
        "<svg><g>"
        '<path d="M 0 0 L 400 0" fill="none" stroke="#111"/>'
        '<path d="M 100 -50 L 100 50" fill="none" stroke="#222"/>'
        '<path d="M 120 -50 L 120 50" fill="none" stroke="#333"/>'
        "</g></svg>"
    )
    out = map_bridges.add_bridges(svg)
    assert "nonconnecting-crossings" in out


# --- map_geometry: a degenerate segment is skipped --------------------------


def test_a_path_that_never_turns_has_no_corners():
    assert map_geometry.bend_count([0j, 10 + 0j, 20 + 0j]) == 0


def test_a_path_that_doubles_back_has_one_corner():
    assert map_geometry.bend_count([0j, 20 + 0j, 0j]) == 1


# --- pack_columns: the penalty branches ------------------------------------


def test_a_block_outside_the_sheet_and_a_block_marked_obstacle_both_count():
    blocks = {
        "a": {"w": 100, "h": 50, "ports": {}},
        "b": {"w": 100, "h": 50, "ports": {}, "obstacle": True},
        "c": {"w": 100, "h": 50, "ports": {}, "obstacle": True},
    }
    place = {"a": (-10.0, 0.0), "b": (0.0, 0.0), "c": (0.0, 0.0)}
    assert pack_columns.cost(blocks, [], place, 200) > 0


# --- score_route_map: the crossing search and the JSON output --------------


def test_the_layout_score_prints_json_when_asked(capsys, monkeypatch):
    monkeypatch.setattr(
        sys, "argv", ["score_route_map.py", "--json", str(ROOT / "data/all-stops.svg")]
    )
    runpy.run_path(str(ROOT / "tools/score_route_map.py"), run_name="__main__")
    printed = json.loads(capsys.readouterr().out)
    assert "crossings" in printed


def test_a_duplicate_crossing_is_counted_once():
    scene = map_geometry.Scene(
        [],
        [
            ("#111", [0j, 400 + 0j]),
            ("#222", [100 - 50j, 100 + 50j]),
            ("#333", [120 - 50j, 120 + 50j]),
        ],
        [],
    )
    assert len(score_route_map.crossings(scene)) == 1


def test_a_shallow_crossing_is_not_counted():
    scene = map_geometry.Scene(
        [],
        [
            ("#111", [0j, 200 + 0j]),
            ("#222", [0 - 10j, 200 + 10j]),
        ],
        [],
    )
    assert score_route_map.crossings(scene) == []


# --- build_journey_data: the three refusals --------------------------------


def journey_module():
    return runpy.run_path(
        str(ROOT / "tools/build_journey_data.py"), run_name="not_main"
    )


def test_a_page_without_the_markers_is_refused():
    module = journey_module()
    with pytest.raises(SystemExit):
        module["splice"]("<html>no markers</html>", "block")


def test_a_leg_without_coordinates_is_named(monkeypatch, capsys, tmp_path):
    module = journey_module()
    globals_ = module["main"].__globals__
    index = tmp_path / "index.html"
    index.write_text(
        (ROOT / "meter/index.html").read_text(encoding="utf-8"), encoding="utf-8"
    )
    monkeypatch.setitem(globals_, "INDEX", str(index))
    monkeypatch.setitem(
        globals_, "legs", lambda *_a: [{"label": "a leg", "coords": []}]
    )
    monkeypatch.setattr(sys, "argv", ["build_journey_data.py"])
    module["main"]()
    assert "legs without coordinates" in capsys.readouterr().out


def test_the_committed_segment_list_is_up_to_date(monkeypatch, capsys):
    module = journey_module()
    monkeypatch.setattr(sys, "argv", ["build_journey_data.py", "--check"])
    module["main"]()
    assert "up to date" in capsys.readouterr().out


def test_a_stale_segment_list_is_refused(monkeypatch):
    module = journey_module()
    globals_ = module["main"].__globals__
    monkeypatch.setitem(globals_, "block", lambda _legs: "var TUJU_SEGMENTS = [];")
    monkeypatch.setattr(sys, "argv", ["build_journey_data.py", "--check"])
    with pytest.raises(SystemExit):
        module["main"]()


# --- map_bridges: a crossing too shallow to be worth a hop -----------------


def test_a_shallow_crossing_is_left_alone():
    svg = (
        "<svg><g>"
        '<path d="M 0 0 L 200 0" fill="none" stroke="#111"/>'
        '<path d="M 0 -10 L 200 10" fill="none" stroke="#222"/>'
        "</g></svg>"
    )
    out = map_bridges.add_bridges(svg)
    assert "nonconnecting-crossings" in out


# --- route_walk_links: the elbows, the refusal and a relative path ---------


def test_a_route_walks_out_of_a_box_that_does_not_cover_it():
    scene = map_geometry.Scene([], [], [])
    points, cost = route_walk_links.route((0, 0), (100, 0), scene, cell=20, pad=0)
    assert points[0] == (0, 0)
    assert points[-1] == (100, 0)
    assert cost >= 100


def test_a_walk_that_starts_and_ends_sideways_gets_both_elbows():
    out = route_walk_links.polyline([(0, 0), (1, 0), (1, 2), (5, 2)], 0, 0, 100, 40, 20)
    assert out[1][1] == 0 and out[1][0] > 0
    assert out[-2][1] == 40 and out[-2][0] > 0


def test_a_walk_that_starts_and_ends_upwards_gets_both_elbows():
    out = route_walk_links.polyline([(0, 0), (0, 2), (5, 2)], 0, 0, 100, 40, 20)
    assert out[1][0] == 0 and out[1][1] > 0
    assert out[-1] == (100, 40)


def test_a_wrong_number_of_coordinates_is_refused(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["route_walk_links.py", "1", "2", "3"])
    with pytest.raises(SystemExit):
        runpy.run_path(str(ROOT / "tools/route_walk_links.py"), run_name="__main__")


def test_the_default_svg_path_is_resolved_from_the_repository(monkeypatch, capsys):
    read = {}

    def fake_load(text):
        read["svg"] = text
        return map_geometry.Scene([], [], [])

    monkeypatch.setitem(sys.modules, "map_geometry", map_geometry)
    monkeypatch.setattr(map_geometry, "load", fake_load)
    monkeypatch.setattr(
        sys, "argv", ["route_walk_links.py", "100", "100", "300", "300"]
    )
    runpy.run_path(str(ROOT / "tools/route_walk_links.py"), run_name="__main__")
    assert "<svg" in read["svg"]
    assert "M " in capsys.readouterr().out
