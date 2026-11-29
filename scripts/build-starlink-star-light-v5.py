#!/usr/bin/env python3
"""Build and verify paired World plates from pinned civil observations."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from html import escape
import importlib
import math
import multiprocessing
from pathlib import Path
import subprocess
import tempfile

from cartofreako_style import Projection, STYLE
from dataset import ROOT, atomic_json, digest, lock
from observation import publish_directory, read, registered, retrieve
from observer_hourly import export_svg
import starlink_star_light as S

WORLD = ROOT / 'config/starlink-star-light-world-20261110.json'
OUTPUT = ROOT / 'output/starlink-star-light-v5'
WORK = ROOT / 'build/starlink-star-light-v5'
KINDS = {'SLSL1': 'sky', 'SLSL2': 'orbit', 'SLSL3': 'orbit', 'SLSL4': 'groundstations'}


def separation(a, b, c, d):
    a, b, c, d = map(math.radians, (a, b, c, d))
    cosine = math.sin(b) * math.sin(d) + math.cos(b) * math.cos(d) * math.cos(a - c)
    return math.degrees(math.acos(max(-1, min(1, cosine))))


def inspect(plate, tree, bundle, source):
    if plate == 'SLSL1':
        objects = tree.xpath('.//*[@data-kind]')
        hosts = sorted(n.get('data-name') for n in objects if n.get('data-kind') == 'exoplanet-host')
        labels = [n.text.strip() for n in tree.xpath('.//*[@id="labels"]/*') if n.text and n.text.strip() in hosts]
        table = read(bundle / source['ephemeris'])
        for item in table['objects']:
            obj, = tree.xpath('.//*[@id=$id]', id=item['id'])
            if max(abs(float(obj.get('data-' + key.replace('_','-'))) - item[key]) for key in ('ra_deg','dec_deg')) > 1e-6:
                raise ValueError('rendered Horizons coordinates differ from receipt')
        differences = {}
        for key, item in table['checks'].items():
            obj, = tree.xpath('.//*[@id=$id]', id=key)
            differences[key] = separation(float(obj.get('data-ra-deg')), float(obj.get('data-dec-deg')),
                                          item['ra_deg'], item['dec_deg'])
        meta, = tree.xpath('.//*[@id="astro-metadata"]')
        return {'counts': dict(Counter(n.get('data-kind') for n in objects)), 'hosts': hosts,
                'host_labels': labels, 'horizons_separation_deg': differences,
                'sun_altitude_deg': float(meta.get('data-sun-altitude-deg'))}
    meta, = tree.xpath('.//*[@id="orbital-technosphere-metadata"]')
    markers = tree.xpath('.//*[@data-object-kind="locpoint"]')
    ids = {n.get('data-norad-id') for n in markers}
    visible = int(meta.get('data-visible-records'))
    if len(ids) != visible or len(markers) != visible:
        raise ValueError('visible object count differs from unique NORAD markers')
    failures = [{'norad_id': n.get('data-failed-norad-id'), 'epoch': n.get('data-epoch'), 'error': n.text}
                for n in meta.xpath('./*[@data-failed-norad-id]')]
    if len(failures) != int(meta.get('data-failed-propagation')):
        raise ValueError('incomplete SGP4 failure ledger')
    return {'plotted': visible, 'propagated': int(meta.get('data-propagated-records')),
            'stale': int(meta.get('data-skipped-stale')), 'failures': failures,
            'sun_altitude_deg': float(meta.get('data-solar-altitude-deg'))}


def notes(plate, event, source, stats, heading):
    name = event['place']
    point = event['point']
    site = (f"{name} at {point['latitude_deg']:g}°, {point['longitude_deg_east']:g}° east longitude "
            f"and {point['elevation_m']:g} m elevation ({event['elevation_basis']}).")
    if plate == 'SLSL1':
        observer = 'The complete celestial sphere as seen from Earth. The reference site is ' + site
        reading = ['Right ascension increases leftward. The full sphere includes directions below the local horizon.',
                   f"The Sun’s altitude is {stats['sun_altitude_deg']:+.1f}° relative to the mathematical horizon.",
                   'Aquamarine circles identify contemporary exoplanet hosts. Star sizes follow catalog magnitude. '
                   'Planet outlines show angular extent. Name labels print at 9.6 pt.']
        sources = [f"Gaia DR3 stars with proper motion. NASA Exoplanet Archive repository edition "
                   f"{source['host_catalog']['edition']}. {len(stats['hosts'])} unique hosts and "
                   f"{len(stats['host_labels'])} printed host names appear in this sky.",
                   f"JPL Horizons supplied {source['positions']} geocentric ICRF small-body directions at the printed UTC. "
                   'The native models supply the Sun, Moon and major planets.',
                   'The seven-day transient selection uses the local curated catalog. Historical transient coverage is limited.',
                   'Bundle files contain source URLs, catalog hashes and per-body Horizons solutions.']
        if source['prediction']:
            sources.append('The geometry is a prediction for a future instant.')
    elif plate in ('SLSL2', 'SLSL3'):
        if plate == 'SLSL2':
            observer = 'The observer looks out from ' + site
            reading = ['The bright amber curve follows the local 0° horizon. The fainter line follows the celestial equator.',
                       f"The Sun is at {stats['sun_altitude_deg']:+.1f}° elevation. The chart includes satellites in daylight "
                       'and in Earth’s shadow. It models a clear geometric horizon.',
                       'The sky wraps at the sheet edges with a 4.35-inch horizontal shift.']
        else:
            observer = 'The map looks down on Earth. The reference-site marker identifies ' + site
            reading = ['Each mark gives the subpoint directly below an orbiting object at the observation time. '
                       'Representative curves follow selected ground tracks. The companion observer plate shows local sky directions.']
        reading.append('White crosses indicate catalogued debris. Other symbols retain their source-group colors.')
        sources = [source['provider'] + '.', 'SGP4 propagation uses WGS-72 and AFSPC mode.',
                   f"{stats['plotted']:,} objects plotted from {stats['propagated']:,} successfully propagated globally. "
                   f"{stats['stale']:,} native epoch exclusions and {len(stats['failures'])} propagation failures."]
        if 'coverage' in source:
            c = source['coverage']
            sources += [f"Selected {c['selected_ids']:,} distinct objects from the seven days before the event "
                        f"and six hours after it. {c['later_elements']:,} objects use a later element. "
                        f"{c['launch_decay_exclusions']:,} IDs fell outside SATCAT launch or decay dates.",
                        'Coverage follows published orbital elements. The archive does not establish operating status '
                        'for each object. The plotted sample can omit objects with unpublished or stale elements.']
        else:
            sources.append('Dated catalog collected on ' + source['catalog_date'] + '.')
    else:
        observer = 'Terrestrial infrastructure accompanying the observation at ' + site
        reading = ['The nine antenna symbols distinguish reported capability. Symbol size follows listed aperture area. '
                   'Tethers connect displaced marks to the source location. Line and fill treatments show reported status.',
                   'Open circles identify network points of presence. The links follow supplied geometry.']
        sources = ['Unofficial Starlink Global Gateways & PoPs. Inventory dated ' + source['catalog_date'] + '.',
                   f"{stats['source_records']} source records include {stats['kinds']['antenna-site']} antenna records, "
                   f"{stats['kinds']['pop']} points of presence and {stats['kinds']['link']} links.",
                   'Inventory dates describe the collection. Individual commissioning dates can differ. '
                   'The supplied KML gives no author or license. Site details are retained in capability-evidence.json.']
    return {'caption': heading, 'observer': observer, 'reading': reading, 'sources': sources}


def build_event(task):
    alias, phase, event, output, width = task
    parent = output / alias
    parent.mkdir(parents=True, exist_ok=True)
    target = parent / phase
    with lock(WORK / 'locks', alias + '-' + phase):
        with tempfile.TemporaryDirectory(prefix='.' + phase + '-', dir=parent) as tmp:
            stage = Path(tmp) / 'sheets'
            compose_event(alias, phase, event, stage, width)
            publish_directory(stage, target, 'inputs/sources.json')
    return alias, phase


def compose_event(alias, phase, event, target, width):
    S.register_fonts()
    work = WORK / alias / phase
    work.mkdir(parents=True, exist_ok=True)
    bundle = target / 'inputs'
    sources = retrieve(event, bundle, offline=True)
    config = read(WORLD)
    _, recipe = S.settings(STYLE)
    env = S.font_environment()
    env['NATURAL_EARTH_DIR'] = str(ROOT / 'assets.static/natural-earth/10m-physical-vectors')
    heading = f"{alias} / {phase}   |   {event['place']}   |   {event['local']}   |   {event['utc']}"
    result = {'event': event, 'alias': alias, 'phase': phase, 'sources_sha256': digest(bundle/'sources.json'), 'plates': {}}
    for plate, kind in KINDS.items():
        source = sources[kind]
        if source['status'] != 'available':
            result['plates'][plate] = {'status': source['status'], 'reason': source['reason']}
            continue
        evidence, profile = {}, {}
        if plate == 'SLSL4':
            art = config['sources']['groundstations']
            path = ROOT / art['path']
            if digest(path) != art['sha256']:
                raise ValueError('groundstation artwork checksum mismatch')
            content, evidence = S.refine_groundstations(S.read_svg(path), config, Projection('authagraph', work/'projection'),
                                                        profile_path=bundle/source['profile'], source_base=target)
            stats = evidence['summary']
            atomic_json(target / 'capability-evidence.json', evidence)
        else:
            sky = plate == 'SLSL1'
            product = 'all-sky' if sky else ('observer' if plate == 'SLSL2' else 'global')
            binary = ROOT / 'src.generate' / ('generate-astro' if sky else 'generate-orbiting')
            p = bundle / source['profile']
            profile = read(p)
            subprocess.run([binary, 'authagraph', product, p], cwd=work, env=env, check=True)
            native = work / (S.STEMS[plate] + S.SUFFIX + '.svg')
            tree = S.read_svg(native)
            stats = inspect(plate, tree, bundle, source)
            if sky:
                styled = work / 'sky-styled.svg'
                importlib.import_module('build-astro-setouchi-plates').make_map(
                    native, styled, target/'slsl1-legend.svg', recipe, config['astronomy_labels']['before_pt'])
                content = S.source_group(S.read_svg(styled))
            else:
                content = S.orbital_source(tree, plate, recipe)
        map_tree, layout = S.make_map(plate, 'world', content, None, config, [])
        legend = S.make_legend(plate, 'world', content, config, profile, evidence, event['utc'],
                               observation=notes(plate, event, source, stats, heading))
        caption = heading + ('   |   inventory ' + source['catalog_date'] if plate == 'SLSL4' else '')
        S.tx(map_tree, .2, S.HEIGHT-.16, caption, 7, S.FG, id='observation-caption')
        record = {'status': 'prediction' if source.get('prediction') else 'rendered', 'science': stats, 'sheets': {}}
        if plate in ('SLSL1','SLSL2'):
            record['framing'] = layout['sky']
        for label, tree in [('map',map_tree), ('legend',legend)]:
            tree.set('data-event-utc', event['utc'])
            tree.set('data-event-local', event['local'])
            tree.set('data-reference-site', event['place'])
            stem = plate.lower() + '-' + label
            svg, pdf, png = (target / (stem + ext) for ext in ('.svg','.pdf','.png'))
            S.save(tree, svg)
            export_svg(svg, pdf, png, width, env, work/'export.log')
            record['sheets'][label] = {p.suffix[1:]: {'file': p.name, 'sha256': digest(p)} for p in (svg,pdf,png)}
        result['plates'][plate] = record
        print(alias, phase, plate, record['status'], flush=True)
    atomic_json(target/'manifest.json', result)


def index(output):
    parts = ['<!doctype html><html lang="en"><meta charset="utf-8"><title>Starlink Star Light v5</title>',
             '<meta name="viewport" content="width=device-width,initial-scale=1"><style>body{font:16px system-ui;max-width:84em;margin:2rem auto;padding:0 1rem;color:#240413}table{border-collapse:collapse}td,th{padding:.6rem;text-align:left;border-bottom:1px solid #c5b8b5}td a{margin-right:.5em}img{display:block;width:12em;max-width:100%}h2{margin-top:2em}</style>',
             '<h1>Starlink Star Light v5</h1><p>World maps and landscape A3 legends. Each birth sky uses the same contemporary exoplanet-host catalog as its anniversary.</p>']
    records = []
    for alias, phase, event in sorted(registered(), key=lambda e: (e[0], e[1])):
        base = Path(alias)/phase
        manifest = read(output/base/'manifest.json')
        records.append({'alias':alias, 'phase':phase, 'manifest':str(base/'manifest.json'),
                        'sha256':digest(output/base/'manifest.json')})
        parts.append(f'<h2>{alias} / {phase}</h2><p>{escape(event["place"])} · {event["local"]} · {event["utc"]} '
                     f'· <a href="{base}/manifest.json">Manifest</a></p><table><thead><tr><th>Plate</th><th>Map</th><th>Legend</th></tr></thead><tbody>')
        for plate, record in manifest['plates'].items():
            annotation = '<br>Predicted sky' if record['status']=='prediction' else ''
            stats = record.get('science', {})
            if 'plotted' in stats:
                annotation += f"<br>{stats['plotted']:,} objects"
            elif 'hosts' in stats:
                annotation += f"<br>{len(stats['hosts'])} contemporary hosts"
            elif 'source_records' in stats:
                inventory = read(output/base/'inputs/sources.json')['groundstations']['catalog_date']
                annotation += f"<br>{stats['source_records']} records · {inventory}"
            parts.append('<tr><th>'+plate+'<br>'+escape(S.TITLES[plate])+annotation+'</th>')
            if 'sheets' in record:
                for item in record['sheets']['map'], record['sheets']['legend']:
                    links = ''.join(f'<a href="{base}/{f["file"]}">{ext.upper()}</a>' for ext, f in item.items())
                    parts.append(f'<td><img loading="lazy" alt="{plate} preview" src="{base}/{item["png"]["file"]}">{links}</td>')
            else:
                parts.append('<td colspan="2">'+escape(record['status']+' · '+record['reason'])+'</td>')
            parts.append('</tr>')
        parts.append('</tbody></table>')
    parts.append('</html>')
    (output/'index.html').write_text('\n'.join(parts))
    natural_earth = ROOT/'assets.static/natural-earth/10m-physical-vectors'
    inputs = [ROOT/'config/starlink-star-light-v5.json', WORLD, ROOT/'generation-style.json',
              ROOT/read(WORLD)['capability_config'], ROOT/read(WORLD)['sources']['groundstations']['path']]
    inputs += [natural_earth/('ne_10m_land.'+ext) for ext in ('shp','shx','dbf','prj')]
    atomic_json(output/'manifest.json', {'observations': records, 'index_sha256': digest(output/'index.html'),
                                         'render_inputs': {str(p.relative_to(ROOT)): digest(p) for p in inputs}})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    parser.add_argument('--workers', type=int, default=2)
    parser.add_argument('--preview-width', type=int, default=2560)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    output = args.output.resolve()
    if not args.check:
        with ProcessPoolExecutor(max_workers=args.workers, mp_context=multiprocessing.get_context('spawn')) as pool:
            list(pool.map(build_event, [(a,p,e,output,args.preview_width) for a,p,e in registered()]))
        index(output)
    from observation_check import check
    check(output)


if __name__ == '__main__':
    main()
