"""Audit a completed v5 delivery against its input bundles and plate geometry."""
import csv
from datetime import date
import re
import subprocess
from PIL import Image

from dataset import ROOT, digest
from observation import read, registered, verify_bundle
import starlink_star_light as S


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_sheet(folder, files, label, event, plate):
    require(set(files) == {'svg', 'png', 'pdf'}, f'{plate} {label}: missing export')
    for item in files.values():
        require(digest(folder/item['file']) == item['sha256'], 'sheet checksum mismatch: '+item['file'])
    with Image.open(folder/files['png']['file']) as im:
        im.verify()
    root = S.read_svg(folder/files['svg']['file'])
    require(root.get('data-event-utc') == event['utc'] and root.get('data-event-local') == event['local']
            and root.get('data-reference-site') == event['place'], 'sheet observation mismatch')
    ids = root.xpath('//@id')
    require(len(ids) == len(set(ids)), 'duplicate SVG IDs in ' + str(folder/files['svg']['file']))
    expected = (S.WIDTH,S.HEIGHT) if label == 'map' else (420/25.4,297/25.4)
    size = tuple(map(float, root.get('viewBox').split()[2:]))
    require(all(abs(a-b)<1e-6 for a,b in zip(size, expected)), 'incorrect SVG dimensions')
    info = subprocess.check_output(['pdfinfo',folder/files['pdf']['file']], text=True)
    page = re.search(r'Page size:\s+([\d.]+) x ([\d.]+) pts',info)
    require(page and re.search(r'Pages:\s+1\b',info)
            and all(abs(float(a)-b*72)<.12 for a,b in zip(page.groups(),expected)), 'incorrect PDF dimensions')
    text = ' '.join(root.xpath('//*[local-name()="text"]/text()'))
    require(event['place'] in text and event['utc'] in text and event['local'] in text, 'missing printed event caption')
    if label == 'legend' or plate == 'SLSL1':
        boxes = S.query_boxes(folder/files['svg']['file'], S.font_environment())
        targets = [root.get('id'), 'observer-notes'] if label == 'legend' else (
            root.xpath('//*[@data-kind or starts-with(@id,"stationary-rays-") or starts-with(@id,"slsl-sky-label-")]/@id')
            + ['celestial-reference', 'observation-caption'])
        inset = 0 if label == 'legend' else .125*96
        for ident in targets:
            x,y,w,h = boxes[ident]
            require(min(x,y,size[0]*96-x-w,size[1]*96-y-h) >= inset-.11,
                    f'ink outside the requested inset in {folder}/{plate} {label}: {ident}')
    return root


def check(output):
    index = read(output/'manifest.json')
    require(digest(output/'index.html') == index['index_sha256'], 'gallery checksum mismatch')
    for name,expected in index['render_inputs'].items():
        require(digest(ROOT/name) == expected, 'render input differs from the edition: '+name)
    manifests = {item['manifest']:item['sha256'] for item in index['observations']}
    require(len(manifests) == len(index['observations']) == 8, 'incomplete observation index')
    maps = 0
    all_hosts = None
    for alias, phase, event in registered():
        folder = output/alias/phase
        path = folder/'manifest.json'
        require(digest(path) == manifests[str(path.relative_to(output))], 'observation manifest checksum mismatch')
        manifest = read(path)
        bundle = folder/'inputs'
        require(manifest['event'] == event == read(bundle/'event.json'), 'incorrect civil observation')
        require(digest(bundle/'sources.json') == manifest['sources_sha256'], 'bundle manifest checksum mismatch')
        sources = verify_bundle(bundle)
        require(sources['sky']['status'] == 'available' and
                (sources['orbit']['status'] == 'available' or (alias,phase)==('vabigail','now')),
                'a required dated sky or orbital source is missing')
        ground = sources['groundstations']
        if phase == 'birth':
            require(ground.get('reason') == 'predates Starlink', 'incorrect birth groundstation decision')
        if (alias,phase) == ('vkristen','now'):
            require(ground['status'] == 'available', 'missing dated Cupertino groundstation inventory')
        if ground['status'] == 'available':
            age = date.fromisoformat(event['utc'][:10]) - date.fromisoformat(ground['catalog_date'])
            require(0 <= age.days <= 7, 'out-of-period groundstation inventory')
        require(set(manifest['plates']) == set(S.STEMS), 'four plate decisions required')
        plotted = {}
        archived_sources = None
        if 'coverage' in sources['orbit'] and sources['orbit']['status'] == 'available':
            with (bundle/'orbit/selected.csv').open() as stream:
                archived_sources = {row['NORAD_CAT_ID']:row['ELEMENT_SOURCE'] for row in csv.DictReader(stream)}
            require(len(archived_sources) == sources['orbit']['coverage']['selected_ids'], 'selected NORAD count differs')
        for plate, kind in zip(S.STEMS, ('sky','orbit','orbit','groundstations')):
            result = manifest['plates'][plate]
            if sources[kind]['status'] != 'available':
                require(result == {k:sources[kind][k] for k in ('status','reason')}, 'incorrect missing-plate reason')
                require(not list(folder.glob(plate.lower()+'-*')), 'unexpected sheets for omitted '+plate)
                continue
            require(set(result['sheets']) == {'map','legend'}, 'map requires one legend')
            verify_sheet(folder, result['sheets']['legend'], 'legend', event, plate)
            root = verify_sheet(folder, result['sheets']['map'], 'map', event, plate)
            science = result['science']
            if plate == 'SLSL1':
                hosts = sorted(root.xpath('//*[@data-kind="exoplanet-host"]/@data-name'))
                labels = [v.strip() for v in root.xpath('//*[@id="labels"]/*/text()') if v.strip() in hosts]
                with (bundle/'sky/nasa-exoplanet-nearby.csv').open() as stream:
                    catalog_hosts = {r['hostname']+' system' for r in csv.DictReader(stream)}
                require(set(hosts) == catalog_hosts and len(hosts) == len(catalog_hosts) == 199 and len(labels) == 8,
                        'contemporary host selection changed')
                require((all_hosts or (hosts,labels)) == (hosts,labels), 'host identities or printed labels differ')
                require((hosts,labels) == (science['hosts'],science['host_labels']), 'host manifest differs from map')
                all_hosts = hosts,labels
                require(len(root.xpath('//*[@data-physical-font-size-pt="9.6"]')) > 0,
                        'missing 9.6 pt all-sky labels')
                frame = result['framing']
                x,y,w,h = frame['source_bounds']
                scale, (dx,dy) = frame['scale'],frame['translation']
                require(min(dx+x*scale,dy+y*scale,S.WIDTH-dx-(x+w)*scale,S.HEIGHT-dy-(y+h)*scale) >= .125-1e-6,
                        'sky ink violates the 0.125-inch inset')
            elif plate in ('SLSL2','SLSL3'):
                marks = root.xpath('//*[@data-object-kind="locpoint"]')
                ids = {n.get('data-norad-id') for n in marks}
                require(len(ids) == len(marks) == science['plotted'], 'duplicate or missing orbital markers')
                if archived_sources is not None:
                    require(all(n.get('data-source') == archived_sources.get(n.get('data-norad-id')) for n in marks),
                            'an orbital marker cites the wrong element source')
                require(len(root.xpath('//*[@data-failed-norad-id]')) == len(science['failures']), 'unreported failure')
                if plate == 'SLSL2':
                    require(root.xpath('//*[starts-with(@id,"observer-horizon-segment-")]') and
                            abs(result['framing']['cyclic_shift_source_inches']*result['framing']['scale']-4.35)<1e-5,
                            'observer horizon or cyclic framing differs')
                    require(all(float(n.get('data-observer-elevation-deg'))>=-1e-6 for n in marks), 'below-horizon object')
                else:
                    site, = root.xpath('//*[@id="observer-site"]')
                    require(site.get('data-name') == event['place'], 'global reference marker differs from observer')
                plotted[plate] = ids
            else:
                require(science['source_records'] == 780 and len(set(root.xpath('//*[@data-capability]/@data-capability'))) == 9,
                        'groundstation coverage or capabilities differ')
            maps += 1
        if plotted:
            require(set(plotted)=={'SLSL2','SLSL3'} and plotted['SLSL2'] <= plotted['SLSL3'], 'local/global populations disagree')
        require(len(list(folder.glob('slsl*-*.svg'))) == 2*sum('sheets' in r for r in manifest['plates'].values()),
                'unexpected sheets in '+str(folder))
    print(f'Verified {maps} maps and {maps} legends across eight observations.', flush=True)
