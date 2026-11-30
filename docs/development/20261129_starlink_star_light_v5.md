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

The six Brooklyn maps also have a 53-page A5 paperback interior.
The v5.5 proof adds an illustrated reading guide and Coda. The A–F grid
itself meets both lower-right trim edges. [Brooklyn A5 edition status](#brooklyn-a5-edition-status)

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

## vjulia A5 print plan for IngramSpark

Each of the six Brooklyn maps occupies **three facing spreads (six pages)**,
followed by a two-page index. The book pairs the two dates by subject. Both
observations are 1 August at 16:58 EDT (20:58 UTC), in 1973 and 2026.
The print plan calls for an A5 portrait, perfect-bound paperback with
Premium Color on 70 lb white paper. The PDF supplies **53 pages**. The
planned bound count is 54 with IngramSpark's barcode page.
[Edition register](../../config/starlink-star-light-v5.json) ·
[IngramSpark paper and binding options](https://www.ingramspark.com/plan-your-book/print/trim-sizes) ·
[Print Book File Guidelines](https://www.ingramspark.com/hubfs/downloads/Print-Book-File-Guidelines.pdf)

### How a panorama fits

Each master measures 44 × 19.052559 in (1,117.6 × 483.9 mm). The first two
layouts used a framed 112 × 172 mm map area to study the 1973 sky and the
2026 global orbital map. The third uses the full trimmed page. The last
two columns show the size of the source lettering under uniform reduction.
The book resets the lettering at its printed size.

| Layout per map | Arrangement in the reader's hands | Assembled map, excluding repeats | Scale | 9.6 pt sky name | 6 pt orbital label |
| --- | --- | ---: | ---: | ---: | ---: |
| Two spreads / four pages | Four upright strips, full height, read left to right | 397 × 172 mm | 35.5% | 3.4 pt | 2.1 pt |
| Three spreads / six framed pages | Book turned sideways, three columns of two pages | 503 × 218 mm | 45.0% | 4.3 pt | 2.7 pt |
| **v5.3–v5.8 · Three spreads / six full-bleed pages** | **Book turned sideways, three columns of two pages** | **618 × 268 mm** | **55.3%** | **5.3 pt** | **3.3 pt** |

Turn the open book clockwise. The even page is now the upper half of the
map and the odd page is the lower half. The three openings take the reader
through the left, middle and right thirds of the original plate. Page 3
shows A/C/E above B/D/F. Each panel repeats that grid with its own cell
in red, alongside its number, position, date and printed page. In v5.7
the grid and its two caption lines occupy the lower-right position of
v5.6 page 9 on every map page, measured on the full PDF page when turned
for reading. The caption sits immediately to the left, directly on the map.
The map continues to every trimmed edge. Neighboring columns share 6 mm
of geometry. The upper and lower panels share 28.5 mm at the fold.
Both years use the same crop coordinates and retain the native projections,
including leftward right ascension on SLSL1 and the sky wrap on SLSL2.

### Page order

Page 1 is a text-only title page. Page 2, *Earth observations*, gives the
Brooklyn site and observation times. Its contents list each map type once,
with a row for each year’s plate and index pages. Page 3 shows the six cropped panels of
the 1973 Brooklyn sky and the full map with matching A–F regions. Every map
starts on an even page. Each following index spread gives the dated
symbol key and counts on its first page,
then observer notes, calculations and sources on its second.

| Plate | 1973 map | 1973 legend | 2026 map | 2026 legend |
| --- | ---: | ---: | ---: | ---: |
| SLSL1 · Complete celestial sphere | 4–9 | 10–11 | 12–17 | 18–19 |
| SLSL2 · Above the Brooklyn horizon | 20–25 | 26–27 | 28–33 | 34–35 |
| SLSL3 · Global satellite subpoints and tracks | 36–41 | 42–43 | 44–49 | 50–51 |

Page 52 summarizes the two archive receipts. The Coda on page 53 gives the
work reference, the atlas and artist websites, and the edition notes.
It records the SLSL4 omissions. The 1973 observation predates Starlink
and the August 2026 bundle lacks a period groundstation inventory.
[1973 archive receipt](../../assets.static/observation-v5/1973-08-01/archive.json) ·
[2026 archive receipt](../../assets.static/observation-v5/2026-08-01/archive.json)

### Lettering and cartographic detail

Set fresh Atkinson Hyperlegible type **after** scaling the geometry. Use
9 pt for sky names, numbered map callouts and keys, and 10.5 pt for
reading notes. On pages 28–33, center each Starlink NORAD ID above its
sunburst at 5 pt. The Coda uses 9 pt body text and a 6 pt footer.
At 9 pt the eight host names measure 18.5–25.9 mm wide. Reserve that space or use a short
leader. Recompose all six A3 legends from their symbol and text content.

- **SLSL1** keeps all 199 contemporary exoplanet hosts and the same eight
  named systems in both skies. Place the eight names first, then the other
  named sky objects. Resolve crowded groups with keyed names on the legend.
- **SLSL2** keeps all 186 and 2,778 above-horizon objects, respectively.
  Identify the 0° horizon and celestial equator distinctly. **SLSL3**
  keeps all 2,196 and 30,586 global objects, the Brooklyn reference point
  and the selected tracks. The observer and global maps, and their four
  dated keys, use light blue triangles for catalogued objects. White
  debris X marks have 3× the original arm length and stroke width, twice
  their printed size in v5.5.
  Both symbols stay centered on their source positions.
  The August 2026 global plate alone contains 10,768 Starlink objects.
  Choose representative IDs by group in stable NORAD order, use the same
  rule for both dates and give the full name and NORAD ID for each numbered
  callout in the key. Retain the full ID list in the build record. For an
  indexed name in an overlap, put the whole label on the panel with more
  room. The 2026 observer map prints the NORAD numbers of all 459
  Starlink objects. Each number stays centered on its point. Neighboring
  numbers stack upward where needed to keep the type legible and the
  centers of debris crosses visible. A number repeats at the same map
  coordinates on adjoining pages wherever both it and its sunburst fit.

### Build and print checks

1. Read the two `output/starlink-star-light-v5/vjulia/{birth,now}/manifest.json`
   files and verify the SVG and PDF hashes for all twelve source sheets.
   The existing `make starlink-star-light-v5` rebuilds the masters.
   `make publication-vjulia-a5` composes the current Brooklyn interior
   from clipped vector geometry and book-size text. It records the source
   hashes, panel bounds, label anchors and page references in the edition receipt.
   [Edition builder](../../scripts/build-vjulia-a5.py)
2. Reassemble the six geometry panels in source coordinates and compare
   them to each master with the lettering layer excluded. Check the full
   extent, repeated bands, horizon and track continuity, and unique object
   counts across joins. Check text bounds and collisions at final size,
   all six legend keys against their dated sources, and every even/odd
   pairing in a facing-page proof.
3. Export 53 individual portrait pages in reading order, each at
   IngramSpark's A5 trim (5.83 × 8.27 in). Add 0.125 in bleed at the
   top, bottom and outside, giving a 5.955 × 8.52 in PDF page. The binding
   edge coincides with trim on alternating sides. Rotate the
   artwork within the pages. Use embedded fonts, process CMYK, 100K body
   text, at most 240% total ink and 300 ppi for any raster elements. Omit
   printer marks. Validate PDF/X-1a:2001 with a print preflight tool.
   Produce the separate wraparound cover on the provider's template for
   the confirmed stock and 54-page count, with 0.125 in exterior bleed
   and the back-cover barcode area reserved.
   [IngramSpark File Creation Guide, pp. 10–13, 18–21, 40](https://www.ingramspark.com/hubfs/downloads/file-creation-guide.pdf) ·
   [Cover template generator](https://myaccount.ingramspark.com/Portal/Tools/CoverTemplateGenerator)
4. Print the 1973 sky and the densest 2026 orbital opening at 100% and
   inspect a bound proof. Check the reversed labels against the wine field,
   the aquamarine host rings, the horizon and the global satellite groups
   in print. Trace a feature through both kinds of join with the book held
   naturally open. Adjust label placement, line weight or overlap if the
   proof loses information, then regenerate and recheck both dates.

### Brooklyn A5 edition status

**v5.8 is the current digital proof.** Page 2 groups the 1973 and 2026
references under Complete sky, Observer sky and Global orbits. Each map
plate carries a light-gray italic panel legend.
All 36 map pages use the legend
position from v5.6 page 9. In reading orientation, the 21.6 × 11.2 mm
grid's bottom and right rules sit 3.175 mm inside the displayed PDF page.
The outside cells carry their colors to the edges. This accounts for the
alternating binding bleed that shifted the grid on even pages in v5.6.

The A–F letters and the panel line use Noto Serif SemiBold Italic. The
plate, place, date and page line uses Noto Serif Italic. All eight text
items print at 9 pt in light gray (15% process black). The two font files
are bundled under the [SIL Open Font License](../../assets/fonts/noto-serif/OFL.txt).

The two caption lines start at the same positions on every page.
Measured from the displayed page's lower-left corner, their baselines start
at (150.234, 10.325) mm and (141.243, 4.725) mm. Both lines end 2 mm before
the grid. Letter spacing fits each caption to the page 9 width at 9 pt.

| 53-page interior | Legend on the 36 map pages | Printed NORAD numbers on pages 28–33 |
| --- | --- | ---: |
| [v5.8 PDF](../../output/starlink-star-light-v5.8-vjulia-a5/vjulia-starlink-star-light-v5.8-a5.pdf) · [receipt](../../output/starlink-star-light-v5.8-vjulia-a5/edition.json) | Light-gray italic lettering in the page 9 position | 459 distinct IDs at 5 pt, 612 placements including overlaps |
| [v5.7 PDF](../../output/starlink-star-light-v5.7-vjulia-a5/vjulia-starlink-star-light-v5.7-a5.pdf) · [receipt](../../output/starlink-star-light-v5.7-vjulia-a5/edition.json) | Grid and both caption lines fixed to v5.6 page 9 | 459 distinct IDs at 5 pt, 612 placements including overlaps |
| [v5.6 PDF](../../output/starlink-star-light-v5.6-vjulia-a5/vjulia-starlink-star-light-v5.6-a5.pdf) · [receipt](../../output/starlink-star-light-v5.6-vjulia-a5/edition.json) | A–F grid flush lower right, unboxed caption to its left | 459 distinct IDs at 5 pt, 617 placements including overlaps |
| [v5.5 PDF](../../output/starlink-star-light-v5.5-vjulia-a5/vjulia-starlink-star-light-v5.5-a5.pdf) · [receipt](../../output/starlink-star-light-v5.5-vjulia-a5/edition.json) | A–F grid flush lower right, unboxed caption to its left | 459 distinct IDs, 658 placements including overlaps |
| [v5.4 PDF](../../output/starlink-star-light-v5.4-vjulia-a5/vjulia-starlink-star-light-v5.4-a5.pdf) · [receipt](../../output/starlink-star-light-v5.4-vjulia-a5/edition.json) | Framed legend block flush lower right | 459 distinct IDs, 613 placements including overlaps |
| [v5.3 PDF](../../output/starlink-star-light-v5.3-vjulia-a5/vjulia-starlink-star-light-v5.3-a5.pdf) · [receipt](../../output/starlink-star-light-v5.3-vjulia-a5/edition.json) | Inset lower left | 459 distinct IDs, 633 placements including overlaps |

The [v5.8 SVG archive](../../output/starlink-star-light-v5.8-vjulia-a5/svg-pages/vjulia-starlink-star-light-v5.8-a5-svg-pages.zip)
contains one standalone file for each of the 53 PDF pages, from
[page 01](../../output/starlink-star-light-v5.8-vjulia-a5/svg-pages/page-01.svg)
through [page 53](../../output/starlink-star-light-v5.8-vjulia-a5/svg-pages/page-53.svg).
Each SVG uses the full 5.955 × 8.52 in page, including bleed, in the PDF’s
portrait orientation. The type is outlined and the artwork uses RGB. The
Coda’s three printed addresses are clickable. The [SVG manifest](../../output/starlink-star-light-v5.8-vjulia-a5/svg-pages/manifest.json)
records the source PDF hash, the per-page trim boxes in PDF points and the
checksums of the SVGs and ZIP.

The title page reads *Star light, Star bright, Starlink I see tonight*.
The Julia Bryan-Wilson preparation credit runs vertically in 9.5 pt
Atkinson Hyperlegible Italic. Page 1 omits the edition line. Page 3 uses
the same vector plate as pages 4–9. Each illustrated panel reproduces its
printed crop. On the full map, paired rules trace the actual overlaps.

The Coda prints three addresses in full. The project reference, Cartofreako
and Benjamin De Kosnik each have their own section, with the address under
the name. Page 53 uses Atkinson Hyperlegible. “Coda” is 23 pt, the work
title is 14 pt, section headings are 11 pt bold, URLs are 9.5 pt, body
copy is 9 pt and both parts of the footer are 6 pt.
[Project reference](https://benjamin.dekosnik.com/star-light-star-bright-starlink-i-see-tonight/) ·
[Cartofreako](http://cartofreako.org/) · [Benjamin De Kosnik](https://benjamin.dekosnik.com/)

The 53-page paperback interior follows the page order above. After every
six-page map, the first index page identifies the symbols and gives the
panel letter and printed page for each named sky object or satellite callout.
The second gives that map's observation notes and sources.
All 35 named objects in the 1973 sky and all 37 in the 2026 sky appear
in their respective indexes. In v5.5 the 1973 sky index points to Saturn
on A / 4, and the 2026 global index points to COSMOS 2433 [GLONASS-M] on
A / 44. Each orbital index identifies one satellite per plotted group by name and
NORAD ID. The accompanying edition receipt retains the full populations.

Across the four orbital maps, the book depicts 8,544 catalogued-object
marks as light blue triangles. The four maps contain 11,954 debris marks.
Objects can appear on both the observer and global maps. Each white X and
its amber contrast stroke are twice the v5.5 width and length, with their
intersection fixed at the original coordinates. The four index keys show
the full white X on wine.

| Map pages | Debris objects in the full plate | Indexed example |
| --- | ---: | --- |
| 20–25 · Brooklyn, 1973 | 110 | DELTA 1 DEB, callout 02, A / 20 |
| 28–33 · Brooklyn, 2026 | 800 | MIDAS 3 DEB, callout 06, E / 32 |
| 36–41 · Global, 1973 | 1,532 | ECHO 1 DEB [METAL OBJ], callout 02, B / 37 |
| 44–49 · Global, 2026 | 9,512 | ECHO 1 DEB [METAL OBJ], callout 06, E / 48 |

Page 32 has 296 debris centers within its trim. With the book turned for
reading, MIDAS 3 DEB is 20.2 mm from the left and 34.4 mm from the top.
Page 34 identifies this example and explains the Starlink numbering. The
v5.5 PDF set those numbers in 6 pt Atkinson Hyperlegible Regular. In
v5.6 they print at 5 pt with a fine wine outline and no leaders. The
closest number to trim is 58030 at a column join, with about 0.2 mm of
clearance on either copy. Its complete number appears in the digital proof.

```sh
make publication-vjulia-a5
make check-publication-vjulia-a5
```

These commands build and check v5.8. To export SVGs directly from the
approved PDF, run `make publication-vjulia-a5-svg`.
To check an earlier PDF, set the
output directory for that edition, for example
`make check-publication-vjulia-a5 PUBLICATION_VJULIA_A5_OUTPUT=output/starlink-star-light-v5.4-vjulia-a5`.
The builder uses the sibling Izzi
checkout for print color conversion. It requires Inkscape, Poppler,
Ghostscript, its CMYK profile, and Python with ReportLab, lxml, Pillow,
FontTools, NumPy and pikepdf. [Edition builder](../../scripts/build-vjulia-a5.py)

All 36 map pages retain vector geometry. Translucent marks use solid
process colors mixed against the source wine or amber ground. The PDF
embeds Atkinson Hyperlegible, both Noto Serif italic faces and the CMYK output profile. Peak total ink
was 239.61%. Local preflight checked each panel's clip and orientation.
It compared the grid and both caption positions on all 36 map pages with
the coordinates measured on v5.6 page 9. It checked each red cell and
the color extending to the bottom and right edges. It verified the face,
size and gray ink of the six letters and both captions on each map page.
It verified the title credit's font and rotation, the Coda
addresses, and the seven guide views against their shared master.
It reassembled all six maps, checked the dated symbol counts and page
references, and verified the 5 pt IDs against their plotted centers and
the debris intersections. It checked the Coda’s type sizes and section
order. Ghostscript decoded all 53 pages.
Independent PDF/X certification and a bound print proof remain open.
[Interior preflight](../../scripts/vjulia_a5_check.py)
