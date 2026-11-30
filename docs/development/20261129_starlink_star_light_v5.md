Continue refinements finished at the end of
20261109_starlink_star_light_v3.md

SLSL4 starlink starchart

This task is to generate historical astro and orbital plates. Generate the four selected plates as per previous, but for each of these new date pairs.

- vjulia
  - birth:  4:58 pm, Aug 1 1973, Brooklyn, NY
  - now: 4:58 pm, Aug 1 2026, Brooklyn, NY

- vkristen
  - birth: 10:04 am, November 8 1994, Cupertino, CA
  - now: 10:04 am, November 8 2026, Cupertino, CA

- vbenjamin
  - birth: 2:10 am, April 4 1971, Detroit, MI
  - now: 2:10 am, April 4, 2026, San Francisco, CA

- vabigail
  - birth: 7:25 pm, December 30 1972, Makati, Philippines
  - now: 7:25 pm, December 30 2026, Los Angeles, CA

Put output plates in directory

output/starlink-star-light-v5/

---

## Feasibility and implementation plan — 29 November 2026

The plan below records the original scope. For the November delivery, test
results and the outstanding December orbital pair, see the [production record](#production-record).

Use the last accepted **World** edition as the print specification. Each
person gets a birth set and a 2026 set. Across eight observations, plan for
**24 sky and orbital maps** plus **up to four 2026 groundstation maps** where
a period inventory is available. Each delivered map has a landscape A3 legend.
The November Cupertino orbital pair can already be calculated. The main
dependency for the other orbital pairs is dated evidence of which satellites
existed. [v3 World production record](20261109_starlink_star_light_v3.md) ·
[World recipe](../../config/starlink-star-light-world-20261110.json)

### Observation register

Treat each supplied clock time as civil time in the city on that row. The
`now` label means the specified 2026 anniversary. All eight instants
round-trip unambiguously through Python `zoneinfo` with local IANA tzdata
2026f. The Los Angeles observation falls on **31 December in UTC**.
[IANA time zone database](https://www.iana.org/time-zones)

| Set | City | Local date and time | IANA zone | UTC offset | Calculation instant |
| --- | --- | --- | --- | --- | --- |
| vjulia / birth | Brooklyn, NY | 1973-08-01 16:58 | America/New_York | −04:00 | 1973-08-01T20:58:00Z |
| vjulia / now | Brooklyn, NY | 2026-08-01 16:58 | America/New_York | −04:00 | 2026-08-01T20:58:00Z |
| vkristen / birth | Cupertino, CA | 1994-11-08 10:04 | America/Los_Angeles | −08:00 | 1994-11-08T18:04:00Z |
| vkristen / now | Cupertino, CA | 2026-11-08 10:04 | America/Los_Angeles | −08:00 | 2026-11-08T18:04:00Z |
| vbenjamin / birth | Detroit, MI | 1971-04-04 02:10 | America/Detroit | −05:00 | 1971-04-04T07:10:00Z |
| vbenjamin / now | San Francisco, CA | 2026-04-04 02:10 | America/Los_Angeles | −07:00 | 2026-04-04T09:10:00Z |
| vabigail / birth | Makati, Philippines | 1972-12-30 19:25 | Asia/Manila | +08:00 | 1972-12-30T11:25:00Z |
| vabigail / now | Los Angeles, CA | 2026-12-30 19:25 | America/Los_Angeles | −08:00 | 2026-12-31T03:25:00Z |

### Feasibility by plate

**SLSL1 · All-sky celestial context.** Use contemporary exoplanet-host
labels on the Detroit (1971), Makati (1972), Brooklyn (1973) and Cupertino
(1994) birth skies. Use the same NASA Exoplanet Archive snapshot for their
2026 counterparts. Select and deduplicate nearby hosts once per edition,
regardless of discovery year. Native all-sky proofs for all four birth
instants plotted the same **199 host systems** from the local catalog and
printed the same **eight host names** under the existing label rule. Preserve
that selection for comparison. Give the sky calculation time and the host catalog date on
each legend. Propagate Gaia proper motions to the event and include transients
with documented times in the profile's lookback window. Keep the full sky
even for daylight births. [Native astronomy loader](../../src.generate/astro-data.h) ·
[NASA catalog fields](https://exoplanetarchive.ipac.caltech.edu/docs/API_PS_columns.html)

All dates fit the native major-planet model's 1800–2050 range. The Moon uses
a low-precision model, and the native small-body calculation extrapolates
one set of osculating elements. For the historical plates, retrieve and
cache epoch-specific geocentric positions from JPL Horizons for the comets
and asteroids. Check the Moon and representative planets in the same time
scale and coordinate frame. Record each solution and any object outside its
supported span. December's natural-sky geometry can be prepared as a
prediction. [JPL planetary model](https://ssd.jpl.nasa.gov/planets/approx_pos.html) ·
[Horizons observer tables](https://ssd-api.jpl.nasa.gov/doc/horizons.html)

**SLSL2 · Observer sky and SLSL3 · Global orbital population.** SLSL2 plots
directions above the city's horizon, including objects in daylight or
shadow. SLSL3 plots their parent population's Earth subpoints and selected
ground tracks. A native proof used the checksum-verified 3 November catalog for Cupertino on
8 November at 18:04 UTC, with a provisional city point of 37.323° N,
122.032° W and nominal elevation 0 m. SGP4 propagated **17,581** objects
globally, of which **1,103** were above the local horizon. Both products
reported **365 epoch exclusions and 7 propagation failures**. These are
counts for this input and site. The checkout's saved binary required an
older GDAL library, so the proof used a temporary rebuild against GDAL
3.13.3. [Orbital profile](../../assets.static/orbital-technosphere/20261103/orbital-technosphere-profile.json) ·
[v4 propagation checks](20261109_starlink_star_light_v4_observer_orientation_relative_celestial_grid.md)

The four births and the April and August 2026 anniversaries need historical
orbital elements and period-appropriate membership. The local August primary
catalog has only four records within the 1 August epoch window. For broad
populations, use Space-Track's supported historical bulk files where
available and cache them once. Its authenticated `gp_history` service and
operator-supplied CelesTrak historical extracts provide routes for narrower
coverage. CelesTrak documents records back to 1957. Completeness for a
particular date must be measured from the retrieved records. For the
Los Angeles anniversary, acquire a near-epoch population when the date arrives.
[Space-Track historical data guidance](https://www.space-track.org/documentation) ·
[CelesTrak archive coverage and request limits](https://celestrak.org/NORAD/archives/request.php)

**SLSL4 · Starlink terrestrial groundstations and fibre.** Skip this map
and its legend for all four births, which predate Starlink. For the 2026
anniversaries, include SLSL4 where a dated inventory supports the period.
The 3 November collection can accompany Cupertino's 8 November set with
the inventory date printed on the plate and legend. Seek period records for
April, August and December. If none are available, skip the pair and record
the reason in the index. Describe facilities according to their reported
status in the selected inventory.
[SpaceX history](https://www.nasa.gov/humans-in-space/commercial-space/commercial-spaceflight-revolution-is-over-who-won/) ·
[Inventory dates and feature counts](20261103_starlink_update_explore.md)

### Reusable date, time and location retrieval

Implement **`scripts/fetch-observation.py`** as a maintained Python CLI
usable for any single observation. The v5 edition will call the same
retrieval function eight times. Python handles civil time, source requests
and receipts. The existing C++ generators handle sky geometry and SGP4. A
proposed standalone invocation is

```sh
python3 scripts/fetch-observation.py \
  --date 2026-11-08 --time 10:04 --place 'Cupertino, CA, US' \
  --timezone America/Los_Angeles --output build/observations/cupertino-20261108
```

- Accept a place resolved against a versioned gazetteer, or explicit
  latitude, east-positive longitude, elevation and IANA zone. Store the
  resolved point, elevation basis, zone, offset, tzdata version and UTC in
  `event.json`. Use cited city reference points for this brief and retain
  the accepted San Francisco point (37.7749° N, 122.4194° W, 16 m).
  Resolve ambiguous place names by region or coordinates. Accept an explicit
  `--fold 0` or `--fold 1` for a repeated clock time and reject nonexistent
  local times. Use an explicit nominal elevation when only the city is known.
- Resolve the astronomical, orbital and groundstation inputs independently.
  Write portable native profiles plus a `sources.json` with provider,
  request or import identifier, catalog date, element epochs, retrieval
  time, file hashes, coverage and exclusions. Pin the contemporary host
  catalog once and reference its hash in all eight event bundles.
  Prefer structured GP/OMM records with full NORAD IDs. Normalize
  historical TLEs where needed.
  Select one eligible element set per object, preferring the latest at or
  before the event. Retain the existing seven-day age and six-hour
  future-epoch limits and identify any later element used. Use dated
  launch, decay and membership evidence to reconstruct the population.
  Record objects with unknown operating status separately and report the
  historical sample's coverage. The existing live snapshot fetcher reads
  current provider feeds even if a caller supplies a past calculation time.
- Reuse the shared HTTP cache and retry handling. Support local archive
  imports and an `--offline` replay of a pinned event bundle. Stage and
  verify new files before replacing a bundle. For a missing sky or orbital
  source, return a partial result naming the affected plate and the input
  needed to complete it. For groundstations, record a `skipped` status and
  the reason, either “predates Starlink” or “no period inventory”. Continue
  the build with the available plates.
  [HTTP acquisition](../../scripts/data_http.py) ·
  [Current orbital snapshot fetcher](../../scripts/fetch-orbiting-snapshot.py)

### Implementation order and acceptance

1. **Implement the retriever and event register.** Test the eight UTC
   instants above, a repeated and a nonexistent civil time, explicit
   coordinates for a place outside the register, a partial acquisition, an
   optional SLSL4 skip and an offline replay with matching source hashes.
   Use Cupertino as the first end-to-end map/legend proof.
2. **Bind each native product to its event.** Feed one target UTC to
   `generate-astro authagraph all-sky` and both `generate-orbiting`
   products. Attach the city to the observer profile and global locator.
   Extend the astronomy loader to read a local ephemeris table keyed by
   body and UTC. Support sparse historical orbital groups. The native
   check currently requires more than 100 NORAD ID attributes. Validate
   orbital layers against their dated source counts. Compare the host
   identities and displayed names on the birth plates with the pinned
   contemporary catalog, including hosts discovered after the birth date.
   Invoke the groundstation renderer only for sets with a period inventory.
   Keep the existing reference-edition regressions.
   [Orbital checks](../../src.generate/orbiting-generation.h) ·
   [SLSL validation](../../scripts/starlink_star_light.py)
3. **Compose and compare the plates.** Pass the event and source manifest
   into observer notes, locators, legends and gallery captions. Replace the
   v3 builder's fixed San Francisco prose and November source date on the
   v5 path. Retain the accepted wine/amber treatment, 9.6 pt all-sky labels
   and 0.125-inch minimum ink inset, the observer's 4.35-inch cyclic shift,
   white debris crosses and the nine terrestrial capability symbols. Show
   the 0° horizon on SLSL2. At fixed UTC and with identical inputs, changing
   cities must change the observer geometry while preserving global satellite
   subpoints. [World compositor](../../scripts/atlas_world.py)
4. **Deliver in verifiable stages.** Build the 2026 Cupertino set, then a
   three-map birth set, then the remaining archive-backed sets. Complete
   the December sky and orbital maps when their dated inputs arrive. Provide
   a standalone `make starlink-star-light-v5` target to render the pinned bundles.
   Write each set under
   `output/starlink-star-light-v5/<alias>/<birth-or-now>/` with editable
   SVGs, PDFs, previews and its manifest. Provide a root index pairing birth
   and anniversary, with coverage visible per plate. A proposed
   `make check-starlink-star-light-v5` should require SLSL1–3 for each
   completed set and one companion legend per delivered map. Each skipped
   SLSL4 entry should give its reason and contribute zero sheets to the
   delivery count. Verify source and output hashes, check
   local and UTC captions, distinct IDs, plotted counts and exclusions, and
   confirm 44-inch map widths, 420 × 297 mm legends and unclipped labels.
   Mark required pairs with outstanding inputs as pending in the index.

### Follow-up checks completed

- **Detroit archive coverage.** The 1971 file contains 2,832 distinct NORAD
  IDs. All 1,513 selected for the birth instant propagated, and 169 were
  above the Detroit horizon. The legend identifies the archive and selection
  window. [Detroit archive receipt](../../assets.static/observation-v5/1971-04-04/archive.json)
- **Cupertino propagation failures.** Both orbital plates record the NORAD
  ID, element epoch and SGP4 error for each of the seven omitted objects.
  The production record lists the IDs by error code. [Propagation loop](../../src.generate/orbiting-data.h)
- **Daylight context.** Each observer legend prints the Sun's altitude
  from the final site profile. At the Brooklyn and Cupertino birth instants
  the Sun was 34.9° and 30.3° above the local horizon, respectively.

### Archive acquisition — 29 November 2026

The four birth-year files are available locally. A public, revision-pinned
copy of the Space-Track bulk export supplied 141,102 element sets for 1971,
180,423 for 1972, 200,369 for 1973 and 2,338,646 for 1994. Each total counts
all rows in the annual file, including repeat observations of the same object.
The files contain the SGP4 mean elements and drag term. CelesTrak SATCAT
supplies object names, types and recorded launch and decay dates. Operating
status on the observation date remains unknown for the historical sample.
[Annual archive and schema](https://huggingface.co/datasets/oxzoid/space-track-tle-history/tree/4b4fb3a814e9f59459aacf4779def6cd183f649e/data) ·
[SATCAT field definitions](https://celestrak.org/satcat/satcat-format.php)

For 1 August 2026 the Sky Intruders mirror preserves a same-day public
catalog of 31,443 three-line entries. The April commit examined in a
different mirror still contains 2023 elements in its active file. Select
records by element epoch even when a snapshot has a plausible commit date.
[August snapshot](https://github.com/caelo-works/tle-mirror/tree/4f5f7933306624e5d394cec361f2f13f71d10f6b/tle) ·
[April snapshot examined](https://github.com/OndroNR/tle-archive/tree/f756ab89ea5ae22c2169cd4ce665da4bd42d3f8e/TLEs)

## Production record

**Verified on 29 November 2026.** The edition contains **23 World maps and
23 A3 landscape legends** across eight observations. Each of the 46 sheets
has an editable SVG, a single-page PDF and a PNG preview.

<a id="vjulia-a5-print-plan-for-ingramspark"></a>
<a id="brooklyn-a5-edition-status"></a>

The six Brooklyn plates also appear in Julia Bryan-Wilson’s A5 book. [Print plan, v5.9 proof and layered SVGs](20261129_starlink_star_light_v6.a5.md#brooklyn-a5-edition-status)

| Plate | Maps with companion legends | Coverage on 29 November |
| --- | ---: | --- |
| SLSL1 · Natural sky | 8 | Seven past skies and one prediction for Los Angeles |
| SLSL2 · Satellites above the observer | 7 | All seven past observations |
| SLSL3 · Global orbital population | 7 | All seven past observations |
| SLSL4 · Groundstations | 1 | Cupertino, using the 3 November inventory |

The two Los Angeles orbital plates await elements for **31 December 2026
at 03:25 UTC**, corresponding to 30 December at 19:25 local time. Seven
groundstation pairs were skipped under the period-inventory rule. The
[coverage table](#dated-orbital-coverage) gives the reason for each set.

`make check-starlink-star-light-v5` passed all five regression tests and
verified the delivered sheets and their input hashes. After a build, open
`output/starlink-star-light-v5/index.html` for the paired gallery or
`output/starlink-star-light-v5/manifest.json` for its machine-readable index.

The edition uses one pinned contemporary host catalog for all eight skies.
It contains 250 planet rows and plots 199 distinct host systems. The eight
printed names are eps Ind A, Kapteyn, GJ 876, GJ 667 C, 61 Vir, HD 192310,
HD 62509 and Gliese 12. The catalog edition is 10 November 2026. The host
file hash, six city reference points and eight civil observations are in
the [v5 register](../../config/starlink-star-light-v5.json).

### Dated orbital coverage

The global count is the number of distinct NORAD IDs successfully propagated.
The observer count is its subset above the local 0° horizon. Sky maps use
the full celestial sphere at every clock time. The 2026 Los Angeles date is
still in the future on 29 November.

| Set | Site and local date | Above horizon | Global | Groundstation map and legend |
| --- | --- | ---: | ---: | --- |
| vbenjamin / birth | Detroit, 4 Apr 1971 | 169 | 1,513 | Skipped · predates Starlink |
| vbenjamin / now | San Francisco, 4 Apr 2026 | 2,573 | 28,804 | Skipped · no period inventory |
| vabigail / birth | Makati, 30 Dec 1972 | 121 | 1,757 | Skipped · predates Starlink |
| vabigail / now | Los Angeles, 30 Dec 2026 | Pending | Pending | Skipped · no period inventory |
| vjulia / birth | Brooklyn, 1 Aug 1973 | 186 | 2,196 | Skipped · predates Starlink |
| vjulia / now | Brooklyn, 1 Aug 2026 | 2,778 | 30,586 | Skipped · no period inventory |
| vkristen / birth | Cupertino, 8 Nov 1994 | 895 | 6,802 | Skipped · predates Starlink |
| vkristen / now | Cupertino, 8 Nov 2026 | 1,103 | 17,581 | Included · inventory collected 3 Nov 2026 |

The annual files contained 2,832 distinct IDs in 1971, 2,958 in 1972,
3,174 in 1973 and 7,372 in 1994. Launch and decay dates have day-level
precision. A same-day launch or decay is retained when an eligible element
exists. In birth-year order, 20, 12, 23 and 13 selected objects required
a later epoch. All selected objects propagated successfully in those four
sets. The date-specific counts describe archival coverage of catalogued
objects with eligible elements.

For April 2026 the bulk file ends on 31 March, about three to four days
before the observation. The 1–4 April ETH Zurich query supplied 11 element
sets for one object. For August the edition combines the public catalog,
the active list and nine dated group files at one mirror revision. One
August TLE failed its checksum and was excluded. The
selection prefers the latest eligible past epoch per NORAD ID, then the
nearest epoch within six hours after the event. A later SATCAT edition
supplies names, object types and dates. Only dated group files supply fleet
membership. Annual Parquet files omit some TLE bookkeeping fields.
The six archive receipts retain the transformations, raw file hashes, time
ranges, later-epoch counts and launch/decay exclusions. Each archived
orbital marker carries the URL of the file that supplied its selected
element. [August archive receipt](../../assets.static/observation-v5/2026-08-01/archive.json) ·
[ETH archive API](https://satdb.ethz.ch/api-documentation/) ·
[CelesTrak public catalog](https://celestrak.org/pub/satcat.csv)

Cupertino uses the separate, checksum-verified 3 November CelesTrak
collection. At the event, 365 objects fell outside the element window.
SGP4 returned error 1 (mean eccentricity outside its allowed range) for
NORAD 28485, 45555 and 67687. It returned error 6 (modeled radius below one
Earth radius) for 61664, 67081, 67205 and 68028. Both plates retain the IDs,
epochs and errors. The groundstation inventory has 590 antenna records, 66
network points of presence and 124 links. [SGP4 implementation](../../src.generate/third_party/sgp4/SGP4.cpp) ·
[Inventory profile](../../assets.static/network-groundstations/network-groundstations-profile.json)

The Horizons ephemerides supply Earth-centred ICRF directions for
Ceres, Vesta, Eros, Apophis, Halley,
Encke and 67P at all eight UTC instants. Each reply identifies the target
and underlying solution. The natural-sky manifest also records the angular
separations of the native Moon and Mars directions from Horizons. December's
sky is labeled as a prediction. [Los Angeles ephemeris](../../assets.static/observation-v5/2026-12-30/horizons.json) ·
[JPL Horizons observer tables](https://ssd-api.jpl.nasa.gov/doc/horizons.html)

Across the eight skies, the plotted Mars direction differs from Horizons
by 0.00076°–0.00722°. The native lunar approximation differs by
0.39°–1.99°, with the largest difference at the 1994 Cupertino birth.
The build records those measurements in
`output/starlink-star-light-v5/vkristen/birth/manifest.json`.

### Retrieve one observation or rebuild the edition

```sh
python3 scripts/fetch-observation.py --date 2026-11-08 --time 10:04 \
  --place 'Cupertino, CA, US' --timezone America/Los_Angeles \
  --offline --output build/observations/cupertino-20261108

make starlink-star-light-v5
make check-starlink-star-light-v5
```

`event.json` records the point, time zone, UTC offset and elevation basis.
`sources.json` gives availability and input hashes. The native profiles and
their inputs travel with each bundle. Named places use the versioned
gazetteer. Other sites accept `--latitude`, east-positive `--longitude`,
`--elevation-m` and `--timezone`. A repeated clock time requires
`--fold 0` or `--fold 1`. The retriever rejects nonexistent clock times.
Historical cities use nominal sea-level elevation. San Francisco retains
the accepted 16 m profile point. [Standalone retriever](../../scripts/fetch-observation.py) ·
[GeoNames city data](https://download.geonames.org/export/dump/)

For another date, omit `--offline` to request Horizons and available annual
elements. Supply one or more `--orbit-file` arguments for local GP CSV,
TLE or annual Parquet inputs and `--satcat` for a launch/decay table.
PyArrow is required for Parquet imports. Pinned edition builds read the
compact selected inputs. To repeat archive selection from the raw cache,
run `python3 scripts/prepare-observation-archives.py --offline`.
[Archive preparation](../../scripts/prepare-observation-archives.py) ·
[Edition checksums](../../assets.static/observation-v5/checksums.json)

The edition reuses the v3 World styling, bundled Atkinson Hyperlegible
fonts, native C++ generators, GDAL, Natural Earth 1:10m land, Inkscape and
Poppler. On a checkout without the land shapefile, `make fetch-natural-earth-10m`
installs the basemap used by SLSL3. Verification checks source and sheet
hashes, PDF dimensions, the 0.125-inch sky ink inset, local and UTC captions,
unique NORAD IDs, the 0° horizon and 4.35-inch observer shift. A one-object
regression changes the observer to the antipode at fixed UTC and checks
that its visibility changes while its global subpoint stays fixed.
The acquisition audit matched 18 distinct raw orbital and SATCAT files and
all 72 cached Horizons responses to their recorded hashes.

A separate retrieval for explicit Tokyo coordinates on 5 April 1971 at
21:15 JST resolved to 12:15 UTC. It returned all seven Horizons small
bodies and 1,525 epoch-eligible satellite IDs. This exercised an observation
outside the edition register.
