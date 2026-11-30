#!/usr/bin/env python3
"""Compose the six Brooklyn plates and their immediately following indexes."""
import argparse
from functools import lru_cache
from itertools import groupby
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

from fontTools.pens.reportLabPen import ReportLabPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont as OutlineFont
from PIL import ImageColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

import vjulia_a5_art as art
import vjulia_a5_layers as layers
import vjulia_a5_svg as svg_pages
from dataset import digest, lock
from observation import publish_directory


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'output/starlink-star-light-v5/vjulia'
EDITION = 'v5.9'
DEFAULT_OUTPUT = ROOT / f'output/starlink-star-light-{EDITION}-vjulia-a5'
BOOK = f'vjulia-starlink-star-light-{EDITION}-a5.pdf'
PROFILE = art.PRINT_PROFILE
W, H = art.TRIM_W, art.TRIM_H
FACE, BOLD, ITALIC = 'Atkinson', 'Atkinson Bold', 'Atkinson Italic'
PANEL_FACE = 'Atkinson Hyperlegible Next ExtraLight Italic'
ID_OUTLINE_PT = .5
FONT_FILES = {face: ROOT / 'assets/fonts/atkinson-hyperlegible' / f'AtkinsonHyperlegible-{style}.ttf'
              for face,style in ((FACE,'Regular'),(BOLD,'Bold'),(ITALIC,'Italic'))}
FONT_FILES[PANEL_FACE] = ROOT / 'assets/fonts/atkinson-hyperlegible-next/AtkinsonHyperlegibleNext-ExtraLightItalic.ttf'
BLACK, WHITE = (0, 0, 0, 1), (0, 0, 0, 0)
PANEL_TEXT = (0, 0, 0, .617)
GREY, RULE = (0, 0, 0, .72), (0, 0, 0, .25)
TITLES = {'SLSL1': 'The complete sky', 'SLSL2': 'Above the Brooklyn horizon',
          'SLSL3': 'The global orbital population'}
TITLE_LINES = ('Star light,', 'Star bright,', 'Starlink I', 'see tonight')
WORK_TITLE = ' '.join(TITLE_LINES)
TITLE_CREDIT = ('astro and orbital astro chart for Julia Bryan-Wilson prepared '
                '2026-11-29 SF, CA, USA * Devastation Pacific')
CODA_URLS = dict(work='https://benjamin.dekosnik.com/star-light-star-bright-starlink-i-see-tonight/',
                 cartofreako='http://cartofreako.org/', artist='https://benjamin.dekosnik.com/')


def register_fonts():
    for face,path in FONT_FILES.items():
        pdfmetrics.registerFont(TTFont(face,path))


def length(text, size, face=FACE):
    return pdfmetrics.stringWidth(text, face, size) / mm


def label(c, x, y, text, size=10, face=FACE, color=BLACK, align='left'):
    c.setFillColorCMYK(*color)
    c.setFont(face, size)
    fn = {'left': c.drawString, 'right': c.drawRightString, 'center': c.drawCentredString}[align]
    fn(x * mm, y * mm, str(text))


def line(c, x, y, x2, y2, color=RULE, weight=.45):
    c.setStrokeColorCMYK(*color)
    c.setLineWidth(weight)
    c.line(x * mm, y * mm, x2 * mm, y2 * mm)


def rectangle(c, x, y, w, h, color):
    c.setFillColorCMYK(*color)
    c.rect(x * mm, y * mm, w * mm, h * mm, stroke=0, fill=1)


def locator_captions(ch, panel):
    """Scale the page 9 measures about the lower-right corner."""
    page = ch['first']+panel
    bottom = art.locator_bottom(page)
    size = art.LOCATOR_TYPE_PT
    lines = [(f'Panel {art.LETTERS[panel]} · {panel+1}/6 · {art.panel_position(panel)}',
              length('Panel F · 6/6 · Lower right',size,BOLD), bottom+art.CELL_H+1.55*art.LOCATOR_SCALE),
             (f"{ch['plate']} · Brooklyn · 1 Aug {ch['year']} · p. {page}",
              length('SLSL1 · Brooklyn · 1 Aug 1973 · p. 9',size,FACE), bottom+1.55*art.LOCATOR_SCALE)]
    for text, width, baseline in lines:
        tracking = (width-length(text,size,PANEL_FACE))*mm/(len(text)-1)
        yield text, art.GRID_X-2*art.LOCATOR_SCALE-width, baseline, width, tracking


def locator_obstacles(ch, panel):
    """Reserve the grid and the two lines of type in top-down map coordinates."""
    top = art.PANEL_H-art.locator_bottom(ch['first']+panel)-2*art.CELL_H
    boxes = [(art.GRID_X, top, art.PANEL_W, art.PANEL_H)]
    for _, left, baseline, width, _ in locator_captions(ch, panel):
        boxes.append((left-.3, art.PANEL_H-baseline-2.6,
                      left+width+.3, art.PANEL_H-baseline+.8))
    return boxes


class CaptionPen(ReportLabPen):
    def _closePath(self):
        # A canvas PDFPath uses close(), while the graphics Path uses closePath().
        self.path.close()


@lru_cache(maxsize=3)
def caption_font(face):
    return OutlineFont(FONT_FILES[face])


def outlined_label(c, text, face, left, baseline, size, color, edge, stroke, tracking=0, backing=None):
    """Stroke the glyph outlines beneath one searchable line, leaving the map visible between words."""
    font = caption_font(face)
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    scale = size/font['head'].unitsPerEm
    c.saveState()
    c.translate(left*mm,baseline*mm)
    c.scale(scale,scale)
    c.setLineJoin(1)
    path = c.beginPath()
    pen = CaptionPen(glyphs,path)
    offset = 0
    for ch in text:
        glyph = glyphs[cmap[ord(ch)]]
        glyph.draw(TransformPen(pen,(1,0,0,1,offset,0)))
        offset += glyph.width + tracking/scale
    if backing is not None:
        c.setStrokeColorCMYK(*backing)
        c.setLineWidth(1.5/scale)
        c.drawPath(path,stroke=1,fill=0)
    c.setStrokeColorCMYK(*edge)
    c.setLineWidth(stroke/scale)
    c.drawPath(path,stroke=1,fill=0)
    c.restoreState()
    c.setFillColorCMYK(*color)
    c.setFont(face,size)
    c.drawString(left*mm,baseline*mm,text,charSpace=tracking)


def draw_locator(c, ch, active, wine, bleed_bottom, bleed_right):
    """Keep the grid fixed on the PDF page and carry the outer cell colors to its edges."""
    cell_w, cell_h = art.CELL_W, art.CELL_H
    bottom = art.locator_bottom(ch['first']+active)
    for panel, letter in enumerate(art.LETTERS):
        col, row = divmod(panel, 2)
        x, y = art.GRID_X + col*cell_w, bottom+(1-row)*cell_h
        color = art.PANEL_RED if panel == active else wine
        if col == 2:
            rectangle(c, art.PANEL_W, y, bleed_right-art.PANEL_W, cell_h, color)
        if row == 1:
            right = bleed_right if col == 2 else x+cell_w
            rectangle(c, x, bleed_bottom, right-x, bottom-bleed_bottom, color)
        c.setFillColorCMYK(*color)
        c.setStrokeColorCMYK(*WHITE)
        c.setLineWidth(.45*art.LOCATOR_SCALE)
        c.rect(x*mm,y*mm,cell_w*mm,cell_h*mm,stroke=1,fill=1)
        locator_label(c, x+cell_w/2, y+(cell_h-art.LOCATOR_TYPE_PT/mm)/2+.3, letter, align='center')
    for text,left,baseline,_,tracking in locator_captions(ch,active):
        locator_label(c, left, baseline, text, tracking=tracking, backing=wine)


def locator_label(c, x, y, text, align='left', tracking=0, backing=None):
    width = length(text, art.LOCATOR_TYPE_PT, PANEL_FACE)
    left = x - {'left':0, 'center':width/2, 'right':width}[align]
    outlined_label(c, text, PANEL_FACE, left, y, art.LOCATOR_TYPE_PT, PANEL_TEXT, WHITE, .45, tracking, backing)


def display_bounds(word):
    """Return the unscaled ink bounds, including each letter's advance."""
    font = caption_font(BOLD)
    pen = 0
    boxes = []
    for char in word:
        name = font.getBestCmap()[ord(char)]
        glyph = font['glyf'][name]
        boxes.append((pen+glyph.xMin, glyph.yMin, pen+glyph.xMax, glyph.yMax))
        pen += font['hmtx'][name][0]
    return (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes))


def paragraph(c, x, top, width, text, size=10.5, leading=5.0, color=BLACK):
    words = text.split()
    row = ''
    for word in words:
        test = (row + ' ' + word).strip()
        if row and length(test, size) > width:
            label(c, x, top, row, size, color=color)
            top -= leading
            row = word
        else:
            row = test
        if length(row, size) > width + .05:
            raise ValueError('Word exceeds text column: ' + row)
    if row:
        label(c, x, top, row, size, color=color)
        top -= leading
    return top


def place_form(c, name, source_box, dest, source_height):
    """source_box uses top-down PDF points, dest uses bottom-up reader millimetres."""
    sx, sy, sw, sh = source_box
    x, y, w, h = dest
    scale = w * mm / sw
    if not math.isclose(scale, h * mm / sh, rel_tol=.0002):
        raise ValueError('Artwork aspect ratio changed')
    c.saveState()
    clip = c.beginPath()
    clip.rect(x * mm, y * mm, w * mm, h * mm)
    c.clipPath(clip, stroke=0)
    c.transform(scale, 0, 0, scale, x * mm - sx * scale,
                (y + h) * mm - (source_height - sy) * scale)
    c.addLiteral('/' + name + ' Do')
    c.restoreState()


def overlaps(a, b, gap=.55):
    return (a[0] < b[2] + gap and b[0] < a[2] + gap and
            a[1] < b[3] + gap and b[1] < a[3] + gap)


def place_labels(ch):
    """Assign each anchor one panel. Keep type and neighboring anchors apart."""
    by_panel = [[] for _ in art.PANELS]
    reserved = [locator_obstacles(ch,i) for i in range(len(art.PANELS))]
    for item in ch['labels']:
        if item.get('group') == 'starlink' and ch['starlink_labels']:
            # The representative's printed NORAD number is already its index reference.
            copies = [o for o in ch['starlink_labels'] if o['norad']==item['norad']]
            ref = max(copies,key=lambda o:min(o['box'][0],o['box'][1],
                      art.PANEL_W-o['box'][2],art.PANEL_H-o['box'][3]))
            item.pop('tag')
            item.update({k:ref[k] for k in ('panel','page','anchor','box')},
                        display=item['norad'], size=art.STARLINK_ID_PT, indexed_by_id=True)
            continue
        x, y = item['xy']
        choices = []
        for p,(px,py) in enumerate(art.PANELS):
            ax,ay = x-px,y-py
            clearance = min(ax,art.PANEL_W-ax,ay,art.PANEL_H-ay)
            if clearance >= -.01 and not any(overlaps((ax,ay,ax,ay),b,.6) for b in reserved[p]):
                choices.append((clearance,p))
        if not choices:
            raise ValueError(f"No unobscured panel for {item['name']}")
        _,panel = max(choices)
        item['panel'] = panel
        item['page'] = ch['first'] + panel
        xp, yp = art.PANELS[panel]
        item['anchor'] = (x-xp, y-yp)
        by_panel[panel].append(item)

    for panel,items in enumerate(by_panel):
        occupied = reserved[panel] + [o['box'] for o in ch['starlink_labels'] if o['panel']==panel]
        for item in items:
            text = item.get('tag', item['name'])
            size = 9
            face = BOLD if 'tag' in item or item.get('host') else FACE
            ax, ay = item['anchor']
            width, height = length(text, size, face) + 1.7, size / mm + 1.05
            candidates = []
            for dy in (0, -4.8, 4.8, -9.6, 9.6, -15, 15, -22, 22, -30, 30):
                for right in (True, False):
                    left = ax+2.0 if right else ax-width-2.0
                    left = max(art.SAFE, min(left, art.PANEL_W-width-art.SAFE))
                    top = max(art.SAFE, min(ay-height/2+dy, art.PANEL_H-height-art.SAFE))
                    box = (left, top, left+width, top+height)
                    if any(overlaps(box, b) for b in occupied):
                        continue
                    if any(overlaps(box, (o['anchor'][0]-.45, o['anchor'][1]-.45,
                                          o['anchor'][0]+.45, o['anchor'][1]+.45), .3)
                           for o in items):
                        continue
                    distance = math.hypot(max(left-ax, ax-box[2], 0), max(top-ay, ay-box[3], 0))
                    candidates.append((distance + abs(dy)*.15 + (0 if right else .12), box))
            if not candidates:
                raise ValueError('No readable placement for ' + item['name'])
            box = min(candidates)[1]
            item.update(box=box, size=size, face=face, display=text)
            occupied.append(box)


def place_starlink_ids(ch):
    """Center each ID above its sunburst on the master, then cut matching copies at the joins."""
    if not ch['starlink']:
        return []
    size = art.STARLINK_ID_PT
    font = caption_font(FACE)
    digits = [font['glyf'][font.getBestCmap()[ord(c)]] for c in '0123456789']
    em = size / font['head'].unitsPerEm / mm
    halo = ID_OUTLINE_PT / 2 / mm
    below_baseline = -min(g.yMin for g in digits)*em + halo
    height = max(g.yMax for g in digits)*em + halo + below_baseline
    # Protect the white intersection of every debris X. Open spaces between
    # the digits remain transparent and the red sunburst stays below the type.
    occupied = [(x-.12,y-.12,x+.12,y+.12) for x,y in ch['observer_debris']]
    corners = [locator_obstacles(ch,p) for p in range(len(art.PANELS))]
    placed = []
    for obj in sorted(ch['starlink'], key=lambda o: (-o['xy'][1],o['norad'])):
        x, y = obj['xy']
        half = length(obj['norad'],size)/2 + halo
        left, right = x-half, x+half
        bottom = y-.88
        # Work upwards from the ray, keeping the horizontal center fixed.
        # Processing the lower stars first keeps close trains in vertical order.
        gap = .12
        column = (box for box in occupied if box[0]<right+gap and left<box[2]+gap)
        for _,top,_,base in sorted(column,key=lambda b:-b[3]):
            if bottom-height<base+gap and top-gap<bottom:
                bottom = top-gap
        top = bottom-height
        occupied.append((left,top,right,bottom))
        for p,(px,py) in enumerate(art.PANELS):
            ax, ay = x-px, y-py
            box = (left-px,top-py,right-px,bottom-py)
            if not (0<=ay<=art.PANEL_H and .18<=box[0] and box[2]<=art.PANEL_W-.18 and
                    .18<=box[1] and box[3]<=art.PANEL_H-.18):
                continue
            if any(overlaps(box,b,.15) or overlaps((ax,ay,ax,ay),b,.5) for b in corners[p]):
                continue
            placed.append(dict(norad=obj['norad'],panel=p,page=ch['first']+p,anchor=(ax,ay),
                               baseline=bottom-below_baseline-py,box=box))
    if {o['norad'] for o in placed} != {o['norad'] for o in ch['starlink']}:
        raise ValueError('A Starlink ID does not fit above its point on any panel')
    return placed


class Book:
    def __init__(self, work, chapters, ink):
        self.chapters = chapters
        self.work = work
        self.pages = []
        self.c = Canvas(str(work / 'type.pdf'), pagesize=((W+art.BLEED)*mm, (H+2*art.BLEED)*mm), invariant=1,
                        pageCompression=1, initialFontName=FACE, pdfVersion=(1, 3))
        self.c.setTitle(f'{WORK_TITLE} · Brooklyn · A5 {EDITION}')
        self.c.setAuthor('Cartofreako')
        self.wine = ink.color(ImageColor.getrgb(art.WINE))
        self.amber = ink.color(ImageColor.getrgb(art.AMBER))

    def page(self, kind, chapter=None, turned=False):
        page = dict(kind=kind)
        if chapter is not None:
            page.update(plate=chapter['plate'], year=chapter['year'])
        self.pages.append(page)
        tx,ty = art.trim_origin(len(self.pages))
        self.c.translate(tx*mm,ty*mm)
        if turned:
            self.c.translate(W*mm, 0)
            self.c.rotate(90)
        layers.mark(self.c, kind.replace(' ', '-'))
        return len(self.pages)

    def footer(self, n, name, size=9):
        layers.mark(self.c, 'folio')
        line(self.c, 17, 22, W-17, 22)
        label(self.c, 17, 16, name, size, color=GREY)
        label(self.c, W-17, 16, str(n), size, BOLD, align='right')

    def front(self):
        c = self.c
        self.page('title')
        label(c, 17, H-27, 'CARTOFREAKO', 11, BOLD)
        layers.mark(c, 'work-title')
        for i, title_line in enumerate(TITLE_LINES):
            label(c, 17, H-64-i*20, title_line, 56, BOLD, self.wine)
        layers.mark(c, 'observation-dates')
        label(c, 17, H-150, 'Brooklyn', 21, BOLD)
        label(c, 17, H-159, '1 August 1973  /  1 August 2026', 12)
        layers.mark(c, 'dedication')
        c.saveState()
        c.translate((W-17)*mm, (H-length(TITLE_CREDIT,9.5,ITALIC))*mm/2)
        c.rotate(90)
        label(c, 0, 0, TITLE_CREDIT, 9.5, ITALIC, GREY)
        c.restoreState()
        layers.mark(c, 'folio')
        label(c, W-17, 16, '1', 9, BOLD, align='right')
        c.showPage()

        self.page('observations')
        label(c, 17, H-24, 'Earth observations', 21, BOLD, self.wine)
        paragraph(c, 17, H-38, W-34, 'The two charts use the same Brooklyn reference point '
                  'and local clock time, 53 years apart.')
        label(c, 17, H-62, 'Brooklyn, New York', 14, BOLD)
        label(c, 17, H-70, '40.6501° N   73.94958° W   /   nominal sea level', 10)
        label(c, 17, H-79, '1 August   ·   16:58 EDT   ·   20:58 UTC', 11)
        self.footer(2, 'Brooklyn  /  Observations')
        c.showPage()
        self.reading_guide(self.chapters[0])

        n = self.page('contents')
        label(c, 17, H-25, 'Contents', 23, BOLD, self.wine)
        for x, t in [(17,'Map'),(69,'Year'),(94,'Opening'),(113,'Plates'),(131,'Index')]:
            label(c, x, H-48, t, 9, BOLD, align='right' if x>69 else 'left')
        short = {'SLSL1':'Complete sky','SLSL2':'Observer sky','SLSL3':'Global orbits'}
        y = H-62
        for plate, chapters in groupby(self.chapters, key=lambda ch: ch['plate']):
            layers.mark(c, 'contents-'+plate.lower())
            label(c, 17, y, short[plate], 10)
            for ch in chapters:
                first = ch['first']
                label(c, 69, y, ch['year'], 10)
                label(c, 94, y, f'{first-2}–{first-1}', 10, align='right')
                label(c, 113, y, f'{first}–{first+5}', 10, align='right')
                label(c, 131, y, f'{first+6}–{first+7}', 10, align='right')
                y -= 9
            y -= 8
        self.footer(n, 'Brooklyn  /  Contents')
        c.showPage()

        self.archive_notes()

    def reading_guide(self, chapter):
        c = self.c
        self.page('reading guide')
        self.pages[-1]['example'] = dict(plate=chapter['plate'], year=chapter['year'], first=chapter['first'])
        label(c, 17, H-24, 'Reading a map', 23, BOLD, self.wine)
        paragraph(c,17,H-36,W-34,'Turn the book clockwise. Each spread pairs an upper and a lower panel. '
                  'The red cell in the lower-right corner marks your panel.',10.5,4.7)
        width, gap, band = W-34, 1.05, 5.6
        cw = (width-2*gap)/3
        image_h = cw*art.PANEL_H/art.PANEL_W
        row_h = image_h+band
        grid_top = H-52
        for panel, (px,py) in enumerate(art.PANELS):
            col,row = divmod(panel,2)
            x = 17+col*(cw+gap)
            y = grid_top-row*(row_h+gap)-row_h
            source = tuple(v*mm/art.SCALE for v in (px,py,art.PANEL_W,art.PANEL_H))
            layers.mark(c, 'map')
            place_form(c,'GuideMap',source,(x,y+band,cw,image_h),art.HEIGHT*72)
            layers.mark(c, 'locator')
            rectangle(c,x,y,cw,band,art.PANEL_RED if panel==0 else self.wine)
            locator_label(c,x+1.3,y+1.8,art.LETTERS[panel])
            locator_label(c,x+6.5,y+1.8,f'{panel+1}/6')
            locator_label(c,x+cw-1.3,y+1.8,art.panel_position(panel),'right')

        # On the uncut map, paired vertical rules show the column overlaps.
        # A single horizontal rule marks the middle of the shared fold.
        layers.mark(c, 'guide-text')
        label(c,17,86,'Full map',11,BOLD)
        label(c,W-17,86,'Brooklyn sky · 1 August '+chapter['year'],9,align='right')
        scale = width/art.MAP_W
        overview_h, top = art.MAP_H*scale, 82.5
        bottom = top-overview_h
        layers.mark(c, 'map')
        place_form(c,'GuideMap',(0,0,art.WIDTH*72,art.HEIGHT*72),(17,bottom,width,overview_h),art.HEIGHT*72)
        layers.mark(c, 'guide-dividers')
        for px in (art.PANELS[2][0],art.PANEL_W,art.PANELS[4][0],art.PANELS[2][0]+art.PANEL_W):
            x = 17+px*scale
            line(c,x,bottom,x,top,WHITE,.35)
        y = top-art.MAP_H*scale/2
        line(c,17,y,W-17,y,WHITE,.35)
        layers.mark(c, 'locator')
        for panel,letter in enumerate(art.LETTERS):
            col,row = divmod(panel,2)
            start_x = 0 if col==0 else art.PANELS[2*(col-1)][0]+art.PANEL_W
            x = 17+start_x*scale+1.3
            y = top-(art.PANEL_H*scale if row else 0)-5.6
            rectangle(c,x,y,5.1,4.6,art.PANEL_RED if panel==0 else self.wine)
            locator_label(c,x+2.55,y+1.45,letter,'center')
        layers.mark(c, 'guide-text')
        paragraph(c,17,bottom-4.1,width,f'Paired vertical lines mark the {art.COLUMN_OVERLAP:g} mm column overlaps. '
                  'The horizontal line marks the middle of the fold.',9,3.9)
        self.footer(3, 'Brooklyn  /  Reading guide')
        c.showPage()

    def opening(self, ch):
        """Set a facing title and date in the reversed map palette."""
        c = self.c
        lines = {'SLSL1':('The complete','sky'), 'SLSL2':('Above the','Brooklyn','horizon'),
                 'SLSL3':('The global','orbital','population')}[ch['plate']]
        margin = 12
        usable = W - 2*margin
        for kind in ('map title', 'observation date'):
            n = self.page(kind, ch)
            tx,ty = art.trim_origin(n)
            layers.mark(c, 'background')
            rectangle(c,-tx,-ty,W+art.BLEED,H+2*art.BLEED,self.amber)
            layers.mark(c,kind.replace(' ','-'))
            if kind == 'map title':
                size = min(54, usable/max(length(s,1,BOLD) for s in lines))
                leading = size*1.10/mm
                baseline = H/2 + (len(lines)-1)*leading/2 - size*.32/mm
                for i,word in enumerate(lines):
                    label(c,margin,baseline-i*leading,word,size,BOLD,self.wine)
            else:
                em = caption_font(BOLD)['head'].unitsPerEm
                bottom = margin
                draws = []
                for word in (ch['year'],'August','1'):
                    l,b,r,t = display_bounds(word)
                    scale = min(usable/(r-l),(H-margin-bottom)/(t-b))
                    draws.append((margin-l*scale, bottom-b*scale, word, scale*em*mm))
                    bottom += (t-b)*scale+9
                for x,y,word,size in reversed(draws):
                    label(c,x,y,word,size,BOLD,self.wine)
            c.showPage()

    def map_page(self, ch, panel):
        c = self.c
        self.page('map', ch, turned=True)
        self.pages[-1].update(panel=panel, letter=art.LETTERS[panel], number=panel+1)
        px, py = art.PANELS[panel]
        w, h = art.PANEL_W, art.PANEL_H
        bleed = art.BLEED
        top_extra = bleed if panel % 2 == 0 else 0
        dest = (-bleed, top_extra-bleed, w+2*bleed, h+bleed)
        # Extend the plate's own paper beyond the outside edge of the master.
        # Interior cuts carry the actual neighboring vector geometry into bleed.
        layers.mark(c, 'background')
        rectangle(c,*dest,self.wine)
        source_box = tuple(v*mm/art.SCALE for v in (px-bleed,py-top_extra,dest[2],dest[3]))
        layers.mark(c, 'map')
        place_form(c,'Map',source_box,dest,art.HEIGHT*72)
        layers.mark(c, 'starlink-ids')
        for item in ch['starlink_labels']:
            if item['panel']==panel:
                number = item['norad']
                left = item['anchor'][0]-length(number,art.STARLINK_ID_PT)/2
                outlined_label(c,number,FACE,left,h-item['baseline'],art.STARLINK_ID_PT,
                               self.amber,self.wine,ID_OUTLINE_PT)
        layers.mark(c, 'map-labels')
        for item in ch['labels']:
            if item['panel'] != panel or item.get('indexed_by_id'):
                continue
            x, y = item['anchor']
            x0, y0, x1, y1 = item['box']
            ax, ay = x, h-y
            tipx = min(max(x,x0),x1)
            tipy = h-min(max(y,y0),y1)
            dist = math.hypot(tipx-ax,tipy-ay)
            if dist > 1.3:
                sx, sy = ax+.7*(tipx-ax)/dist, ay+.7*(tipy-ay)/dist
                line(c, sx, sy, tipx, tipy, self.wine, 1.05)
                line(c, sx, sy, tipx, tipy, WHITE, .42)
            xtext, ytext = x0+.85, h-y1+.85
            if 'tag' in item:
                rectangle(c, x0, h-y1, x1-x0, y1-y0, WHITE)
                label(c, xtext, ytext, item['display'], item['size'], BOLD)
            else:
                if ch['plate'] == 'SLSL3':
                    rectangle(c, x0, h-y1, x1-x0, y1-y0, self.wine)
                label(c,xtext,ytext,item['display'],item['size'],item['face'],
                      self.amber if item.get('host') else WHITE)
        layers.mark(c, 'locator')
        draw_locator(c, ch, panel, self.wine, dest[1], dest[0]+dest[2])
        c.showPage()

    def index_head(self, ch, sub):
        c = self.c
        label(c,17,W-23,TITLES[ch['plate']],20,BOLD,self.wine)
        label(c,H-17,W-22,ch['year'],18,BOLD,self.wine,align='right')
        label(c,17,W-31,sub,10,BOLD)
        label(c,H-17,W-31,'1 August   ·   16:58 EDT   /   20:58 UTC',9,align='right')
        line(c,17,W-35,H-17,W-35)

    def index(self, ch):
        n = self.page('index', ch, turned=True)
        c = self.c
        self.index_head(ch, 'Map index   /   '+ch['plate'])
        keys = ch['sections'][0]['keys']
        label(c,17,106,'Symbols and counts',11,BOLD)
        label(c,78,106,'Named objects and panel / page' if ch['plate']=='SLSL1' else 'Map callouts',11,BOLD)
        slot = art.KEY_SLOT_PT
        slot_mm = slot/mm
        orbital = ch['plate'] != 'SLSL1'
        for i, key in enumerate(keys):
            y = 97 - i*(6.1 if orbital else 5.35)
            group, _, amount = key['label'].rpartition(' / ')
            layers.mark(c, layers.key_slug(group or key['label']))
            dest = (19.275-slot_mm/2, y+1.125-slot_mm/2, slot_mm, slot_mm)
            place_form(c,'Symbols',(0,i*slot,slot,slot),dest,len(keys)*slot)
            label(c,28 if orbital else 23,y,group or key['label'],9)
            if amount:
                label(c,70,y,amount,9,BOLD,align='right')
        layers.mark(c, 'index-entries')
        items = ch['labels']
        if ch['plate'] == 'SLSL1':
            items = sorted(items, key=lambda i:i['name'].casefold())
            per_col = (len(items)+1)//2
            for i,item in enumerate(items):
                col,row = divmod(i,per_col)
                x, y = 78+col*60, 97-row*4.12
                right = x+55
                reference = f"{art.LETTERS[item['panel']]} / {item['page']}"
                if length(item['name'],9) + length(reference,9,BOLD) > 53.5:
                    raise ValueError('Sky index entry exceeds column: '+item['name'])
                label(c,x,y,item['name'],9)
                label(c,right,y,reference,9,BOLD,align='right')
        else:
            label(c,159,105.8,'NORAD',9,BOLD)
            label(c,H-17,105.8,'Panel / page',9,BOLD,align='right')
            for i,item in enumerate(items):
                y = 97-i*5.65
                label(c,78,y,item.get('tag',''),9,BOLD)
                label(c,85,y,item['name'],9.5)
                label(c,159,y,item.get('norad',''),9)
                label(c,H-17,y,f"{art.LETTERS[item['panel']]} / {item['page']}",9,BOLD,align='right')
        if ch['starlink']:
            label(c,17,23.4,'The number above each Starlink sunburst is its NORAD catalog ID.',9)
            debris = next(item for item in items if item.get('group')=='objects-debris')
            label(c,17,18.6,f"White Xs mark debris. Callout {debris['tag']} on panel "
                  f"{art.LETTERS[debris['panel']]} (page {debris['page']}) marks {debris['name']}.",9)
        layers.mark(c, 'folio')
        label(c,H-17,17.7,f"Index   /   {n}",9,align='right')
        c.showPage()

        n = self.page('index notes', ch, turned=True)
        self.index_head(ch,'Index   /   Observer notes and sources')
        y = 105
        for section in ch['sections'][1:]:
            is_source = section.get('role') == 'sources'
            layers.mark(c, 'sources' if is_source else 'observer-notes')
            if is_source:
                y = 105
            x = 110 if is_source else 17
            label(c,x,y,'Sources and calculation' if is_source else section['title'],11,BOLD)
            y -= 6
            for text in section['paragraphs']:
                if text.startswith(('AuthaGraph /','https://www.naturalearthdata.com','Map: wine')):
                    continue
                text = text.replace(' Name labels print at 9.6 pt.','')
                text = text.replace('White crosses indicate catalogued debris. Other symbols retain their source-group colors.',
                                    'Light blue triangles mark catalogued objects. White crosses mark debris.')
                text = text.replace('40.6501°, -73.9496° east longitude','40.6501° N, 73.9496° W')
                text = text.replace('The sky wraps at the sheet edges with a 4.35-inch horizontal shift.',
                                    'The panels preserve the wrap of the original observer sky.')
                text = text.replace('1 objects use','1 object uses').replace('1 IDs fell','1 ID fell')
                y = paragraph(c,x,y,82,text,10.5,4.4) - 1.25
            if y < 18:
                raise ValueError(f"Index notes overflow in {ch['year']} {ch['plate']}: {y:.1f} mm")
            y -= 2
        layers.mark(c, 'folio')
        label(c,H-17,15.4,f"Index   /   {n}",9,align='right')
        c.showPage()

    def archive_notes(self):
        c = self.c
        n = self.page('archive notes')
        label(c,17,H-25,'Orbital archive notes',22,BOLD,self.wine)
        y = H-41
        for year in ('1973','2026'):
            layers.mark(c, 'archive-'+year)
            rec = json.loads((ROOT/'assets.static/observation-v5'/f'{year}-08-01'/'archive.json').read_text())
            coverage = rec['coverage']
            label(c,17,y,year,17,BOLD,self.wine)
            y -= 9
            text = (f"{rec['provider']}. The selection retained {coverage['selected_ids']:,} catalogued objects. "
                    f"{coverage['later_elements']:,} used an element dated after the observation." if year=='1973' else
                    f"{rec['provider']}. The selection retained {coverage['selected_ids']:,} catalogued objects. "
                    "One used a later element. One input TLE failed its checksum.")
            y = paragraph(c,17,y,W-34,text) - 3
            source = ('Hugging Face · oxzoid/space-track-tle-history' if year=='1973' else
                      'GitHub · caelo-works/tle-mirror')
            label(c,17,y,source,9,BOLD)
            y -= 15
        paragraph(c,17,y,W-34,'Each observation uses the latest eligible element per NORAD ID from the '
                  'preceding seven days, or the nearest within the following six hours. The archive can '
                  'omit unpublished objects and objects with stale elements.')
        self.footer(n,'Brooklyn  /  Sources')
        c.showPage()

    def back(self):
        c = self.c
        n = self.page('coda')
        label(c,17,H-25,'Coda',23,BOLD,self.wine)
        layers.mark(c, 'references')
        label(c,17,H-39,'Project reference',11,BOLD)
        label(c,17,H-46,WORK_TITLE,14,FACE,self.wine)
        label(c,17,H-53,CODA_URLS['work'],9.5)
        label(c,17,H-65,'Cartofreako',11,BOLD)
        label(c,17,H-71,CODA_URLS['cartofreako'],9.5)
        label(c,17,H-82,'Benjamin De Kosnik',11,BOLD)
        label(c,17,H-88,CODA_URLS['artist'],9.5)
        layers.mark(c, 'edition-notes')
        line(c,17,H-96,W-17,H-96)
        y = H-106
        for heading, text in [
            ('Observations','Both skies use GeoNames’ Brooklyn reference point in the America/New_York '
             'time zone. The contemporary NASA Exoplanet Archive catalogue, dated 10 November 2026, '
             'supplies the same host names at both epochs.'),
            ('Groundstations','The 1973 observation predates Starlink. The August 2026 archive has '
             'no period groundstation inventory. These two observations therefore end with the global orbital map.'),
            ('Cartography','The maps use the AuthaGraph projection. Natural Earth supplies '
             'the land geometry. Panel legends use Atkinson Hyperlegible Next ExtraLight Italic.'),
            ('Source edition','Cartofreako · vjulia · 29 November 2026. The dated archive receipts, '
             'ephemerides and checksums accompany the project’s observation-v5 data.')]:
            label(c,17,y,heading,11,BOLD)
            y = paragraph(c,17,y-5.4,W-34,text,9,4.0) - 2.6
        self.footer(n,f'Brooklyn  /  Coda  /  A5 {EDITION}',size=6)
        c.showPage()

    def compose(self):
        self.front()
        for ch in self.chapters:
            self.opening(ch)
            if len(self.pages)+1 != ch['first']:
                raise ValueError('Map opens on the wrong page')
            for i in range(6):
                self.map_page(ch,i)
            self.index(ch)
        self.back()
        self.c.save()


def assemble(book, ink, dest):
    from pikepdf import Array, Dictionary, Name, ObjectStreamMode, Pdf
    with Pdf.open(book.work/'type.pdf') as pdf:
        forms = {}
        for ch in book.chapters:
            forms[ch['plate'], ch['year']] = (layers.map_form(pdf,ink,ch['art']), ink.form(pdf,ch['key']))
        for n,(page, record) in enumerate(zip(pdf.pages, book.pages, strict=True),1):
            tx,ty = art.trim_origin(n)
            page.obj.TrimBox = Array([tx*mm,ty*mm,(tx+W)*mm,(ty+H)*mm])
            page.obj.BleedBox = Array(page.mediabox)
            kind = record['kind']
            if kind == 'reading guide':
                ex = record['example']
                page.Resources.XObject = Dictionary(GuideMap=forms[ex['plate'],ex['year']][0])
                continue
            if kind not in ('map','index'):
                continue
            pair = forms[record['plate'], record['year']]
            name, form = ('/Map',pair[0]) if kind == 'map' else ('/Symbols',pair[1])
            if '/XObject' not in page.Resources:
                page.Resources.XObject = Dictionary()
            page.Resources.XObject[name] = form
        icc = pdf.make_stream(PROFILE.read_bytes())
        icc.N = 4
        icc.Alternate = Name.DeviceCMYK
        from PIL import ImageCms
        condition = ImageCms.getProfileDescription(str(PROFILE)).strip()
        intent = Dictionary(Type=Name.OutputIntent, S=Name.GTS_PDFX, DestOutputProfile=icc,
                            OutputConditionIdentifier=condition, Info=condition)
        pdf.Root.OutputIntents = Array([pdf.make_indirect(intent)])
        pdf.Root.PageLayout = Name.TwoColumnRight
        info = pdf.docinfo
        info['/Title'] = f'{WORK_TITLE} · Brooklyn, 1973 and 2026 (A5 {EDITION})'
        info['/Author'] = 'Cartofreako'
        info['/Subject'] = 'vjulia / six celestial and orbital plates with individual indexes'
        info['/Creator'] = 'Cartofreako A5 publication builder'
        info['/Producer'] = 'ReportLab, Inkscape and pikepdf'
        # Pin the edition date for repeatable output in both UTC and Brooklyn.
        info['/CreationDate'] = info['/ModDate'] = 'D:20261129120000Z'
        info['/GTS_PDFXVersion'] = 'PDF/X-1:2001'
        info['/GTS_PDFXConformance'] = 'PDF/X-1a:2001'
        info['/Trapped'] = Name('/False')
        pdf.save(dest, force_version='1.3', object_stream_mode=ObjectStreamMode.disable,
                 compress_streams=True, deterministic_id=True)


def build(output):
    from vjulia_a5_check import validate
    records = [SOURCE/p/'manifest.json' for p in ('birth','now')]
    if not all(p.is_file() for p in records):
        subprocess.run(['make','starlink-star-light-v5'],cwd=ROOT,check=True)
    manifests = [json.loads(p.read_text()) for p in records]
    output.parent.mkdir(parents=True,exist_ok=True)
    with lock(output.parent/'.publication-locks',output.name), \
         tempfile.TemporaryDirectory(prefix='.vjulia-a5-',dir=output.parent) as tmp:
        work = Path(tmp)
        if output.exists() and any(output.iterdir()) and not (output/'edition.json').is_file():
            raise ValueError('Destination already contains a different publication: '+str(output))
        stage = work/'edition'
        stage.mkdir()
        register_fonts()
        ink = art.ProcessInk(PROFILE)
        chapters = []
        for plate in TITLES:
            for m in manifests:
                print(f"Preparing {plate} · {m['event']['utc'][:4]}",flush=True)
                if m['alias'] != 'vjulia' or m['plates'][plate]['status'] != 'rendered':
                    raise ValueError('Unexpected observation or incomplete plate')
                ch = art.source_chapter(SOURCE/m['phase'],m,plate,8+10*len(chapters),work)
                ch['starlink_labels'] = place_starlink_ids(ch)
                place_labels(ch)
                chapters.append(ch)
        book = Book(work,chapters,ink)
        book.compose()
        print(f'Placing vector plates and checking the {len(book.pages)}-page interior',flush=True)
        assemble(book,ink,stage/BOOK)
        receipt = dict(title=WORK_TITLE, title_credit=TITLE_CREDIT, coda_urls=CODA_URLS,
                       edition=EDITION, file=BOOK, sha256=digest(stage/BOOK),
                       trim_inches=[5.83,8.27], source_size_inches=[art.WIDTH,art.HEIGHT],
                       panel_origins_mm=art.PANELS, panel_size_mm=[art.PANEL_W,art.PANEL_H],
                       overlap_mm=dict(columns=art.COLUMN_OVERLAP,rows=art.ROW_OVERLAP),
                       bleed_inches=dict(top=.125,bottom=.125,outside=.125,binding=0),
                       locator=dict(corner='bottom-right', reference_edition='v5.6', reference_page=9,
                                    position_box='MediaBox', grid_inset_mm=dict(right=art.BLEED,bottom=art.BLEED),
                                    caption='left', frame=False,
                                    scale=art.LOCATOR_SCALE, lettering=dict(face=PANEL_FACE, weight=200,
                                    size_pt=art.LOCATOR_TYPE_PT, svg_color='#767676', cmyk=list(PANEL_TEXT), halo='white')),
                       debris_linear_scale=art.DEBRIS_SCALE, reading_type_minimum_pt=9,
                       legend_symbols=dict(size_pt=art.KEY_ICON_PT,background='none',
                                          debris=dict(fill='white',stroke='process black',stroke_pt=art.KEY_X_OUTLINE_PT)),
                       catalogued_symbol=dict(shape='triangle',color=art.CATALOGUED_BLUE),
                       starlink_id_type_pt=art.STARLINK_ID_PT,
                       starlink_id_placement=dict(horizontal='center',vertical='above',leaders=False),
                       scale=art.SCALE, pages=book.pages,
                       output_profile_sha256=digest(PROFILE),
                       chapters=[{k:c[k] for k in ('plate','phase','year','first','sources',
                                                   'groups','labels','ids','enlarged_debris','catalogued_triangles',
                                                   'starlink','starlink_labels')} for c in chapters])
        receipt['preflight'] = validate(stage/BOOK,receipt,SOURCE)
        (stage/'edition.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
        print('Exporting full-bleed SVG pages and ZIP',flush=True)
        svg_pages.export_pages(stage,receipt)
        publish_directory(stage,output,'edition.json')
    print(output/BOOK,flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=DEFAULT_OUTPUT)
    parser.add_argument('--izzi',type=Path,default=ROOT.parent/'izzi')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--svg-pages',action='store_true',help='Export pages from the existing edition PDF')
    args = parser.parse_args()
    sys.path.append(str(args.izzi.resolve()/'scripts'))
    output = args.output.resolve()
    if args.check:
        from vjulia_a5_check import validate
        receipt = json.loads((output/'edition.json').read_text())
        pdf = output/Path(receipt['file']).name
        result = validate(pdf,receipt,SOURCE)
        if receipt['edition']=='v5.9' or (output/svg_pages.DIRECTORY).exists():
            result['svg_pages'] = svg_pages.check_bundle(output/svg_pages.DIRECTORY,pdf,receipt)
        print(json.dumps(result,indent=2))
    elif args.svg_pages and (output/'edition.json').is_file():
        with lock(output.parent/'.publication-locks',output.name):
            receipt = json.loads((output/'edition.json').read_text())
            print(svg_pages.export_pages(output,receipt),flush=True)
    else:
        build(output)


if __name__ == '__main__':
    main()
