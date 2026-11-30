"""Carry the source legend categories into the print forms and editable SVGs."""
from collections import defaultdict
import re
import subprocess

from lxml import etree as E

from vjulia_a5_art import Q


INKSCAPE = 'http://www.inkscape.org/namespaces/inkscape'
SVG = '{http://www.w3.org/2000/svg}'
MODE = '{'+INKSCAPE+'}groupmode'
LABEL = '{'+INKSCAPE+'}label'
GEOMETRY = {'path', 'rect', 'circle', 'line', 'ellipse', 'polygon', 'polyline'}
NAMES = {
    'background':'Background', 'locator':'A–F locator and panel captions',
    'map-labels':'Map names and callouts', 'starlink-ids':'Starlink NORAD IDs',
    'objects-catalogued':'Catalogued objects', 'objects-debris':'Debris',
    'objects-rocket-body':'Rocket bodies', 'objects-human-presence':'Human presence',
    'objects-science':'Science', 'oneweb':'OneWeb', 'glonass':'GLONASS', 'gps':'GPS',
    'sky-exoplanet-host':'Exoplanet hosts', 'sky-star':'Stars',
    'sky-x-ray-transient':'X-ray transients', 'sky-x-ray-binary':'X-ray binaries',
    'terrestrial-land':'Land and Antarctic inset', 'terrestrial-reference':'Graticule',
    'reference-site':'Brooklyn reference site', 'observer-horizon':'Observer horizon',
    'folio':'Page footer', 'map-title':'Map title', 'observation-date':'Observation date',
    'guide-text':'Reading guide', 'guide-dividers':'Panel dividers',
}


def layer_name(key):
    if key.startswith('key-'):
        return 'Key · ' + layer_name(key[4:])
    return NAMES.get(key, key.removeprefix('sky-').replace('-', ' ').capitalize())


def key_slug(label):
    return 'key-' + re.sub(r'[^a-z0-9]+', '-', label.lower()).strip('-')


def mark(canvas, key):
    # A standard PDF marked-content point has no effect on the printed page.
    canvas.addLiteral('/CF-' + key + ' MP')


def map_separations(root):
    """Yield each category with its own geometry and the master's original clip/use structure."""
    kinds = {node.get('id'):node.get('data-kind') for node in root.xpath('//*[@data-kind]')}
    parts = defaultdict(list)

    def collect(node):
        tag = E.QName(node).localname
        ident = node.get('id', '')
        if tag == 'clipPath':
            return
        layer = node.get('data-display-group') or ''
        if node.get('data-kind'):
            layer = 'sky-' + node.get('data-kind')
        elif ident.startswith('stationary-rays-'):
            layer = 'sky-' + kinds[ident.removeprefix('stationary-rays-')]
        elif '-true-angular-size-' in ident or '-uncertainty-segment-' in ident:
            parent = re.split(r'-true-angular-size-|-uncertainty-segment-', ident)[0]
            layer = 'sky-' + kinds[parent]
        elif ident in ('sheet-paper', 'astronomy-background'):
            layer = 'background'
        elif ident == 'msp-debris-contrast':
            layer = 'objects-debris'
        elif ident in ('terrestrial-land', 'antarctica-consolidated-inset'):
            layer = 'terrestrial-land'
        elif ident in ('terrestrial-reference', 'representative-ground-tracks', 'reference-site'):
            layer = ident
        elif ident.startswith(('celestial-equator-', 'galactic-equator-', 'ecliptic-', 'observer-horizon-')):
            layer = ident.split('-segment-')[0]
        if layer:
            if tag in GEOMETRY or any(E.QName(child).localname in GEOMETRY for child in node.iterdescendants()):
                parts[layer].append(node)
            return
        if tag in GEOMETRY:
            raise ValueError(f'No legend category for {tag} {ident}')
        for child in node:
            if isinstance(child.tag, str):
                collect(child)

    collect(root)
    # Leave projection transforms, the three cyclic copies, and clip definitions
    # in place. Only paint nodes are exchanged, at their original sibling slots.
    slots = {}
    for key,nodes in parts.items():
        slots[key] = []
        for node in nodes:
            placeholder = E.Comment('layer')
            parent = node.getparent()
            parent.replace(node, placeholder)
            slots[key].append((parent,placeholder,node))
    for key,entries in slots.items():
        for parent,placeholder,node in entries:
            parent.replace(placeholder,node)
        yield key
        for parent,placeholder,node in entries:
            parent.replace(node,placeholder)


def map_form(pdf, ink, paths):
    """A printable vector form whose named children retain the legend's paint order."""
    resources = Q.Dictionary()
    commands = []
    for key,path in paths.items():
        name = '/CF-' + key
        child = ink.form(pdf, path)
        resources[name] = child
        commands.append(name + ' Do')
    form = pdf.make_stream(('\n'.join(commands)+'\n').encode())
    form.Type = Q.Name.XObject
    form.Subtype = Q.Name.Form
    form.BBox = child.BBox
    form.Resources = Q.Dictionary(XObject=resources)
    return form


def plate_layers(master):
    return re.findall(rb'/CF-([a-z0-9-]+) Do', master.read_bytes())


def separation_pdf(source, page, path):
    """Write one transparent page per layer, using the print PDF's own resources."""
    with Q.Pdf.new() as pdf:
        pdf.Root.OutputIntents = Q.Array([pdf.copy_foreign(intent) for intent in source.Root.OutputIntents])
        pdf.pages.append(page)
        base = pdf.pages[0]
        base.contents_coalesce()
        content = re.split(rb'^/CF-([a-z0-9-]+) MP[ \t]*$', base.Contents.read_bytes(), flags=re.M)
        if len(content) == 1:
            raise ValueError('No publication layers in this PDF page')
        setup = content[0]
        sections = defaultdict(list)
        sections['background'] = []
        forms = {}
        for raw,draw in zip(content[1::2], content[2::2], strict=True):
            if not draw.strip():
                continue
            key = raw.decode()
            if key == 'map':
                name = '/GuideMap' if b'/GuideMap Do' in draw else '/Map'
                if (name+' Do').encode() not in draw:
                    raise ValueError('Expected map placement in a map section')
                master = base.Resources.XObject[name]
                for layer in plate_layers(master):
                    key = layer.decode()
                    forms[key] = (name, master.Resources.XObject['/CF-'+key])
                    sections[key].append(draw)
            else:
                sections[key].append(draw)
        if 'locator' in sections:
            sections['locator'] = sections.pop('locator')
        width,height = map(float,base.mediabox[2:])
        for key,draw in sections.items():
            cut = pdf.add_blank_page(page_size=(width,height))
            cut.Resources = Q.Dictionary(base.Resources)
            if key in forms:
                name,form = forms[key]
                cut.Resources.XObject = Q.Dictionary({name:form})
            cut.Contents = pdf.make_stream(setup+b'\n'+b'\n'.join(draw))
        del pdf.pages[0]
        pdf.save(path)
    return list(sections)


def prefix_ids(root, prefix):
    """A glyph or clip generated for one separation may share an ID with another."""
    for node in root.iter():
        for name,value in tuple(node.attrib.items()):
            if name == 'id':
                node.set(name,prefix+value)
            elif name.endswith('href') and value.startswith('#'):
                node.set(name,'#'+prefix+value[1:])
            elif 'url(#' in value:
                node.set(name,value.replace('url(#','url(#'+prefix))


def svg_page(source, page, scratch):
    intermediate = scratch/'layers.pdf'
    keys = separation_pdf(source, page, intermediate)
    width,height = map(float,page.mediabox[2:])
    root = E.Element(SVG+'svg', nsmap={None:SVG[1:-1], 'inkscape':INKSCAPE,
                     'xlink':'http://www.w3.org/1999/xlink'}, width=f'{width:g}pt',
                     height=f'{height:g}pt', viewBox=f'0 0 {width:g} {height:g}')
    defs = E.SubElement(root, SVG+'defs')
    names = []
    for number,key in enumerate(keys,1):
        part = scratch/'layer.svg'
        subprocess.run(['pdftocairo','-svg','-origpagesizes','-noshrink','-nocenter','-nocrop',
                        '-f',str(number),'-l',str(number),str(intermediate),str(part)],check=True)
        piece = E.parse(str(part)).getroot()
        prefix_ids(piece,key+'-')
        local_defs = piece.find(SVG+'defs')
        if local_defs is not None:
            defs.extend(list(local_defs))
            piece.remove(local_defs)
        if not len(piece) and key != 'background':
            continue
        group = E.SubElement(root, SVG+'g', id='layer-'+key, attrib={MODE:'layer',LABEL:layer_name(key)})
        if key == 'background':
            E.SubElement(group,SVG+'rect',id='paper',width='100%',height='100%',fill='#ffffff')
        if key == 'locator':
            # The print face is single-ink gray. Use the exact Izzi sRGB swatch
            # on the corresponding filled glyphs in the screen edition.
            for run in piece.iter(SVG+'g'):
                if run.find(SVG+'use') is not None:
                    run.set('fill','#767676')
        elif key == 'key-debris':
            for path in piece.iter(SVG+'path'):
                if path.get('fill')=='rgb(100%, 100%, 100%)' and path.get('stroke-width')=='0.25':
                    path.set('fill','#ffffff')
                    path.set('stroke','#000000')
        group.extend(list(piece))
        names.append(key)
    return root, names
