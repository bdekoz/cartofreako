"""Vector plates, panel coordinates and object names for the Brooklyn A5 edition."""
from collections import Counter
from functools import lru_cache
import importlib
from importlib.util import find_spec
import math
from pathlib import Path
import re
import subprocess
import sys

from lxml import etree as E
from PIL import Image, ImageColor

from dataset import digest

# Prefer the interpreter's lxml and Pillow over optional vendored wheels.
if find_spec('pikepdf') is None:
    sys.path.append(str(Path(__file__).resolve().parents[1] / 'build/setouchi-h3-python'))
import pikepdf as Q

WIDTH, HEIGHT = 44.0, 19.052559
TRIM_W, TRIM_H = 5.83 * 25.4, 8.27 * 25.4
BLEED = .125 * 25.4
SAFE = 13.0
PANEL_W, PANEL_H = TRIM_H, TRIM_W
COLUMN_OVERLAP = 6.0
SCALE = (3 * PANEL_W - 2 * COLUMN_OVERLAP) / (WIDTH * 25.4)
MAP_W, MAP_H = WIDTH * 25.4 * SCALE, HEIGHT * 25.4 * SCALE
ROW_OVERLAP = 2 * PANEL_H - MAP_H
PANELS = [(c * (PANEL_W - COLUMN_OVERLAP), r * (PANEL_H - ROW_OVERLAP))
          for c in range(3) for r in range(2)]
LETTERS = 'ABCDEF'
LOCATOR_SCALE = .75
LOCATOR_TYPE_PT = 5
CELL_W, CELL_H = 7.2 * LOCATOR_SCALE, 5.6 * LOCATOR_SCALE
GRID_X = PANEL_W - 3*CELL_W
PANEL_RED = (0, 1, .9, .12)
DEBRIS_SCALE = 3.0
KEY_ICON_PT = 8.0
KEY_SLOT_PT = 16.0
KEY_X_OUTLINE_PT = .25
STARLINK_ID_PT = 5
WINE, AMBER = '#240413', '#fcc553'
CATALOGUED_BLUE = '#a6dcff'
PRINT_PROFILE = Path('/usr/share/ghostscript/iccprofiles/default_cmyk.icc')
NUMBER = r'[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[Ee][-+]?\d+)?'
COORD = re.compile(NUMBER)
RGB_PAINT = re.compile(rb'(?<!\S)([.\d]+)\s+([.\d]+)\s+([.\d]+)\s+(rg|RG)\b')
GRAY_PAINT = re.compile(rb'(?<!\S)([.\d]+)\s+(g|G)\b')
LEGENDS = importlib.import_module('build-publication-editions')


def trim_origin(page_number):
    """Portrait pages have an outside bleed on the left of even folios."""
    return (BLEED if page_number % 2 == 0 else 0.0), BLEED


def locator_bottom(page_number):
    """Height above trim that puts the grid one bleed inside the visible page, as on page 9."""
    # With the book turned, the portrait right edge is at the reader's bottom.
    return trim_origin(page_number)[0]


def panel_position(panel):
    column, row = divmod(panel, 2)
    return ('Upper', 'Lower')[row] + ' ' + ('left', 'middle', 'right')[column]


def verified_sheet(directory, record):
    for ext in ('pdf', 'svg'):
        item = record[ext]
        if digest(directory / item['file']) != item['sha256']:
            raise ValueError(f"Source digest mismatch: {directory / item['file']}")
    return directory / record['svg']['file']


def points(path):
    if re.search(r'[AaCcHhQqSsTtVvml]', path):
        raise ValueError('Expected an absolute M/L symbol or reference curve')
    values = list(map(float, COORD.findall(path)))
    return list(zip(values[::2], values[1::2], strict=True))


def center(node):
    if node.get('cx') is not None:
        return float(node.get('cx')), float(node.get('cy'))
    xy = points(node.attrib['d'])
    return tuple((min(axis) + max(axis)) / 2 for axis in zip(*xy))


def features(root, plate, science, observer_points=None, observer_debris=None):
    """Use the same scale, inset and cyclic instance as the printed master."""
    sky = plate == 'SLSL1'
    frame_id = {'SLSL1': 'source-cartography', 'SLSL2': 'observer-image-frame',
                'SLSL3': 'st2-image-frame'}[plate]
    frame, = root.xpath('//*[@id=$i]', i=frame_id)
    tx, ty, scale = map(float, COORD.findall(frame.attrib['transform']))
    offset = 0.0
    if not sky:
        copies = sorted(float(COORD.search(n.attrib['transform'])[0])
                        for n in frame.xpath('.//*[local-name()="use"]'))
        if len(copies) != 3 or not math.isclose(copies[2] - copies[1], WIDTH):
            raise ValueError('Unexpected cyclic map layout')
        offset = copies[1]

    def project(x, y):
        if not sky:
            x = (x + offset) % WIDTH
        return [(tx + scale * x) * 25.4 * SCALE, (ty + scale * y) * 25.4 * SCALE]

    labels = []
    if sky:
        objects = {n.get('data-name'): n for n in root.xpath('//*[@data-kind]')}
        hosts = set(science['host_labels'])
        for text in root.xpath('//*[@id="labels"]/*'):
            name = text.text.strip()
            labels.append(dict(name=name, xy=project(*center(objects[name])), host=name in hosts))
        labels.sort(key=lambda item: not item['host'])
        populations = Counter(n.get('data-kind') for n in root.xpath('//*[@data-kind]'))
        if populations != science['counts'] or {it['name'] for it in labels if it['host']} != hosts:
            raise ValueError('Natural-sky population or host names differ from the source manifest')
        return labels, dict(populations), [], []

    nodes = root.xpath('//*[@data-object-kind="locpoint"]')
    ids = sorted(int(n.get('data-norad-id')) for n in nodes)
    if len(set(ids)) != len(ids) or len(ids) != science['plotted']:
        raise ValueError('Orbital population differs from the source manifest')
    samples = {}
    groups = Counter()
    starlink = []
    for node in nodes:
        group = node.attrib['data-display-group']
        groups[group] += 1
        ident = int(node.attrib['data-norad-id'])
        collect_debris = observer_debris is not None and group == 'objects-debris'
        if plate == 'SLSL2' and (observer_points is not None or group == 'starlink' or collect_debris):
            xy = project(*center(node))
            if observer_points is not None:
                observer_points.append(xy)
            if collect_debris:
                observer_debris.append(xy)
            if group == 'starlink':
                starlink.append(dict(norad=str(ident), xy=xy))
        if group not in samples or ident < int(samples[group].attrib['data-norad-id']):
            samples[group] = node
    for i, group in enumerate(sorted(samples), 1):
        node = samples[group]
        labels.append(dict(name=node.attrib['data-name'], norad=node.attrib['data-norad-id'],
                           tag=f'{i:02}', group=group, xy=project(*center(node))))
    if plate == 'SLSL3':
        site, = root.xpath('//*[@id="observer-site"]')
        labels.append(dict(name='Brooklyn', xy=project(*center(site))))
    else:
        for prefix, name, target in [('observer-horizon-segment-', '0° horizon', .23),
                                     ('celestial-equator-segment-', 'Celestial equator', .73)]:
            curve = [project(x, y) for n in root.xpath('//*[starts-with(@id,$p)]', p=prefix)
                     for x, y in points(n.attrib['d'])]
            xy = min(curve, key=lambda p: math.hypot(p[0] - target * MAP_W, p[1] - .42 * MAP_H))
            labels.append(dict(name=name, xy=xy))
    return labels, dict(groups), ids, sorted(starlink,key=lambda obj:int(obj['norad']))


def enlarge_debris_cross(node):
    """Grow both arms and the pen equally about the original intersection."""
    path = node.attrib['d']
    if re.findall(r'[ML]',path) != ['M','L','M','L']:
        raise ValueError('Expected a two-stroke debris X')
    a,b,c,d = points(path)
    cx,cy = (a[0]+b[0])/2,(a[1]+b[1])/2
    if not (math.isclose((c[0]+d[0])/2,cx,abs_tol=1e-8) and
            math.isclose((c[1]+d[1])/2,cy,abs_tol=1e-8)):
        raise ValueError('Debris strokes have different centers')
    node.set('d',' '.join(f'{op} {cx+(x-cx)*DEBRIS_SCALE:.12g} {cy+(y-cy)*DEBRIS_SCALE:.12g}'
                          for op,(x,y) in zip('MLML',(a,b,c,d))))
    style = dict(part.strip().split(':',1) for part in node.attrib['style'].split(';') if ':' in part)
    style['stroke-width'] = f"{float(style['stroke-width'])*DEBRIS_SCALE:.12g}"
    node.set('style',';'.join(f'{k}:{v}' for k,v in style.items()))


def catalogued_triangle(node, key=False):
    """Keep the satellite at the centroid of an upright equilateral triangle."""
    if E.QName(node).localname != 'circle':
        raise ValueError('Expected a circular catalogued-object source symbol')
    x, y = center(node)
    radius = float(node.attrib['r'])
    # The source key normalizes each sample to a fixed box. Fit the new shape
    # inside that same box while allowing a larger, readable mark on the map.
    side = radius * (2.55 if key else 3.3)
    height = math.sqrt(3) * side / 2
    node.tag = f'{{{E.QName(node).namespace}}}path'
    for attribute in ('cx', 'cy', 'r'):
        del node.attrib[attribute]
    node.set('d', f'M {x:.12g} {y-2*height/3:.12g} '
                  f'L {x+side/2:.12g} {y+height/3:.12g} '
                  f'L {x-side/2:.12g} {y+height/3:.12g} Z')
    node.set('style', f'fill:{CATALOGUED_BLUE};stroke:{WINE};'
                      f'stroke-width:{radius*.22:.12g};stroke-linejoin:round')
    if 'data-marker-shape' in node.attrib:
        node.set('data-marker-shape', 'triangle')


@lru_cache(maxsize=512)
def opaque_style(value, ground):
    style = dict(s.strip().split(':', 1) for s in value.split(';') if ':' in s)
    for paint in ('fill', 'stroke'):
        opacity = float(style.pop(paint + '-opacity', '1'))
        if opacity == 0:
            style[paint] = 'none'
        elif opacity != 1 and style.get(paint, 'none') != 'none':
            rgb = ImageColor.getrgb(style[paint].strip())
            background = ImageColor.getrgb(ground)
            mix = [round(a * opacity + b * (1 - opacity)) for a, b in zip(rgb, background)]
            style[paint] = '#%02x%02x%02x' % tuple(mix)
    return ';'.join(f'{k}:{v}' for k, v in style.items())


def geometry_pdf(root, prefix, ground, separate_map=False):
    """Typeset book lettering separately. Keep every visible vector path and clip."""
    for node in root.xpath('//*[local-name()="text" or local-name()="metadata" or '
                           'local-name()="title" or local-name()="desc" or @style="display:none"]'):
        node.getparent().remove(node)
    for node in root.iter():
        if node.get('style'):
            node.set('style', opaque_style(node.attrib['style'], ground))
    if separate_map:
        from vjulia_a5_layers import map_separations
        return {layer: export_geometry(root, prefix.with_name(prefix.name + '-' + layer))
                for layer in map_separations(root)}
    return export_geometry(root, prefix)


def export_geometry(root, prefix):
    source = prefix.with_suffix('.svg')
    root.getroottree().write(str(source), encoding='utf-8', xml_declaration=True)
    dest = prefix.with_suffix('.pdf')
    subprocess.run(['inkscape', str(source), '--export-type=pdf', '--export-area-page',
                    '--export-filename=' + str(dest)], check=True, capture_output=True)
    return dest


def svg_bounds(path, id_prefix):
    result = subprocess.run(['inkscape',str(path),'--query-all'],capture_output=True,text=True,check=True)
    bounds = {}
    for line in result.stdout.splitlines():
        ident, *values = line.split(',')
        if ident.startswith(id_prefix):
            bounds[ident] = tuple(map(float,values))
    return bounds


def symbol_key_pdf(source, keys, prefix):
    """Put the legend's bare symbols in equally sized slots, one SVG unit per print point."""
    root = E.parse(str(source)).getroot()
    rows = root.xpath('./*[starts-with(@id,"key-")]')
    for child in list(root):
        if child not in rows:
            root.remove(child)
    height = len(rows)*KEY_SLOT_PT
    root.set('viewBox', f'0 0 {KEY_SLOT_PT:g} {height:g}')
    root.set('width', f'{KEY_SLOT_PT:g}px')
    root.set('height', f'{height:g}px')
    pale_edges = set()
    for row,key in zip(rows,keys,strict=True):
        label = key['label'].rsplit(' / ',1)[0]
        sample, = row
        if label == 'Catalogued objects':
            catalogued_triangle(sample, key=True)
        elif label == 'Debris':
            # A single silhouette keeps the hairline on the perimeter, including
            # the four inside corners. There is no diagonal seam across the fill.
            half = (KEY_ICON_PT-KEY_X_OUTLINE_PT)/2
            arm = .4*half
            outline = [(0,-arm),(half-arm,-half),(half,-half+arm),(arm,0),
                       (half,half-arm),(half-arm,half),(0,arm),(-half+arm,half),
                       (-half,half-arm),(-arm,0),(-half,-half+arm),(-half+arm,-half)]
            sample.set('d', 'M '+' L '.join(f'{x:g} {y:g}' for x,y in outline)+' Z')
            sample.set('style',f'fill:#ffffff;stroke:#000000;stroke-width:{KEY_X_OUTLINE_PT};stroke-linejoin:round')
            row.set('transform',f'translate({KEY_SLOT_PT/2:g} {KEY_SLOT_PT/2:g})')
        style = opaque_style(sample.attrib['style'], AMBER)
        sample.set('style', style)
        if E.QName(sample).localname == 'circle':
            paint = dict(item.split(':',1) for item in style.split(';'))
            edge = paint['fill'] if paint['stroke']=='none' else paint['stroke']
            if min(ImageColor.getrgb(edge)) >= 235:
                pale_edges.add(row.attrib['id'])

    # Query visual bounds after resolving transparent paint. This includes the
    # original ring widths and triangle joins, which vary between source symbols.
    measure = prefix.with_name(prefix.name+'-bounds.svg')
    root.getroottree().write(str(measure),encoding='utf-8')
    bounds = svg_bounds(measure, 'key-')
    for i,row in enumerate(rows):
        x,y,w,h = bounds[row.attrib['id']]
        scale = KEY_ICON_PT / max(w,h)
        cx, cy = KEY_SLOT_PT/2, (i+.5)*KEY_SLOT_PT
        row.set('transform',f'translate({cx:g} {cy:g}) '
                f'scale({scale:.12g}) translate({-x-w/2:.12g} {-y-h/2:.12g}) {row.attrib["transform"]}')
        if row.attrib['id'] in pale_edges:
            # Make a white rim or nearly white disc visible on bare paper
            # without changing its ink or its final eight-point diameter.
            rim = E.Element(f'{{{E.QName(root).namespace}}}circle',cx=str(cx),cy=str(cy),
                            r=str((KEY_ICON_PT-.25)/2),fill='none',stroke='#767676')
            rim.set('stroke-width','.25')
            row.addnext(rim)
    root.set('width', f'{KEY_SLOT_PT:g}pt')
    root.set('height', f'{height:g}pt')
    return export_geometry(root, prefix)


class ProcessInk:
    def __init__(self, profile):
        from izzi_publication import limited_cmyk
        self.convert = limited_cmyk
        self.profile = profile

    @lru_cache(maxsize=512)
    def color(self, rgb):
        if rgb[0] == rgb[1] == rgb[2]:
            return (0, 0, 0, round(1 - rgb[0] / 255, 5))
        image, _ = self.convert(Image.new('RGB', (1, 1), rgb), self.profile, 240)
        return tuple(round(v / 255, 5) for v in image.getpixel((0, 0)))

    def rgb_command(self, match):
        rgb = tuple(round(float(v) * 255) for v in match.groups()[:3])
        color = ' '.join(f'{v:.5f}' for v in self.color(rgb)).encode()
        return color + (b' k' if match[4] == b'rg' else b' K')

    def form(self, destination, filename):
        with Q.open(filename) as source:
            form = destination.copy_foreign(source.pages[0].as_form_xobject())
        seen = set()

        def convert(obj):
            if obj.objgen in seen:
                return
            seen.add(obj.objgen)
            resources = obj.Resources
            if obj.get('/Group') is not None:
                del obj['/Group']
            if '/Font' in resources or '/Pattern' in resources or '/Shading' in resources:
                raise ValueError(f'Unexpected paint or native lettering in {filename}')
            raw = obj.read_bytes()
            for name, state in resources.get('/ExtGState', {}).items():
                if (set(state.keys()) - {'/ca', '/CA', '/Type', '/BM', '/SMask'} or
                        str(state.get('/BM', '/Normal')) != '/Normal' or
                        str(state.get('/SMask', '/None')) != '/None' or
                        any(float(state.get(k, 1)) != 1 for k in ('/ca', '/CA'))):
                    raise ValueError(f'Unflattened transparency in {filename}')
                raw = re.sub(re.escape(name.encode()) + rb'\s+gs\b', b'', raw)
            if '/ExtGState' in resources:
                del resources['/ExtGState']
            # These are text-free Cairo geometry streams with no embedded images.
            raw = RGB_PAINT.sub(self.rgb_command, raw)
            raw = GRAY_PAINT.sub(lambda m: b'0 0 0 ' + f'{1-float(m[1]):.5f}'.encode() +
                                 (b' k' if m[2] == b'g' else b' K'), raw)
            obj.write(raw)
            for _, child in resources.get('/XObject', {}).items():
                if child.Subtype != Q.Name.Form:
                    raise ValueError(f'Expected vector geometry in {filename}')
                convert(child)
        convert(form)
        return form


def source_chapter(directory, manifest, plate, first, work):
    record = manifest['plates'][plate]
    map_svg = verified_sheet(directory, record['sheets']['map'])
    key_svg = verified_sheet(directory, record['sheets']['legend'])
    root = E.parse(str(map_svg)).getroot()
    if list(map(float, root.attrib['viewBox'].split())) != [0, 0, WIDTH, HEIGHT]:
        raise ValueError('Unexpected master extent')
    observer_debris = []
    labels, groups, ids, starlink = features(root, plate, record['science'], observer_debris=observer_debris)
    catalogued = root.xpath('//*[@data-object-kind="locpoint" and @data-display-group="objects-catalogued"]')
    if len(catalogued) != groups.get('objects-catalogued', 0):
        raise ValueError('Catalogued-object symbols differ from the population')
    for marker in catalogued:
        catalogued_triangle(marker)
    debris = root.xpath('//*[@data-object-kind="locpoint" and @data-display-group="objects-debris" '
                        'and @data-marker-shape="x"]')
    cross_paths = Counter(n.attrib['d'] for n in debris)
    halos = []
    for node in root.xpath('//*[@id="msp-debris-contrast"]/*[local-name()="path"]'):
        if node.attrib['d'] in cross_paths:
            halos.append(node)
        else:
            # The upstream presentation also copied its legend sample into this
            # group. Only actual plotted debris belongs on a cartographic plate.
            node.getparent().remove(node)
    if (len(debris) != groups.get('objects-debris',0) or
            Counter(n.attrib['d'] for n in halos) != cross_paths):
        raise ValueError('Debris X marks and their contrast strokes differ from the population')
    for marker in debris + halos:
        enlarge_debris_cross(marker)
    slug = manifest['phase'] + '-' + plate.lower()
    art = geometry_pdf(root, work / (slug + '-map'), WINE, separate_map=True)
    _, _, sections, _ = LEGENDS.legend_content(key_svg, 'key')
    key = symbol_key_pdf(key_svg, sections[0]['keys'], work / (slug + '-key'))
    return dict(plate=plate, phase=manifest['phase'], year=manifest['event']['utc'][:4],
                event=manifest['event'], science=record['science'], first=first, labels=labels,
                groups=groups, ids=ids, starlink=starlink, observer_debris=observer_debris,
                enlarged_debris=len(debris),
                catalogued_triangles=len(catalogued),
                art=art, key=key, sections=sections,
                sources={k: {fmt: v[fmt]['sha256'] for fmt in ('pdf','svg')}
                         for k, v in record['sheets'].items()})
