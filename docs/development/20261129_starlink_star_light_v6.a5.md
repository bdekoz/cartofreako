# Star light, Star bright, Starlink I see tonight

This A5 book for Julia Bryan-Wilson draws on six Brooklyn sky and orbital
plates for 1 August 1973 and 1 August 2026.
[Source observations and v5 production record](20261129_starlink_star_light_v5.md#production-record)

## Brooklyn A5 edition status

**v5.9 is the current digital proof.** The 30 November 2026 publication
commit contains the 66-page A5 interior, one layered SVG per page and a ZIP
of all 66 SVGs.
[Publication commit f48c291](https://github.com/bdekoz/cartofreako/commit/f48c291f21fbf1f4801bcf7db788b4c54bf90708) ·
[Print PDF](../../output/starlink-star-light-v5.9-vjulia-a5/vjulia-starlink-star-light-v5.9-a5.pdf) ·
[Layered SVGs (ZIP)](../../output/starlink-star-light-v5.9-vjulia-a5/svg-pages/vjulia-starlink-star-light-v5.9-a5-svg-pages.zip)

Page 1 sets the title on four lines in 56 pt Atkinson Hyperlegible Bold,
twice its v5.8 size. The 9.5 pt italic preparation credit reads at 90°
to the title. Page 2 gives the Earth observations. On page 3, six labeled
crops correspond to the A–F regions on the full map below. One horizontal
line marks the middle of the fold and paired vertical lines show the
column overlaps. Contents has its own page 4, facing the archive notes
on page 5. The Coda on page 66 uses 9 pt body text and a 6 pt footer.

Before each map, a two-page opening reverses the map palette. Both pages
use full-bleed amber (`#fcc553`) with wine lettering (`#240413`). The left
page names the map. On the right, the day, month and year each occupy
their own line, sized to fill the page inside a 12 mm trim margin.
Six full-bleed map panels follow, then that map’s two-page index.

| Map | Year | Opening | Cartographic panels | Index |
| --- | ---: | ---: | ---: | ---: |
| The complete sky | 1973 | 6–7 | 8–13 | 14–15 |
| The complete sky | 2026 | 16–17 | 18–23 | 24–25 |
| Above the Brooklyn horizon | 1973 | 26–27 | 28–33 | 34–35 |
| Above the Brooklyn horizon | 2026 | 36–37 | 38–43 | 44–45 |
| The global orbital population | 1973 | 46–47 | 48–53 | 54–55 |
| The global orbital population | 2026 | 56–57 | 58–63 | 64–65 |

### A–F locator and panel captions

On all 36 map panels the lower-right grid measures 16.2 × 8.4 mm, 75% of
its v5.8 size. The top row reads A/C/E and the bottom row B/D/F. Red
marks the active panel. The bottom and right grid rules sit 3.175 mm
inside the turned PDF page, and the outer cells carry their color to the
bleed edges. Both caption lines end 1.5 mm to the left of the grid.

The six letters, the panel number and position, and the plate/date/folio
line all use **5 pt Atkinson Hyperlegible Next ExtraLight Italic** (weight
200). The reading guide uses the same face and size for its panel keys.
The SVGs use neutral gray `#767676`. A white outline gives the lettering
a 4.54∶1 contrast boundary over wine and red. The PDF prints the gray in
61.7% process black.
[Map panel, page 49](../../output/starlink-star-light-v5.9-vjulia-a5/svg-pages/page-49.svg) ·
[Reading guide, page 3](../../output/starlink-star-light-v5.9-vjulia-a5/svg-pages/page-03.svg) ·
[Font and license](../../assets/fonts/atkinson-hyperlegible-next/OFL.txt) ·
[Upstream TrueType font](https://github.com/googlefonts/atkinson-hyperlegible-next/blob/7925f50f649b3813257faf2f4c0b381011f434f1/fonts/ttf/AtkinsonHyperlegibleNext-ExtraLightItalic.ttf) ·
[WCAG text contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)

### Map marks and printed symbol keys

On the orbital maps, catalogued objects use light blue triangles. Debris
crosses retain the 3× enlargement that makes them visible among the
plotted objects. The 2026 Brooklyn horizon panels (pages 38–43) center
each Starlink NORAD number above its point in 5 pt Atkinson Hyperlegible
Regular. The 459 distinct IDs appear 620 times across the overlapping
panels. The shorter caption leaves room for NORAD 64904 on page 38 as
well as page 39.

On the six symbol-key pages (14, 24, 34, 44, 54 and 64), all 57 icons
print directly on white paper. Each measures **8 pt across its largest
painted dimension**, including its outline. Debris uses a **white-filled
X with a 0.25 pt process-black outline**. Pale sky discs and white rings
have a fine gray edge so their shapes are visible on paper.
[1973 global orbital key, page 54](../../output/starlink-star-light-v5.9-vjulia-a5/svg-pages/page-54.svg)

### SVG layers

Each of the 66 standalone SVGs has named Inkscape layers. On map pages the source
legend categories supply the layers, including Starlink, debris and its
contrast strokes, catalogued objects, and the individual constellations.
Each debris outline matches a plotted cross at its NORAD object's position.
The source layout also copied the key's sample outline onto each orbital
master. The v5.9 map layers omit this stray sample.
The A–F locator, map callouts and printed Starlink NORAD IDs have their
own layers. Index pages group the swatch, label and count for each key.

The v5.8 page 49 global panel F is page 63 in this edition.
[Page 63 SVG](../../output/starlink-star-light-v5.9-vjulia-a5/svg-pages/page-63.svg)

### Rebuild the A5 edition

| Task | Command |
| --- | --- |
| Verify the committed PDF and SVG bundle against the source plates | `make check-publication-vjulia-a5` |
| Rebuild the PDF, layered SVG pages and ZIP | `make publication-vjulia-a5` |
| Export the SVG pages and ZIP again from the existing PDF | `make publication-vjulia-a5-svg` |

The full check reads the locally generated Brooklyn plates under
`output/starlink-star-light-v5/vjulia/`. On a fresh checkout, run
`make starlink-star-light-v5` before checking the committed proof.
The book rebuild runs that step automatically if either Brooklyn observation
manifest is missing. [Source plate build instructions](20261129_starlink_star_light_v5.md#retrieve-one-observation-or-rebuild-the-edition)

To check an earlier proof, set `PUBLICATION_VJULIA_A5_OUTPUT` to its
directory, for example `make check-publication-vjulia-a5 PUBLICATION_VJULIA_A5_OUTPUT=output/starlink-star-light-v5.8-vjulia-a5`.
The builder uses the sibling Izzi checkout (`../izzi`) for print color
conversion. It requires Inkscape, Poppler,
Ghostscript, its CMYK profile, and Python with ReportLab, lxml, Pillow,
FontTools, NumPy and pikepdf. [Edition builder](../../scripts/build-vjulia-a5.py)

**Verified 1 December 2026.** Ghostscript decoded all 66 pages. Local
preflight measured peak total ink at 239.61% and checked the 312 A–F
letters and caption text runs at 5 pt across the 36 map panels and the
reading guide. All 66 standalone SVGs matched their copies in the ZIP.
The edition receipt records the PDF’s SHA-256. The SVG manifest records
the ZIP and individual page hashes. Independent PDF/X certification and
a bound print proof remain open.
[Edition receipt](../../output/starlink-star-light-v5.9-vjulia-a5/edition.json) ·
[SVG page and layer manifest](../../output/starlink-star-light-v5.9-vjulia-a5/svg-pages/manifest.json) ·
[Interior preflight](../../scripts/vjulia_a5_check.py)

## vjulia A5 print plan for IngramSpark

Each of the six Brooklyn maps occupies **three facing spreads (six pages)**,
followed by a two-page index. The book pairs the two dates by subject. Both
observations are 1 August at 16:58 EDT (20:58 UTC), in 1973 and 2026.
The print plan calls for an A5 portrait, perfect-bound paperback with
Premium Color on 70 lb white paper. The original plan supplied 53 interior
pages. The v5.9 interior supplies 66 pages.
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
| **v5.3–v5.9 · Three spreads / six full-bleed pages** | **Book turned sideways, three columns of two pages** | **618 × 268 mm** | **55.3%** | **5.3 pt** | **3.3 pt** |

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

### Page order through v5.8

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
9 pt for sky names, numbered map callouts and key text, and 10.5 pt for
reading notes. On pages 28–33 through v5.8 (38–43 in v5.9), center each
Starlink NORAD ID above its sunburst at 5 pt. The Coda uses 9 pt body text and a 6 pt footer.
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
3. Export individual portrait pages in reading order (53 through v5.8, 66 in v5.9), each at
   IngramSpark's A5 trim (5.83 × 8.27 in). Add 0.125 in bleed at the
   top, bottom and outside, giving a 5.955 × 8.52 in PDF page. The binding
   edge coincides with trim on alternating sides. Rotate the
   artwork within the pages. Use embedded fonts, process CMYK, 100K body
   text, at most 240% total ink and 300 ppi for any raster elements. Omit
   printer marks. Validate PDF/X-1a:2001 with a print preflight tool.
   Produce the separate wraparound cover on the provider's template for
   the confirmed stock and bound page count for the chosen edition, with 0.125 in exterior bleed
   and the back-cover barcode area reserved.
   [IngramSpark File Creation Guide, pp. 10–13, 18–21, 40](https://www.ingramspark.com/hubfs/downloads/file-creation-guide.pdf) ·
   [Cover template generator](https://myaccount.ingramspark.com/Portal/Tools/CoverTemplateGenerator)
4. Print the 1973 sky and the densest 2026 orbital opening at 100% and
   inspect a bound proof. Check the reversed labels against the wine field,
   the aquamarine host rings, the horizon and the global satellite groups
   in print. Trace a feature through both kinds of join with the book held
   naturally open. Adjust label placement, line weight or overlap if the
   proof loses information, then regenerate and recheck both dates.

## v5.8 proof record

In v5.8, page 2 groups the 1973 and 2026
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
[Interior preflight](../../scripts/vjulia_a5_check.py)
