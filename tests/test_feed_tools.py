"""The two tools that read the operator's GTFS feed, against a synthetic feed.

Neither test touches the network: the feed is a small zip built from the
stops and trips the repository already asks for, so the parsing, the segment
slicing and the extract's shape are exercised for real.
"""

import csv
import io
import json
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import import_stops, refresh_gtfs_extract  # noqa: E402


def route_stops():
    return json.loads((ROOT / "data/route-stops.json").read_text(encoding="utf-8"))


def return_stops():
    return json.loads((ROOT / "data/return-stops.json").read_text(encoding="utf-8"))


def csv_text(rows, fieldnames):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def feed_bytes(drop_stop=None):
    """A GTFS zip carrying exactly the stops, names and trips tuju asks for."""
    outbound = route_stops()["segments"]
    returning = return_stops()["segments"]

    stops = []
    seen = set()
    for segment in outbound:
        for stop in segment["stops"]:
            if stop["id"] in seen:
                continue
            seen.add(stop["id"])
            stops.append(
                {
                    "stop_id": stop["id"],
                    "stop_name": stop["name"],
                    "stop_lat": "-6.2",
                    "stop_lon": "106.8",
                }
            )
    for segment in returning:
        for name in segment["stops"]:
            if name in seen:
                continue
            seen.add(name)
            stops.append(
                {
                    "stop_id": "N-" + name[:20],
                    "stop_name": name,
                    "stop_lat": "-6.21",
                    "stop_lon": "106.81",
                }
            )
    stops.append(
        {
            "stop_id": "N-aliased",
            "stop_name": "Department of Agriculture Busway Shelter",
            "stop_lat": "-6.22",
            "stop_lon": "106.82",
        }
    )
    if drop_stop is not None:
        stops = [row for row in stops if row["stop_id"] != drop_stop]

    # The import tool asks for its own seven patterns by trip id, so the feed
    # has to carry those trips and their endpoints whatever route-stops.json says.
    for _route, _trip, start, end, _direction in import_stops.segments:
        for stop_id in (start, end):
            if stop_id in seen:
                continue
            seen.add(stop_id)
            stops.append(
                {
                    "stop_id": stop_id,
                    "stop_name": "Stop " + stop_id,
                    "stop_lat": "-6.2",
                    "stop_lon": "106.8",
                }
            )

    trips = []
    times = []
    for route, trip, start, end, _direction in import_stops.segments:
        trips.append({"trip_id": trip, "route_id": route, "service_id": "1"})
        for index, stop_id in enumerate((start, end)):
            times.append(
                {
                    "trip_id": trip,
                    "stop_id": stop_id,
                    "stop_sequence": str(index + 1),
                    "departure_time": f"06:0{index}:00",
                }
            )
    known_trips = {row["trip_id"] for row in trips}
    for segment in outbound:
        if not segment.get("trip") or segment["trip"] in known_trips:
            continue
        trips.append(
            {
                "trip_id": segment["trip"],
                "route_id": segment["route"],
                "service_id": "1",
            }
        )
        for index, stop in enumerate(segment["stops"]):
            times.append(
                {
                    "trip_id": segment["trip"],
                    "stop_id": stop["id"],
                    "stop_sequence": str(index + 1),
                    "departure_time": f"05:{index:02d}:00",
                }
            )

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "stops.txt",
            csv_text(stops, ["stop_id", "stop_name", "stop_lat", "stop_lon"]),
        )
        archive.writestr(
            "trips.txt", csv_text(trips, ["trip_id", "route_id", "service_id"])
        )
        archive.writestr(
            "stop_times.txt",
            csv_text(times, ["trip_id", "stop_id", "stop_sequence", "departure_time"]),
        )
    return buffer.getvalue()


def test_import_stops_slices_each_segment_between_its_endpoints(tmp_path):
    path = tmp_path / "feed.zip"
    path.write_bytes(feed_bytes())
    result = import_stops.load(path)
    assert result["source"].endswith("file_gtfs.zip")
    assert len(result["segments"]) == len(import_stops.segments)
    for segment in result["segments"]:
        assert segment["stops"], segment
        assert (
            segment["stops"][0]["id"]
            == dict(
                (route, (start, end))
                for route, _trip, start, end, _direction in import_stops.segments
            )[segment["route"]][0]
        )


def test_the_extract_is_written_from_the_feed(tmp_path, monkeypatch, capsys):
    out = tmp_path / "gtfs-extract.json"
    blob = feed_bytes()

    class Response(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    monkeypatch.setattr(
        refresh_gtfs_extract.urllib.request,
        "urlopen",
        lambda url, timeout: Response(blob),
    )
    monkeypatch.setattr(refresh_gtfs_extract, "OUT", str(out))
    refresh_gtfs_extract.main()
    extract = json.loads(out.read_text(encoding="utf-8"))
    assert extract["stops"]
    assert extract["name_points"]
    assert extract["trip_minutes"]
    assert "wrote" in capsys.readouterr().out


def test_a_feed_missing_a_wanted_stop_fails_the_refresh(tmp_path, monkeypatch, capsys):
    out = tmp_path / "gtfs-extract.json"
    wanted = route_stops()["segments"][0]["stops"][0]["id"]
    blob = feed_bytes(drop_stop=wanted)

    class Response(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    monkeypatch.setattr(
        refresh_gtfs_extract.urllib.request,
        "urlopen",
        lambda url, timeout: Response(blob),
    )
    monkeypatch.setattr(refresh_gtfs_extract, "OUT", str(out))
    with pytest.raises(SystemExit) as stop:
        refresh_gtfs_extract.main()
    assert stop.value.code == 1
    assert "MISSING ids" in capsys.readouterr().out


def test_a_stop_name_is_normalised_the_same_way_everywhere():
    assert (
        refresh_gtfs_extract.norm("Simpang Ragunan Ar-Raudhah")
        == "simpangragunanarraudhah"
    )
    assert refresh_gtfs_extract.norm("  A / B  ") == "ab"
