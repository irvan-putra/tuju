# tuju

Offline TransJakarta busway-route overview map for one fixed set of routes.
Three tabs: Home (the map: pinch to zoom, drag to pan), Meter (journey meter:
ride timer with stop-to-stop estimate, optional GPS distance) and Review (walk-review checklist).

- **Web:** `index.html` (Home), `meter/index.html` and `review/index.html`, published at https://vanipy.com/tuju/
- **Android:** `android/` wraps the same map and meter as an offline app
  (`com.vanipy.tuju`). Everything is bundled; the app has no network
  permission. Location is asked only if you switch the meter's GPS distance
  on, and is used only while the screen is open. Signed with the tuju key;
  every release pins the expected signing certificate in `release.yml`.
- **Map data:** `data/` plus the generators in `tools/` (`build_route_map.py`,
  `build_journey_data.py`) and their tests in `tests/`. Stop lists come from
  the TransJakarta operator GTFS; the 4D branch list is from jaGOdetabek
  and halte.id. Route patterns and temporary stops can change - this is an
  overview map, not live arrival information.

Releases are GitHub pre-releases carrying only `tuju-vX.Y.Z.apk` (GitHub's asset digest is the checksum), and are listed on the family gallery at
https://vanipy.com/kaji/apk/. Updates are manual: install the latest APK over the existing app; there is no in-app updater.

The roadmap is the [Roadmap](#roadmap): one line per item, each pointing at its issue.

## Roadmap

Ideas, not built yet.

- **Journey pill (idea).** While the journey meter runs on Android 16, show a Live Update (promoted ongoing notification): elapsed time against the stop-to-stop estimate as the status-bar chip, with an Arrived/Stop action. The pill lives only for a real, user-started journey (meter on) and ends when the journey does; below Android 16 it degrades to a normal ongoing notification. GPS stays opt-in and screen-on-only as it is today. Background: [Continue Reading pill](https://vanipy.com/kaji/continue-reading-pill/). Nothing built. Tracked as issue #3.

- **Closure (idea).** Pick a halte or a corridor and see which of the map's legs break, the halves they break into, and where a change still joins them. The graph is already in `data/route-stops.json`: 21 segments over 229 stops, 39 of them shared between segments. Offline, like the rest of the map. Background: [Skyline Map](https://vanipy.com/kaji/skyline-map/). Nothing built. Tracked as issue #11.

- **Travel range (idea).** Pick a boarding stop and a budget and see the stops reachable in 15, 30 or 45 minutes, from the schedule the meter already uses. One leg at a time, because the feed carries no wait at a change and no walking leg. Background: [Skyline Map](https://vanipy.com/kaji/skyline-map/). Nothing built. Tracked as issue #12.

- [#6 tuju: one stylesheet for the rules the pages share](https://github.com/irvan-putra/tuju/issues/6)

- [#8 coverage: measure the meter and review pages in a real browser](https://github.com/irvan-putra/tuju/issues/8)
- **The journey meter.** A journey pill, so the meter's current state is on screen while a journey is being planned (#3).
- **What the map can answer.** Close a halte or a corridor and see which legs of the map break (#11); travel range, meaning what is within N minutes of a boarding stop (#12).
- **The coverage gate.** The instruction and method counters are ungated (#9); the gate reads the unit report only, and the instrumented run is measured nowhere (#10); a failing unit test leaves no report (#16).
- **The format check.** Ruff format wants to reformat the two coverage recorders (#13).

## Checks

`sh tools/check.sh` runs everything the repository checks, in one place, so the local command and
CI cannot drift apart: `ruff check` and `ruff format --check` over `tools/` and `tests/`, `pyright`
over both, and `pytest` under coverage with a **100% gate** on `tools/` - the run fails if a single
line of a tool goes unexercised. The tools come from `requirements-dev.txt`; `.github/workflows/code-checks.yml`
installs that file and runs the same script.

The Android app has its own half: `sh tools/check-android.sh` runs `spotlessCheck` (google-java-format),
the JVM unit tests under JaCoCo with the same **100% gate** on lines and branches, `lintDebug`, and the
debug build. `.github/workflows/emulator.yml` runs that list and then the app on an emulator.

License: AGPL-3.0 (see LICENSE).

---

Built with AI assistance (Instinct and others). Not everything has been reviewed by Irvan.
