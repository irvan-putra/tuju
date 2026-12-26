# Selected outbound stop sequences

Stop names, IDs and order are from the TransJakarta operator GTFS feed:
https://gtfs.transjakarta.co.id/files/file_gtfs.zip

Downloaded and checked 18 November 2026, re-downloaded 10 December 2026 for the
Cik Ditiro venue check (4C-R09 / 4C-R10). `route-stops.json` records the feed's
SHA-256, selected trip IDs, exact stop IDs and original sequence numbers. Only
relevant segments are retained; the full feed is not bundled. These are scheduled
patterns, not proof a bus is operating now. Never reverse a sequence to invent the
return journey. The selected patterns matter:

- 4: `4-R26`, Galunggung via Saharjo, includes Matraman and Pasar Rumput.
  Other corridor 4 patterns can skip these stops.
- 6: `6-R04`, Galunggung toward Ragunan, get off at Simpang Ragunan Ar-Raudhah.
- 7E: `7E-R05`, Kampung Rambutan-bound, Masjid Ar-Raudhah to Jln. Gabus Raya.
  Phe Tower Kebagusan and Baung belong to the opposite direction, not this leg.
- 10: `10-R01`, PGC-bound, Kayu Putih Rawasari to Cawang Sentral.
- 9: `9-R01`, Pluit-bound, Cawang Sentral to Tanjung Duren Arah Barat.
- 4C: `4C-R09`, Bundaran Senayan-bound, Pramuka BPKP 2 to Tugu Proklamasi.
- 5M: `5M-L04`, Tanah Abang via Cikini loop, Matraman 3 to JPO Blok E.
  Other variants differ. Operator notice independently confirms Matraman 3 rather
  than Simpang Matraman for the 5M boarding:
  https://transjakarta.co.id/berita/penyesuaian-rute-kampung-melayu-tanah-abang-via-cikini-5m
- 4C to Menteng, for Kopi Se-Indonesia Signature Menteng (Jl. Teuku Cik Ditiro 51,
  added 10 Dec 2026): the same `4C-R09` trip serves **Gedung Wanita** (`B00604P`),
  11 stops and about 23 minutes scheduled from Pramuka BPKP 2, and that is the
  closest 4C alight for the venue (~210 m on foot, Google walking). The homebound
  direction is `4C-R10`: walk ~450 m to **Surabaya** (`B05564P`) and ride to
  Pramuka BPKP 1, about 21 minutes. `4C-R10` does not serve Gedung Wanita, so the
  return is a different stop, not a reversed outbound leg. The 5M loop stop
  Teuku Cik Ditiro (`B05730P`) is ~30 m from the door but needs a change from the
  4C at Masjid Jami Matraman. Feed re-downloaded and checked 10 December 2026.
- Turnaround (drawn in the all-stops map - the 7E leg continues past Gabus Raya
  to Flyover Raya Bogor and the Ragunan-bound return runs back up the left side
  past Baung to Phe Tower Kebagusan beside the venue; a single venue marker
  between the two directions carries the dashed walks, and the road between the
  directions is drawn there with the pedestrian bridge between the Mujair and
  Phe Tower stops; plus a text card in the Arkadia section): the Flyover
  Raya Bogor stop name appears in both 7E direction listings - Kampung
  Rambutan-bound stop 14 of 21, Ragunan-bound stop 8 of 24 - and it is the first
  stop past Jln. Gabus Raya shared by both patterns, so the shortest candidate
  turnaround on paper (the physical interchange is not verified). Verified 18 Nov
  2026
  from Catenary's GTFS rendering
  (https://catenarymaps.org/en/agency/Transjakarta/route/7e), cross-checked with
  jaGOdetabek (https://jagodetabek.id/lin/TJ7E, stop G00315). The official feed
  had no DNS A record at that moment, so the return-leg stop names are not in
  route-stops.json. Firsthand on-site check the same day: the two 7E directions
  stop on opposite road sides by the venue - Jln. Gabus Raya (Kampung
  Rambutan-bound) is across the road, reached by a short walk back
  via the pedestrian bridge between the Mujair and Phe Tower stops - while the venue sits
  beside Phe Tower Kebagusan (Ragunan-bound); Jln. Gabus Raya (far side) and
  Baung (venue side) are both farther along toward Kampung Rambutan. The dashed switch in the
  map still marks an unverified physical link, and the map otherwise stays
  listed-direction-only.

The 4C and 5M share Masjid Jami Matraman and Tugu Proklamasi; the diagram draws
those shared stops once. The corridor 10-to-9 change uses different platform IDs
at Cawang Sentral, not a reversed trip. Galunggung has different boarding records
for 4 and 6, so the existing unconfirmed paid-area continuity caveat remains.
Walking distances and destination closeups are retained from the existing page,
not derived from GTFS. GTFS supplies neither walking distances nor fare-policy
assurances. Older aggregator lists differ, so they are not merged into this map.

## Rebuild

```
python tools/import_stops.py /path/to/file_gtfs.zip
python tools/build_route_map.py
python android/tools/build_map_asset.py
python tools/test_route_map.py
python android/tools/build_map_asset.py --check
```

Review trip IDs, directional endpoints and source changes before refreshing. The
map deliberately starts fit-to-screen; pinch zoom is needed to read all labels on
a phone. SVG text stays sharp when zoomed. No added app permissions or network.

## Arkadia homebound options (0.1.5)

`return-stops.json` stores independently listed directional sequences from Catenary's
TransJakarta GTFS rendering, checked 18 November 2026. It is not a new official
feed download: that host could not be resolved. Each segment records its source URL.
7E starts beside the venue toward Ragunan. The northbound 6 includes Flyover
Kuningan; the 4 homeward leg uses the listed Pulo Gadung pattern, not a reversed
outbound route. The separate Gojek alternative joins 7F at Flyover Raya Bogor. The 7F
Juanda-direction order is cross-checked against an e-kompas route listing
(2024-05-08,
https://e-kompas.id/rute-transjakarta-7f-kampung-rambutan-juanda-dan-halte-pemberhentiannya-e-kompas-id-otomotif/):
same six-stop order from Flyover Raya Bogor to Kayu Putih Rawasari, whose last
three names match the first three stops of the official 10 pattern, so the map
draws those station areas once on a shared two-way spine.
Both are drawn below the outbound schematic in the same SVG and offline asset.
No precise Ragunan transfer access, paid-area continuity, ride time, empty bus,
seat availability or late 7F operation is promised. Existing firsthand fare
observations for the earlier outbound journey remain unchanged.

## Ragunan connection correction, 19 November 2026

The selected return itinerary is no longer drawn as a direct 7E ride to the
Ragunan destination. Its selected 7E leg ends at Department of Agriculture
Busway Shelter (platform A-B), which is the same station as Simpang Ragunan
Ar-Raudhah (his word). Corridor 6 links this station with Ragunan - the
destination pin - in both directions. The ride home boards 6 / 6A there toward
Galunggung - the direction, not the transfer - and changes at Patra Kuningan
to 4D for Simpang Pramuka 1, per his Maps listing. A same-day 6N continuation
(Term. Ragunan via Kemang) turned out to be a red herring and was removed.
The alternative 7A/D21 arrival ends at Masjid Ar-Raudhah, which the rider
confirmed is the same station where the Kampung Rambutan-bound 7E begins,
about 140 m on foot via Akses A from the Department shelter. These
itinerary-specific corrections supersede the earlier 7E endpoint assumption
in the selected return snapshot. They are not a fresh route-wide GTFS import
or a claim that no other 7E pattern exists.

Department of Agriculture and Simpang Ragunan Ar-Raudhah are drawn as one
station with both names; the Masjid Ar-Raudhah curbside stop stays a distinct
drawn place joined by the 140 m walk, and no paid-gate or fare continuity
between 7E and corridor 6 is claimed. All other selected routes and the
firsthand paid-area Flyover Raya Bogor turnaround are retained. Website,
enlarged map and offline asset are rebuilt together; this source correction
does not update installed APKs.

## BSD and Grand Indonesia extension, 22 November 2026

New segments use the operator feed downloaded today, SHA-256
6f0c4f9161f3e930efe72d0cefc205dcbcb5fd74d9b8f013a3343d23131fc297.
S11-L05 sequence 30 through 51 runs from Jln. Gelong Baru Utara to Serpong BSD.
S11-R05 independently supplies the return to Taman Anggrek. S11 does not reach
The Breeze itself. Google Maps walking directions measured about 450 m / 6 min
from Central Park by JPO and about 2.2 km / 29 min from Serpong BSD to The Breeze.
These pedestrian routes have not been checked on site.

4C-R09 is extended to Tosari 3 for Grand Indonesia. 4C-R10 supplies the return
from Tosari 2 to Megaria, where it rejoins the existing Cikini homebound spine.
The common 4C/5M stretch through SMPN 8 is drawn once with both service colors.
The feed hash on the original snapshot is retained for older segments;
extension_feed_sha256 records this download. No network or permission change.

## Return legs for corridor 9 / 10 and shared S11 / S61 spines

`return-central-park.json` lists the return stops for 9 (GTFS trip 9-R02, Tanjung Duren Arah Timur to Cawang Sentral) and 10 (10-R02, Cawang Sentral to Kayu Putih Rawasari), read from the operator GTFS feed dated 2026-11-20. They are direction-specific trips, not the outbound list reversed. The map draws S11 and S61 outbound and return stops on one spine when their GTFS coordinates are within about 130 m (outbound labels right, return labels left). Stops farther apart keep separate rows. Co-located rows are not claimed to be one boarding point. The red 4C and 5M out/return columns are not yet merged this way.

## Senayan Park (Pulau Satu), 16 December 2026

The 20 December ceremony venue, Jl. Gerbang Pemuda No. 3, Gelora. The operator
feed was re-downloaded the same day and is byte-identical to the 20 November file
(SHA-256 `6f0c4f91...`, already recorded here as `extension_feed_sha256`), so no
stop sequence in `route-stops.json` changed. The nearest stops were computed from
the feed's own coordinates against the venue at -6.21252, 106.80386 (OpenStreetMap
"Senayan Park", Jalan Gerbang Pemuda, Gelora, Tanah Abang):

- **Gelora Bung Karno 1** (`B00611P`), on `4C-R09` toward Bundaran Senayan: 21
  stops and about 52 minutes scheduled from Pramuka BPKP 2.
- **Gelora Bung Karno 2** (`B00612P`), on the homebound `4C-L05` loop: 23 stops
  and about 53 minutes to Pramuka BPKP 1.
- **Taman Ria** (`B05648P`) is the closest stop of all, about 180 m, but only the
  feeders 1B, 1F and 8N serve it: a second fare, and 1F reaches it only on its
  eastbound half.
- **Gerbang Pemuda** (`G00077` westbound, `G00080` eastbound; corridor 9 plus
  1W, 3F, 7R, 9A, 10H, S61, T31) is about 1.3 km on foot and needs a change at
  Cawang Sentral; 10 to Cawang Sentral then 9 is roughly 20 minutes longer than
  the one-seat 4C.

Walking distances are OSM foot routing (routing.openstreetmap.de), 16 December
2026: 1.78 km / 24 min from Gelora Bung Karno 1 and 1.70 km / 23 min from Gelora
Bung Karno 2, both along the GBK ring road. They have not been walked on the
ground. No gate, paid-area or fare claim is added beyond the single 4C fare.

## BINUS International JWC Campus (Senayan), 19 December 2026

The AI for Indonesia Hackathon venue, Saturday 30 January 2027: Jl. Hang Lekir I
No. 6, Senayan, Kebayoran Baru. The Luma event page (luma.com/d3ca06te) names the
campus and runs 09:00 registration to 20:30 wrap-up in Jakarta time; its place
point (-6.22899, 106.79676) agrees with OSM's "Binus University" way
(-6.22889, 106.79677) within about 12 m. The other BINUS pins on the map are the
Alam Sutera campus and its mall extension, a different site in Tangerang.

The operator feed was re-downloaded the same day and is byte-identical to the
20 November file (SHA-256 `6f0c4f91...`, already recorded here as
`extension_feed_sha256`), so no stop sequence in `route-stops.json` changed.
Both legs are one seat on the 4C:

- **Out**: `4C-R09` toward Bundaran Senayan from Pramuka BPKP 2, off at
  **Bundaran Senayan 1** (`B00221P`): 23 stops and 54 minutes scheduled
  (05:34:49 to 06:28:54 on the recorded trip).
- **Home**: **Bundaran Senayan 2** (`B00222P`) is where `4C-R10` toward JIEP
  starts; 25 stops and 58 minutes scheduled to Pramuka BPKP 1 (05:00:10 to
  05:57:47). A different stop from the outbound alight, not a reversed leg.
- Summitmas (`B05544P`) is one stop earlier outbound (22 stops, 53 minutes) but
  a longer walk, so the map alights at Bundaran Senayan 1.
- The closest stop of all is **Kampus Senayan** (`B01810P`), about 35 m from the
  campus, but only the 8N feeder (Kebayoran - Petamburan via Asia Afrika) serves
  it: a second fare, and it does not connect from Pramuka.

Walking distances are OSM foot routing (routing.openstreetmap.de), 19 December
2026: 745 m / 10 min from Bundaran Senayan 1 to the campus, 522 m / 7 min from
Bundaran Senayan 2, and 1052 m / 14 min from Summitmas. They have not been walked
on the ground. No gate, paid-area or fare claim is added beyond the single 4C
fare each way.

## Mega Kuningan, 26 December 2026

The Kuningan Timur office district in Setiabudi, asked for as a destination. The
operator feed was re-downloaded the same day and is byte-identical to the 20
November file (SHA-256 `6f0c4f91...`), so no other stop sequence changed. That
download also replaced the 4D segment, which had been built from jaGOdetabek and
halte.id on 18 November when the feed was unreachable: trip `4D-L08` (Pulo Gadung -
Kuningan) carries the whole pattern and is now the source. The selected leg runs
Simpang Pramuka 2 to Patra Kuningan, and its last three stops carry the feed's own
IDs (`G00286` Rasuna Said, `G00282` Kuningan, `G00280` Patra Kuningan) instead of
corridor 6's northbound platforms. `transjakarta.co.id/rute` lists the corridor as
"4D PULO GADUNG - KUNINGAN" under BRT, so its current terminus is Kuningan, not
Rasuna Said.

Both legs are one seat on the 4D, no transfer:

- **Out**: `4D-L08` from Simpang Pramuka 2, off at **Kuningan** (`G00282`): 14 stops
  and 57 minutes scheduled (05:22:52 to 06:20:43 on the recorded trip).
- **Home**: the return run starts at **Patra Kuningan** (`G00278`), the turnaround
  after the terminus; 13 stops and 59 minutes scheduled back to Simpang Pramuka 1.
  That is where the bus begins its run back, not the outbound leg reversed.
- The feed gives a 900 s headway, 05:00-22:00, and one fare.

Walking distances are OSM foot routing (routing.openstreetmap.de), 26 December 2026,
to the district's ring road by the JW Marriott (OSM's "Mega Kuningan" commercial
area, Jl. Mega Kuningan Timur I): 1.20 km / 16 min from Kuningan and 1.20 km / 16 min
from Patra Kuningan. They have not been walked on the ground.

The closest stops of all are on Jl. Prof. Dr. Satrio, 350-580 m from the district:
**Mega Kuningan** (`B02396P`), Pos Polisi Satrio, Ambassador and Lotte Mall Kuningan 1,
served only by the integration routes 5F, 6D and 6K plus the JAK.48A mikrotrans, which
means a change and a fresh tap. Corridor 9's **Denpasar Arah Timur** (`G00427`) is
702 m / 9 min on foot but needs the change at Cawang Sentral. Corridor 6's Kuningan
stop is the same station area as the 4D's, so 4 then 6 with a change at Galunggung
reaches the same alight; the map keeps the one-seat 4D because paid-area continuity
at Galunggung is still unverified.
