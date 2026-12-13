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
- **Map data:** `data/` plus the generators and consistency tests in
  `tools/` (`build_map_asset.py`, `build_journey_data.py`, `test_route_map.py`,
  `test_journey_meter.py`). Stop lists come from
  the TransJakarta operator GTFS; the 4D branch list is from jaGOdetabek
  and halte.id. Route patterns and temporary stops can change - this is an
  overview map, not live arrival information.

Releases are GitHub pre-releases carrying only `tuju-vX.Y.Z.apk` (GitHub's asset digest is the checksum), and are listed on the family gallery at
https://vanipy.com/kaji/apk/. Updates are manual: install the latest APK over the existing app; there is no in-app updater.

The roadmap is the [Roadmap](#roadmap): one line per item, each pointing at its issue.

## Roadmap

Ideas, not built yet.

- **Journey pill (idea).** While the journey meter runs on Android 16, show a Live Update (promoted ongoing notification): elapsed time against the stop-to-stop estimate as the status-bar chip, with an Arrived/Stop action. The pill lives only for a real, user-started journey (meter on) and ends when the journey does; below Android 16 it degrades to a normal ongoing notification. GPS stays opt-in and screen-on-only as it is today. Background: [Continue Reading pill](https://vanipy.com/kaji/continue-reading-pill/). Nothing built. Tracked as issue #3.

License: AGPL-3.0 (see LICENSE).

---

Built with AI assistance (Instinct and others). Not everything has been reviewed by Irvan.
