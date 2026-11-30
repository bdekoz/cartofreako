"""Export the approved Brooklyn PDF as self-contained, full-bleed SVG pages."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from lxml import etree as E

from dataset import digest
from observation import publish_directory
from vjulia_a5_art import Q, svg_bounds
import vjulia_a5_layers as layers


SVG = '{http://www.w3.org/2000/svg}'
HREF = '{http://www.w3.org/1999/xlink}href'
DIRECTORY = 'svg-pages'


def coda_links(root, pdf, number, urls):
    """Make the three printed URLs clickable at their exact PDF word bounds."""
    bbox = subprocess.check_output(['pdftotext','-f',str(number),'-l',str(number),'-bbox',str(pdf),'-'])
    words = {w.text:w for w in E.fromstring(bbox).iter('{*}word') if w.text in urls.values()}
    for url in urls.values():
        word = words[url]
        x,y,x2,y2 = (float(word.get(k)) for k in ('xMin','yMin','xMax','yMax'))
        anchor = E.SubElement(root,SVG+'a',{HREF:url,'aria-label':url})
        E.SubElement(anchor,SVG+'rect',x=str(x),y=str(y),width=f'{x2-x:.6f}',height=f'{y2-y:.6f}',
                     fill='none',attrib={'pointer-events':'all'})


def check_page(path, media, urls):
    root = E.parse(str(path)).getroot()
    width,height = media[2]-media[0],media[3]-media[1]
    view = tuple(map(float,root.get('viewBox').split()))
    if (root.tag!=SVG+'svg' or view!=(0,0,width,height) or root.get('width')!=f'{width:g}pt'
            or root.get('height')!=f'{height:g}pt'):
        raise ValueError(f'Full PDF media size differs in {path.name}')
    paper = root.find(f'.//{SVG}rect[@id="paper"]')
    if (paper is None or (paper.get('width'),paper.get('height'),paper.get('fill'))!=('100%','100%','#ffffff')
            or root.find('.//'+SVG+'path') is None or
            root.xpath('//*[local-name()="image" or local-name()="foreignObject" or local-name()="text"]')):
        raise ValueError(f'Expected paper and outlined vector artwork in {path.name}')
    identifiers = root.xpath('//@id')
    ids = set(identifiers)
    if len(ids)!=len(identifiers):
        raise ValueError(f'Duplicate glyph, clip or layer IDs in {path.name}')
    for node in root.findall('.//'+SVG+'use'):
        ref = node.get(HREF,'')
        if not ref.startswith('#') or ref[1:] not in ids:
            raise ValueError(f'Missing local artwork {ref} in {path.name}')
    for clip in root.xpath('//@clip-path'):
        if not clip.startswith('url(#') or not clip.endswith(')') or clip[5:-1] not in ids:
            raise ValueError(f'Missing clip {clip} in {path.name}')
    if {link.get(HREF) for link in root.iter(SVG+'a')}!=set(urls):
        raise ValueError(f'Link destinations differ in {path.name}')
    return root


def check_key_ink(root):
    """Measure the visible icon in each real SVG layer, independently of its label."""
    proof = deepcopy(root)
    keys = []
    for node in list(proof):
        if node.tag==SVG+'defs':
            continue
        ident = node.get('id','')
        if not ident.startswith('layer-key-'):
            proof.remove(node)
            continue
        keys.append(ident)
        for use in list(node.iter(SVG+'use')):
            use.getparent().remove(use)
        if ident=='layer-key-debris':
            x = node.xpath('.//*[@fill="#ffffff" and @stroke="#000000" and @stroke-width="0.25"]')
            if len(x)!=1 or x[0].get('d','').count('L')!=11 or 'Z' not in x[0].get('d',''):
                raise ValueError('Incorrect filled and outlined debris icon in SVG')
    _,_,width,height = root.get('viewBox').split()
    proof.set('width',width+'px')
    proof.set('height',height+'px')
    with tempfile.TemporaryDirectory(prefix='vjulia-key-check-') as temp:
        path = Path(temp)/'key.svg'
        proof.getroottree().write(str(path),encoding='utf-8')
        boxes = svg_bounds(path,'layer-key-')
    if not keys or set(boxes)!=set(keys) or any(abs(max(w,h)-8)>.035 for _,_,w,h in boxes.values()):
        raise ValueError(f'Expected eight-point legend symbols on bare paper, found {boxes}')


def check_bundle(folder, pdf, receipt):
    manifest = json.loads((folder/'manifest.json').read_text())
    archive = folder/(pdf.stem+'-svg-pages.zip')
    source_hash = digest(pdf)
    if (source_hash!=receipt['sha256'] or manifest['pdf_sha256']!=source_hash or
            manifest['pdf']!=pdf.name or manifest['archive']!=archive.name or
            manifest['archive_sha256']!=digest(archive)):
        raise ValueError('SVG bundle does not match the PDF or its archive')
    with Q.open(pdf) as source, ZipFile(archive) as packed:
        names = [f'page-{n:02d}.svg' for n in range(1,len(source.pages)+1)]
        if (len(names)!=len(receipt['pages']) or packed.namelist()!=names or
                [r['file'] for r in manifest['pages']]!=names or sorted(p.name for p in folder.glob('*.svg'))!=names):
            raise ValueError('Expected one numbered SVG and ZIP member per PDF page')
        for page,name,record,kind in zip(source.pages,names,manifest['pages'],receipt['pages'],strict=True):
            path = folder/name
            if digest(path)!=record['sha256'] or hashlib.sha256(packed.read(name)).hexdigest()!=record['sha256']:
                raise ValueError(f'Loose and archived SVG differ for {name}')
            media = tuple(map(float,page.mediabox))
            if list(map(float,page.trimbox))!=record['pdf_trim_box_pt']:
                raise ValueError(f'PDF trim box differs for {name}')
            urls = receipt.get('coda_urls',{}).values() if kind['kind']=='coda' else ()
            root = check_page(path,media,urls)
            if receipt['edition']=='v5.9':
                groups = root.findall(SVG+'g')
                actual = [g.get('id','').removeprefix('layer-') for g in groups]
                if (actual!=record['layers'] or not actual or actual[0]!='background' or
                    len(actual)!=len(set(actual)) or any(g.get(layers.MODE)!='layer' or
                    g.get(layers.LABEL)!=layers.layer_name(key) for g,key in zip(groups,actual)) or
                    any(e.tag not in {SVG+t for t in ('title','desc','defs','g')} for e in root)):
                    raise ValueError(f'Incorrect SVG layers on {name}')
                if kind['kind'] in ('map','reading guide'):
                    if 'locator' not in actual or not any(key.startswith('sky-') or key=='objects-debris' for key in actual):
                        raise ValueError(f'Missing map or locator layers on {name}')
                    locator = groups[actual.index('locator')]
                    expected_runs = 8 if kind['kind']=='map' else 24
                    if len(locator.xpath('.//*[@fill="#767676"]'))!=expected_runs:
                        raise ValueError(f'Incorrect number of WCAG gray locator labels in {name}')
                    if kind['kind']=='map':
                        categories = {key.decode() for key in layers.plate_layers(page.Resources.XObject['/Map'])}
                        if set(actual) - categories - {'starlink-ids','map-labels','locator'}:
                            raise ValueError(f'Unrecognized map legend category on {name}')
                elif kind['kind']=='index' and 'legend_symbols' in receipt:
                    check_key_ink(root)
    return dict(pages=len(names),archive=archive.name,pdf_sha256=source_hash)


def export_pages(edition, receipt):
    pdf = edition/Path(receipt['file']).name
    if digest(pdf)!=receipt['sha256']:
        raise ValueError('Source PDF differs from its approved edition receipt')
    text = subprocess.check_output(['pdftotext','-raw',str(pdf),'-'],text=True).split('\f')
    if not text or text.pop().strip():
        raise ValueError('Incomplete PDF text extraction')
    with tempfile.TemporaryDirectory(prefix='.svg-export-',dir=edition) as tmp:
        stage = Path(tmp)/DIRECTORY
        stage.mkdir()
        pages = []
        archive = stage/(pdf.stem+'-svg-pages.zip')
        with Q.open(pdf) as source, ZipFile(archive,'w',compression=ZIP_DEFLATED) as packed:
            for n,(page,kind,content) in enumerate(zip(source.pages,receipt['pages'],text,strict=True),1):
                path = stage/f'page-{n:02d}.svg'
                # Disabling centering and shrinking retains the fractional A5 dimensions
                # and keeps the outermost map ink registered to the actual media edges.
                if receipt['edition']=='v5.9':
                    root, names = layers.svg_page(source,page,Path(tmp))
                    tree = root.getroottree()
                else:
                    subprocess.run(['pdftocairo','-svg','-origpagesizes','-noshrink','-nocenter','-nocrop',
                                    '-f',str(n),'-l',str(n),str(pdf),str(path)],check=True)
                    tree = E.parse(str(path))
                    root = tree.getroot()
                title = E.Element(SVG+'title')
                title.text = f"{receipt['title']} · Page {n} · {kind['kind']}"
                desc = E.Element(SVG+'desc')
                desc.text = ' '.join(content.split())
                root.insert(0,title)
                root.insert(1,desc)
                if receipt['edition']!='v5.9':
                    root.insert(2,E.Element(SVG+'rect',id='paper',width='100%',height='100%',fill='#ffffff'))
                if kind['kind']=='coda':
                    parent = root.find(f'{SVG}g[@id="layer-references"]') if receipt['edition']=='v5.9' else root
                    coda_links(parent,pdf,n,receipt['coda_urls'])
                tree.write(str(path),encoding='UTF-8',xml_declaration=True)
                entry = ZipInfo(path.name)
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                packed.writestr(entry,path.read_bytes(),compress_type=ZIP_DEFLATED)
                pages.append(dict(page=n,file=path.name,sha256=digest(path),
                                  pdf_trim_box_pt=list(map(float,page.trimbox))))
                if receipt['edition']=='v5.9':
                    pages[-1]['layers'] = names
        manifest = dict(pdf=pdf.name,pdf_sha256=receipt['sha256'],archive=archive.name,
                        archive_sha256=digest(archive),pages=pages)
        (stage/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
        check_bundle(stage,pdf,receipt)
        publish_directory(stage,edition/DIRECTORY,'manifest.json')
    return edition/DIRECTORY/archive.name
