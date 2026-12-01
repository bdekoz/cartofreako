# cartofreako

This repository contains native C++20 forward implementations of the
AuthaGraph, Cahill-Keyes, Dymaxion, Star-X, Myriahedral, and icosahedral
Voronoi projections, plus candidate-aware reverse implementations for every
family and checked layout through one projection-neutral runtime. Star-X keeps
its ordinary carrier and unified Antarctic cap as explicit components.

Start with the [visual gallery](docs/pages/gallery/README.md), where every
thumbnail opens a released full-size image. The
[technical documentation hub](docs/pages/README.md) is the compact build,
projection, pass, browser, and release index; [`index.md`](index.md) is the
landing page, with the build catalog in
[`docs/pages/getting-started/build.md`](docs/pages/getting-started/build.md)
and repository/source guidance in
[`docs/pages/getting-started/source_layout_conventions.md`](docs/pages/getting-started/source_layout_conventions.md). The
[AI Workflows assessment and 1080p gaming improvement plan](docs/pages/runtime/ai-agent-and-1080p-gaming.md)
adds screen/runtime derivatives while preserving the SVG/PDF archive and art
masters plus the existing projection-specific 44-inch and A0 print products.
The approved [Stage 16 plan](docs/development/20260815_stage-16.md) carries the
deferred GPU evidence and generalizes the Marshall Islands workflow into an
agentic selection-and-experiment program. Its Stage 16J prototype adds
standalone Equal Earth forward/reverse support, neutral PROJ/D3 comparison
fixtures, and [five local positioning and slice studies](docs/development/20260815_equal-earth-positioning-speculations-v01.md)
without changing the six-family release runtime.

Review the **17 November atlas-optional World/Japan edition** in the
[live gallery](https://situationshipin.space/review/cartofreako-atlas-optional-20261117/):
80 subjects, 151 maps and 151 companion legend/source sheets, including the
optional ocean and climate variants from the completed 11 November data edition. The
[review guide](docs/pages/gallery/setouchi-2028.md) explains the visual changes,
feedback workflow, source inventory and print deliverables.

The current [atlas defaults](docs/pages/getting-started/generation-styles.md#setouchi-st2-print-layout)
use the approved MSP 5 **wine/amber** presentation in the Setouchi AuthaGraph
frame. The [current catalog](config/atlas-plates.json) contains **53 named
plates: 39 defaults and 14 optional prototypes**. The default World/Japan
edition has **156 separate map/legend sheets**, all verified as SVG/PDF/PNG.
`make atlas-sheets` composes the default SVG sheets under `output/atlas/`;
the [build-stage notes](docs/pages/getting-started/generation-styles.md#build-stages-and-validation-status)
record the export commands and remaining aggregate-book work.

The completed [v4 book editions](docs/development/20261114_pod_expanded_v4.md)
place each complete map across two full-bleed portrait A4 pages, followed by
two pages of legend and source notes. World Atlas has 162 pages and Starlink
has 38, with corresponding reflowable EPUBs. Build with
`make publication-editions-v4` and audit with `make check-publication-editions-v4`;
the [delivery notes](output/atlas-optional-v4-spread/README.md) describe frozen
inputs, Izzi dependencies and validation. The previous
[landscape variation](docs/development/20261114_pod_expanded_v2.md) remains available.

The completed [Stage 0/1 record](docs/development/20261108_anthropocene_ocean_temperature_stage_1.md)
covers the plate reorganization, lithium/uranium additions, absolute SST,
SST anomaly and separate coral thermal-stress overlay. The completed
[Stage 2 record](docs/development/20261108_anthropocene_ocean_temperature_stage_2.md)
adds eight optional climate identities, **128 separate map/legend sheets**
and four scientific figures. Implementation `04114b3` is committed and pushed;
default promotion and public-gallery publication remain human decisions.

The top-level directories separate implementation, generation, verification,
and artifacts:

| Directory | Contents |
| --- | --- |
| `src.projections/` | Native C++20 projection API and implementations |
| `src.generate/` | SVG generator entry points and generation support headers |
| `src.wasm/` | WebAssembly adapters, geographic input, smoke tests, and generated builds |
| `tests/` | Standalone algorithm and API tests only |
| `assets.static/` | Historical, reference, and downloaded source assets |
| `assets.generated/` | Projection-organized SVG, PDF, PNG, and thumbnail renderings |

## Build and test

Install the components listed in
the [prerequisites](docs/pages/getting-started/prerequisites.md) before building the complete
SVG, PDF, and PNG suite. The offline `make check` target needs GNU Make, a
C++20 compiler, RapidJSON and H3 development files, sibling Alpha60/Izzi
headers, and the checked-in astronomy, Cloud-atmosphere fixture, Orbital
Technosphere, Anthropocene, resources, and network-swarm snapshots.

Install missing native dependencies, then verify the toolchain with:

```sh
make install-prerequisites
make check-prerequisites
```

The target names use the plural form. Preview installation with
`make install-prerequisites PREREQUISITE_INSTALL_ARGS=--dry-run`.

Acquire and select a validated data edition, then build the full plate set:

```sh
make data-update
make ASSET_JOBS=2 atlas-optional
```

By default, both `data-update` and `data-update-resilient` select a complete
edition after validation. After either succeeds, continue with `make atlas-optional`;
running `make data-update` again starts another acquisition run.
`make data-update-resilient` saves source failures and continues independent
sources, matching the `all-resilient` naming for plate builds. To work while
the NASA Exoplanet Archive is unavailable:

```sh
make data-update-resilient DATA_UPDATE_ARGS='--defer astronomy'
```

Required sources remain required: a partial run exits nonzero, prints its
pending sources and resume command, and preserves the previous selection.
Resume without `--defer` when the provider recovers. See
[resilient acquisition](docs/pages/getting-started/generation.md#resilient-data-updates)
for dependencies, journals and retry examples. To attempt astronomy with a
10-minute retry budget per request, use
`ASTRO_HTTP_RETRY_BUDGET=600 make data-update-resilient`. Through Make, the
default is 30 minutes per request; the astronomy stage includes several queries.

`make update-data` aliases `make data-update`. Selected India OpenAQ
daily archives from January 2025 onward are preserved in a shared cache;
updates refresh archive listings and download only missing daily files.
`atlas-optional` builds standard native artifacts, the default World/Japan
atlas, and all implemented optional Anthropocene ocean and climate products.
It uses one frozen edition and performs no provider acquisition. Completed
outputs and their receipts live under `output/data-editions/<dataset-id>/`;
`.cartofreako/data/build-current.json` identifies the validated full build.

Both acquisition targets require an exported `FIRMS_MAP_KEY`, configured P-Tree credentials,
the configured local swarm/network and audited petroleum inputs, and the verified
local ocean history archive selected by `OCEAN_HISTORY_DIR`. Mutable
NOAA files are revalidated; pinned local publications retain their dates.
Ocean refreshes request only four SST/sea-ice files for **2025 and 2026**.
The 86 annual files for 1982–2024 and the land mask are verified and reused
locally for climatology and record calculations. Missing history stops preflight;
the updater does not download the full historical archive automatically.
NOAA downloads use shared adaptive pacing and a 30-minute retry budget per
request/range. OISST uses 8 MiB ranges and retries interrupted response bodies
while retaining validated partial bytes. CPC 1979–2025 archives are pinned;
2026 updates retain existing observations and fetch only missing daily subsets. Saved subsets and partial
downloads survive retries. See the [Make download controls](docs/pages/getting-started/generation.md#noaa-download-controls)
for rate limits, progress, retry settings and the optional bulk endpoint.
Acquisition progress, retry deadlines and CPC monitor logs use Pacific time
with automatic PST/PDT labels. Saved timestamps and daily cache boundaries
retain their UTC semantics. A shared NOAA cooldown message can describe normal
request spacing; actual HTTP failures print their status and retry attempt.
Particulate updates also retain completed FIRMS/CWFIS periods and closed-year
archives. NOAA-20 data for 2025 is acquired once when older files contain only
S-NPP; later runs reuse completed matching-sensor chunks. See the
[particulate options](docs/pages/getting-started/generation.md#particulate-acquisition-options)
for local import and deliberate revision checks.
A failed update or build preserves the previous completed selection. See the
[source refresh workflow](docs/pages/getting-started/generation.md#updating-all-configured-data-sources)
for credentials, storage, resume and replay commands. `make all` and
`make atlas` build smaller subsets of the selected edition. Use
`DATASET=legacy` explicitly for historical repository paths.

After changing acquisition code, start a new cached run without `--resume`.
For NASA availability, the [recovery probe](docs/pages/passes/astronomy.md#source-evaluation-and-bounded-snapshots)
prints local-time red `no` / green `yes` results and exits on the first valid
response. The [NOAA download controls](docs/pages/getting-started/generation.md#noaa-download-controls)
describe acquisition progress, shared cooldowns and the hourly recovery monitor.

List every supported top-level Make target with:

```sh
make list-targets
```

A bare `make` uses [`generation-profile.json`](generation-profile.json) to
build only the configured projection/pass SVG matrix. Inspect its normalized
selection first with:

```sh
make generation-plan
make
```

The checked-in development profile selects AuthaGraph plus the Earth and
water passes (`ocean` is accepted as the legacy alias for `water`). See the
[saved generation styles](docs/pages/getting-started/generation-styles.md) for reviewed
line weights, palettes, honeycombs and native swarm defaults, and the
[generation methods](docs/pages/getting-started/generation-methods.md) for custom profiles, explicit
targets, full-suite generation, the central `generate-*` evaluation ledger,
and the Stage 7 design choices.

Run the standalone algorithm and API compatibility checks with:

```sh
make check
```

The checks build in `tests/` with C++20 and strict compiler warnings. See
[`docs/pages/getting-started/build.md`](docs/pages/getting-started/build.md#choose-a-projection)
to select and use a projection.

The production browser build exposes all six projections, topology-safe
GeoJSON, slices, workers, and SVG/Canvas/D3 adapters. The original
Cahill-Keyes and ocean/land-only Myriahedral builds remain compatibility
targets:

```sh
make check-wasm-projections
make check-wasm-projections-browser
make check-forward-reverse-projection-api
make check-equal-earth-projection
make check-wasm-cahill-keyes
make check-wasm-cahill-myriahedral
```

See the [web-developer quick start](docs/pages/runtime/webassembly-quick-start.md) and
[`src.wasm` README](src.wasm/README.md) for deployment paths, slices,
compatibility contracts, and build requirements. The
[forward/reverse API notes](docs/pages/runtime/projection-api.md) define
runtime API 3, candidate/component statuses, batches, TypeScript, and headless behavior.

Build the standard native projection artifact graph, including the
2025/2026 Anthropocene land-temperature and particulate families and the
November lithium/uranium resource additions, with:

```sh
make all
```

The [standard artifact manifest](contracts/standard-artifact-manifest-v1.json)
currently has 223 entries. The separate 39-subject World/Japan atlas and the
Stage 1/2 climate review editions use their documented explicit targets.
The planned clean rebuild on Eureka is deferred to the next session.

Build every implemented exploration-only product without invoking either
release path with:

```sh
make list-experiments
make all-experiments
```

On a fresh host, run `make all-experiments-fetch` first. It fetches and
updates every external experimental source — Natural Earth, astro, orbiting,
atoll evidence, and the JAXA P-Tree trust anchor and data — before the
aggregate runs. It also runs `clean`; particulate observations, CPC
temperatures, and resources use their separate refresh targets documented
in the [generation guide](docs/pages/getting-started/generation.md).

The eight-builder aggregate covers the Stage 15 GPU controls, local consumer
layout prototype, Majuro evidence canary, Marshall Islands speculative renders,
Equal Earth positioning comparisons, full six-projection Majuro evidence pass,
synthetic PurpleAir interface review, and bounded water-debris experiment.
It contains no fetch, external
authorization, benchmark, promotion, GitHub release, or UCB AAO/S3 target.
The GPU controls consume the frozen Stage 14 full-PNG corpus, so the aggregate
builds any missing parents from the standard generation graph first.

For a release build, run the same graph with bounded concurrency, keep-going
failure isolation, and an automatic serial completion pass:

```sh
make assets-resilient
```

`assets-resilient` runs the deterministic three-rule chain first — `make
clean`, then `make all-experiments-fetch`, then `make all-experiments` — so
release builds regenerate from a clean tree with every external experimental
source fetched and updated before generation starts.

On a memory-constrained machine, run the same complete artifact graph with
only one recipe at a time. This remains serial even when an outer Make was
started with `-j`:

```sh
make assets-single
```

Outputs are organized projection-first as
`assets.generated/PROJECTION/{svg,pdf,png,thumbnail}/`. Review all 33 standard
passes for each of the six projections in the
[generated snapshot catalog](docs/pages/getting-started/build.md#generated-artifact-previews). The
complete v14 catalog adds the Network Groundstations pass and the dual-year
Anthropocene particulate family, and drops the earlier Cloud-atmosphere pass
and legacy observation atlas. The corrected
[`v20260808.1` generated-assets release notes](docs/pages/releases/v20260808.1.md)
record the static-bundle manifest, render host, hardware sizing, verification,
and source commit; the earlier `v20260808` package is superseded. The
[v14 AAO release record](docs/pages/releases/aao-v14.md) documents the public
extracted tree used by every preview. The
[release runbook](docs/pages/releases/README.md) treats a GitHub source release and a
UCB Active Archive Object Storage deposit over S3 as different operations;
only the latter uses the interactive, human-invoked AAO target.

Astronomy generation is offline by default and uses a checked-in JSON profile
as the authority for both the calculation timestamp and point of reference.
For normal generation, run only:

```sh
make generate-astro
```

That target reads the checked-in ground and Hubble profiles plus bounded
catalogs, producing all-sky, `ground-multiband` observer, and `hubble`
observer SVGs for all six projections without network access. Stable observer
and instrument IDs appear in both filenames and SVG metadata. It does not call
`fetch-astro-data`; `make all` includes the same offline generation
automatically.

`fetch-astro-data` is a separate, optional maintainer operation. Run it only
when deliberately replacing the checked-in Gaia, NASA Exoplanet Archive, and
JPL SBDB snapshots, then review the input diff and regenerate:

```sh
make fetch-astro-data
git diff -- assets.static/astronomy
make generate-astro
make check
```

Neither target calls the other: fetching changes source snapshots but creates
no maps, while generation consumes the snapshots but never refreshes them.

See the
[`astronomy implementation notes`](docs/pages/passes/astronomy.md) for the
San Francisco/Hubble distinction, SGP4 observer geometry, data sources,
instrumentation models, and the planet sizing contract: a 2× fixed display
glyph plus a dotted true-apparent-size outline.

Cloud-atmosphere generation is a source-timed opt-in outside `make all`.
P-Tree supplies physical Himawari clouds with regional/daytime coverage;
public JAXA Earth COGs supply AOD, precipitation, and shortwave radiation.
Refresh requires the existing P-Tree `.netrc` entry, then preparation converts
all observed layers to a common H3 snapshot:

```sh
make install-jaxa-certificate
make EXTERNAL_PASSES=jaxa-ptree authorize-external
make fetch-cloud-atmosphere-data
make prepare-cloud-atmosphere-data
make verify-cloud-atmosphere-data
make generate-cloud-atmosphere
```

See the
[credentialed P-Tree production-download quick start](docs/pages/data/ptree-download.md)
for account registration, secure `.netrc` setup, a login smoke test,
reproducible commands, expected files, and troubleshooting.

Solar illumination is calculated once at generator process start. AOD remains
distinct from smoke and PM2.5, precipitation is not an event count, and
missing data means unobserved. See the
[Cloud-atmosphere implementation notes](docs/pages/passes/cloud-atmosphere.md)
for the astronomy boundary, source and QA contracts, terms, layers, and
limitations.

Orbital Technosphere generation is also offline by default. Its JSON profile
fixes the SGP4 calculation instant and San Francisco reference point, while
checked-in OMM CSV and NASA SSCWeb snapshots preserve the input state:

```sh
make generate-orbiting
make fetch-orbiting-data
```

The default snapshot is `assets.static/orbital-technosphere/20261109`, pinned
to `2026-11-09T01:12:00Z`. NASA's August reference is retained for historical
validation only.

See the [Orbital Technosphere implementation notes](docs/pages/passes/orbital-technosphere.md)
for source feasibility, naming, propagation, detiling layers, and accuracy
limits.

Starlink Star Light v5 reconstructs individual observations from a civil
date, clock time and location. For example, the pinned Detroit birth bundle
can be retrieved and the eight-observation World edition rendered offline.

```sh
python3 scripts/fetch-observation.py --date 1971-04-04 --time 02:10 \
  --place 'Detroit, MI, US' --offline --output build/observations/detroit
make starlink-star-light-v5
make check-starlink-star-light-v5
```

As of 29 November 2026, the verified gallery contains 23 World maps and
23 A3 landscape legends. All seven past observations have orbital plates.
Los Angeles has a predicted sky, with its orbital pair awaiting the
31 December UTC observation. Open `output/starlink-star-light-v5/index.html`
after building.
[v5 observations and production record](docs/development/20261129_starlink_star_light_v5.md#production-record)

The six Brooklyn maps form the 66-page v5.9 A5 book for Julia Bryan-Wilson.
[Print PDF](output/starlink-star-light-v5.9-vjulia-a5/vjulia-starlink-star-light-v5.9-a5.pdf) ·
[Layered SVGs and A5 production record](docs/development/20261129_starlink_star_light_v6.a5.md#brooklyn-a5-edition-status)

Anthropocene generation defaults to two separately pinned accepted families
for complete 2025 and partial 2026: the source-separated particulate
observation atlas and the broad-coverage NOAA CPC temperature field:

```sh
make generate-anthropocene
make generate-anthropocene-artifacts
make generate-anthropocene-cahill-keyes
```

All four year-bearing pass IDs are current **accepted experimental** products.
They remain standard, default-generated, and release eligible across all six
projections; accepted-experimental is a maturity classification, not a
demotion to exploration-only. The
[machine-readable status manifest](contracts/pass-status-v1.json) and
`make check-pass-status` keep that distinction and each pass's evidence
boundary explicit.

The old unqualified observation artifact is removed. Its compatibility aliases
now build the complete-2025 and partial-2026 `anthropocene-particulate` pair,
which preserves station temperature records, rainfall, fire, smoke, flood,
severe weather, and EPA PM2.5 exposure as independent layers:

```sh
make generate-anthropocene-atlas
make generate-anthropocene-atlas-artifacts
```

The explicit `generate-anthropocene-particulate-{2025,2026}`,
`generate-anthropocene-{2025,2026}`, and
`generate-anthropocene-year-artifacts` aliases remain available. A release
refresh of the observation atlas requires
`FIRMS_MAP_KEY` and audits NASA FIRMS acquisition dates plus world regions;
`ANTHROPOCENE_REGIONAL_DEVELOPMENT_ONLY=1` is an explicit local-pipeline
override, not a global release path. EPA AirData remains distinct from NOAA HMS
smoke, and CWFIS remains Canadian QA rather than global fire coverage. See the
[Anthropocene implementation notes](docs/pages/passes/anthropocene/implementation.md)
for classifications, formulas, source research, refresh workflow, and limits.
[Stage 8b enrichment plan](docs/pages/passes/anthropocene/enrichment-plan.md) evaluates the
current North American bias, records the implemented particulate/CPC/FIRMS
increment, and distinguishes the synthetic PurpleAir interface experiment
from the remaining permission-gated observed-data, CAMS, and ocean work.

Resources Stage 12 implements six current-source families: energy, food,
fauna, flora, mineral, and human. Fourteen independently defined products run
across all six projections: solar, wind, nuclear, petroleum-refinery
throughput, food production, fisheries, actual reef-threat geometry, forest
area, rare-earth production, and five human measures. Unlike units are never
combined into a synthetic score:

```sh
make generate-resources-energy-wind-cahill-keyes
make generate-resources-fauna
make generate-resources-human
make generate-resources
```

The [resource metric catalog](docs/pages/passes/resources/metric-catalog.md) distinguishes
the 16 implemented resource metrics from optional-pass infrastructure and 43
exploration-only definitions, including the unreleased LGBTQIA-related and
drug-policy candidates. The
[Stage 12 implementation notes](docs/development/20260815_stage-12.md),
[resources implementation notes](docs/pages/passes/resources/implementation.md),
and [enrichment plan](docs/pages/passes/resources/enrichment-plan.md) define source roles,
the v3 country/spatial contracts, offline snapshot preparation, reef
normalization, coverage QA, and candidate promotion rules.

Stage 12 resource SVG deliverables are deterministic `*.svg.gz` archives. To decompress
every SVG archive in place while keeping each
`.svg.gz` file:

```sh
find assets.generated -type f -name '*.svg.gz' \
  -exec gzip --decompress --keep -- {} +
```

Optional P-Tree, NASA FIRMS, and licensed network-topology passes require
provider-side registration or terms acceptance. After completing that step,
validate the local credentials and authorization without fetching generation
data or printing secrets:

```sh
make install-jaxa-certificate
make authorize-external
```

The mutating companion performs its own authorization check before running the
locally configured acquisition and full-artifact workflows:

```sh
make generate-authorized-external

# strict selection instead of automatic local discovery
make EXTERNAL_PASSES='jaxa-ptree network-topology' \
  NETWORK_TOPOLOGY_LICENSE_ACCEPTED=CC-BY-NC-SA-3.0 \
  generate-authorized-external
```

With no `EXTERNAL_PASSES` override, the target selects P-Tree when its netrc
entry exists, FIRMS when `FIRMS_MAP_KEY` is set, and topology when the exact
license acknowledgement is set; every skipped provider is reported. A
configured P-Tree pass installs the pinned, fingerprint-verified per-user
certificate if it is missing. An explicit pass list is strict. Every resulting
selection must authorize before any fetch or render starts. P-Tree produces
its six SVG/PDF/PNG sets and topology produces its licensed six sets. NASA
FIRMS deliberately stops at the ignored Anthropocene review candidate;
release rendering remains blocked until that candidate is audited and
promoted with its profile checksum and coverage documentation.

Only a completely successful run updates the local, ignored
`.cartofreako/authorized-external-passes` file (mode `0600`). It contains
canonical pass names, never credentials or tokens. Later `make all` runs
automatically include prepared JAXA Cloud-atmosphere and licensed topology
artifacts recorded there. FIRMS is remembered as an authorized refresh, but
still has no default render until a candidate is promoted. A clean checkout
has no state file and retains the standard credential-free graph.

See [Prerequisites](docs/pages/getting-started/prerequisites.md#optional-external-authorization) for
the per-provider variables and selective checks.

Network-swarm generation uses Alpha60's native weighted circles from the local
Dan Da Dan 210 cache, with separate 1080p/4K and 720p/SD plates:

```sh
make generate-network-swarm-authagraph
make generate-network-swarm
```

See the [network-swarm notes](docs/pages/passes/network-swarm.md) and
[saved defaults](docs/pages/getting-started/generation-styles.md) for cache and
library requirements, physical Japan scaling, export and conservation receipts.

Network CDN generation uses the approved `cloud_cdn_cache.bkoz` manifest and
Alpha60 vendor-reel styling. Source pins and reference lookups live in
[`config/cdn-sources.json`](config/cdn-sources.json); override `CDN_SOURCE_PROFILE`
when selecting another snapshot:

```sh
make generate-network-cdn-authagraph
make generate-network-infrastructure
make generate-network-infrastructure-artifacts
```

The separate legacy topology source checks retain their original source profile.

TeleGeography submarine cable and Internet-exchange topology is a separate
CC BY-NC-SA 3.0 opt-in and is never part of `make all` or generation-profile
`"all"`:

```sh
make check-network-infrastructure-topology-sources
make generate-network-infrastructure-topology
make generate-network-infrastructure-topology-artifacts
```

See the
[network-infrastructure implementation notes](docs/pages/passes/network-infrastructure.md)
for source pins, checkout overrides, physical-versus-logical edge semantics,
clustering, licensing, and previews.

The checked `assets.static/fiber-synthesized` cleanup/union is a separate
standard pass. It defaults to the complete 20260805 network and adds unmatched
2022-only routes as subdued historical context:

```sh
make check-fiber-synthesized
make generate-fiber-synthesized
make generate-fiber-synthesized-artifacts
```

See the [Fiber Synthesized implementation notes](docs/pages/passes/network-fiber.md)
for the union-versus-difference decision, exact matching policy, source pins,
license, rendering semantics, and refresh command.

Both bathymetry art families are offline from the same pinned Natural Earth
input as the Earth and water maps. Generate either six-projection suite or its
complete SVG/PDF/PNG artifact family with:

```sh
make generate-bathymetry-roulette
make generate-bathymetry-roulette-artifacts
make generate-bathymetry-hamonshu
make generate-bathymetry-hamonshu-artifacts
```

See the [Bathymetry Roulette implementation notes](docs/pages/passes/bathymetry/roulette.md)
for the cycloid-minimum depth catalogue, filled 30% forms, Voronoi grouping,
restored blue ramp, accepted moiré, and layer contract. The separate
[Bathymetry Hamonshū notes](docs/pages/passes/bathymetry/hamonshu.md)
document its source-indexed Izzi motifs, density/curvature depth mapping,
shared field architecture, provenance, commands, and verification.
