"""Resolve civil observations and assemble self-contained native generator inputs."""
import csv
from datetime import date, datetime, time, timezone, timedelta
import gzip
import json
import math
from pathlib import Path
import shutil
import tempfile
from zoneinfo import TZPATH, ZoneInfo

from data_http import fetch
from dataset import ROOT, atomic_json, digest, lock, utcnow
from observation_orbits import FIELDS, FUTURE, PAST, select
from observation_sky import horizons

CONFIG = ROOT / 'config/starlink-star-light-v5.json'
PINNED = ROOT / 'assets.static/observation-v5'
ASTRO = ROOT / 'assets.static/astronomy'
ORBIT = ROOT / 'assets.static/orbital-technosphere'
GROUND = ROOT / 'assets.static/network-groundstations'
CACHE = ROOT / '.cartofreako/data/observation-archives'
ANNUAL = ('https://huggingface.co/datasets/oxzoid/space-track-tle-history/resolve/'
          '4b4fb3a814e9f59459aacf4779def6cd183f649e/data/')

class EvidenceError(ValueError):
    """A source is present but fails its edition checksum."""


def read(path):
    return json.loads(Path(path).read_text())


def resolve(day, clock, place=None, zone=None, latitude=None, longitude=None, elevation=None, fold=None):
    config = read(CONFIG)
    if (latitude is None) != (longitude is None):
        raise ValueError('supply both latitude and east-positive longitude')
    if latitude is None:
        matches = [name for name in config['places'] if place and place.casefold() in
                   (name.casefold(), name.split(',')[0].casefold())]
        if len(matches) != 1:
            raise ValueError('use a registered city and region, or supply coordinates and an IANA zone')
        place = matches[0]
        latitude, longitude, default_elevation, place_zone, source = config['places'][place]
        if zone and zone != place_zone:
            raise ValueError(f'{place} uses {place_zone} in the edition gazetteer')
        zone = place_zone
        basis = 'reference profile' if default_elevation else 'nominal sea level'
    else:
        source, default_elevation, basis = 'explicit coordinates', 0, 'nominal sea level'
        place = place or f'{latitude:g}, {longitude:g}'
    if elevation is not None:
        basis = 'explicit elevation'
    height = default_elevation if elevation is None else elevation
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180 and math.isfinite(height) and zone):
        raise ValueError('coordinates, elevation and IANA zone must be valid')
    tz = ZoneInfo(zone)
    local = datetime.combine(date.fromisoformat(day), time.fromisoformat(clock))
    if local.tzinfo is not None or local.microsecond:
        raise ValueError('local time must be an unqualified clock time at whole-second precision')
    candidates = {}
    for side in (0, 1):
        value = local.replace(tzinfo=tz, fold=side)
        back = value.astimezone(timezone.utc).astimezone(tz)
        if back.replace(tzinfo=None) == local and back.fold == side:
            candidates[side] = value
    if not candidates:
        raise ValueError(f'nonexistent local time in {zone}')
    if len(candidates) == 2 and fold is None:
        raise ValueError(f'repeated local time in {zone}: specify --fold 0 or 1')
    value = candidates.get(fold if fold is not None else 0)
    if value is None:
        raise ValueError('requested fold is unavailable at this local time')
    tz_version = 'unknown'
    for root in TZPATH:
        zi = Path(root) / 'tzdata.zi'
        if zi.exists():
            with zi.open() as stream:
                tz_version = stream.readline().strip().removeprefix('# version ')
            break
    return {'place': place, 'local': value.isoformat(), 'zone': zone, 'fold': value.fold,
            'utc': value.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'utc_offset_seconds': int(value.utcoffset().total_seconds()), 'tzdata': tz_version,
            'point': {'name': place, 'latitude_deg': latitude, 'longitude_deg_east': longitude,
                      'elevation_m': height, 'capture_method': source}, 'elevation_basis': basis}


def registered():
    for alias, phase, place, day, clock in read(CONFIG)['events']:
        yield alias, phase, resolve(day, clock, place)


def pinned_input(directory, name, hashes):
    path = directory / name
    if digest(path) != hashes[str(path.relative_to(PINNED))]:
        raise EvidenceError(f'edition checksum mismatch: {path}')
    return path


def astronomy(event, dest, pinned, hashes, cache, offline):
    stamp = event['utc']
    if not 1800 <= int(stamp[:4]) <= 2050:
        return {'status': 'pending', 'reason': 'outside the supported native major-planet interval'}
    if pinned:
        table = read(pinned_input(pinned, 'horizons.json', hashes))
    else:
        table = horizons(stamp, cache, offline)
    if not table['objects']:
        return {'status': 'pending', 'reason': 'no dated small-body ephemeris', 'omitted': table['omitted']}
    profile = read(ASTRO / 'astro-profile.json')
    host = read(CONFIG)['host_catalog']
    if digest(ASTRO / profile['catalogs']['nasa_exoplanets']) != host['sha256']:
        raise EvidenceError('contemporary exoplanet-host catalog differs from the edition pin')
    folder = dest / 'sky'
    folder.mkdir()
    for key in ('gaia_dr3', 'nasa_exoplanets', 'curated_sky'):
        name = profile['catalogs'][key]
        shutil.copyfile(ASTRO / name, folder / name)
    atomic_json(folder / 'horizons.json', table)
    profile.update(timestamp=stamp, name=event['place'] + ' all-sky observation')
    profile['observer'].update({k: v for k, v in event['point'].items() if k != 'capture_method'})
    profile['catalogs'].update(small_bodies=[], small_body_ephemeris='horizons.json')
    atomic_json(folder / 'profile.json', profile)
    acquired = max(datetime.fromisoformat(r['retrieved_at']) for r in table['responses'].values())
    return {'status': 'available', 'profile': 'sky/profile.json', 'host_catalog': host,
            'positions': len(table['objects']), 'ephemeris': 'sky/horizons.json',
            'omitted': table['omitted'], 'prediction': datetime.fromisoformat(stamp) > acquired}


def verify_snapshot(snapshot):
    for line in (snapshot / 'SHA256SUMS').read_text().splitlines():
        checksum, name = line.split(maxsplit=1)
        if digest(snapshot / name) != checksum:
            raise EvidenceError(f'orbital snapshot checksum mismatch: {name}')


def orbital(event, dest, pinned, hashes, cache, offline, imports, satcat):
    instant = datetime.fromisoformat(event['utc'])
    if instant > datetime.now(timezone.utc):
        return {'status': 'pending', 'reason': 'awaiting an orbital catalog at the future observation'}
    folder = dest / 'orbit'
    folder.mkdir()
    template = 'orbital-technosphere-profile.json'
    profile = read(ORBIT / '20261103' / template)
    archives = list(imports)
    if pinned and (pinned / 'archive.json').exists() and not archives and satcat is None:
        archive = read(pinned_input(pinned, 'archive.json', hashes))
        compressed = pinned_input(pinned, 'orbits.csv.gz', hashes)
        with gzip.open(compressed, 'rt') as stream:
            rows = list(csv.DictReader(stream))
    else:
        snapshots = []
        for path in ORBIT.glob('[0-9]' * 8 + '/' + template):
            when = datetime.fromisoformat(read(path)['snapshot']['collection_completed_at'])
            if timedelta(0) <= instant - when <= PAST:
                snapshots.append((when, path.parent))
        if snapshots and not archives:
            when, snapshot = max(snapshots)
            verify_snapshot(snapshot)
            profile = read(snapshot / template)
            for file in snapshot.iterdir():
                if file.is_file():
                    shutil.copyfile(file, folder / file.name)
            profile.update(timestamp=event['utc'], reference_point=event['point'], name=event['place'])
            atomic_json(folder / 'profile.json', profile)
            return {'status': 'available', 'profile': 'orbit/profile.json',
                    'provider': 'CelesTrak active, named groups and selected debris',
                    'catalog_date': when.date().isoformat(), 'receipt': 'orbit/acquisition.json'}
        if not archives:
            for y in range((instant - PAST).year, (instant + FUTURE).year + 1):
                path = cache / f'tle_{y}.parquet'
                if not path.is_file() and not offline and 1959 <= y <= 2026 and instant.date() <= date(2026, 4, 7):
                    fetch(ANNUAL + path.name, path, cache / 'http-cache')
                if path.is_file():
                    archives.append(path)
        if not archives:
            return {'status': 'pending', 'reason': 'no period orbital catalog in the selected sources'}
        if satcat is None and (cache / 'satcat.csv').is_file():
            satcat = cache / 'satcat.csv'
        rows, counts = select(archives, instant, satcat)
        if not rows:
            return {'status': 'pending', 'reason': 'no admissible orbital elements', 'coverage': counts}
        known = {}
        for path in PINNED.glob('*/archive.json'):
            evidence = read(path)
            for record in [*evidence['inputs'], evidence['satcat']]:
                known[record['sha256']] = record
        def describe(path):
            record = {'file': path.name, 'sha256': digest(path)}
            if record['sha256'] in known:
                return dict(known[record['sha256']], file=path.name)
            receipt = path.with_name(path.name + '.receipt.json')
            if receipt.is_file():
                remote = read(receipt)
                if remote.get('sha256') == record['sha256']:
                    record.update(url=remote.get('url'), retrieved_at=remote.get('retrieved_at'))
            return record
        archive = {'provider': 'Local historical orbital archive', 'timestamp': event['utc'],
                   'inputs': [describe(p) for p in archives],
                   'coverage': counts, 'satcat': describe(satcat) if satcat else None}
        by_file = {r['file']: r.get('url') or r['file'] for r in archive['inputs']}
        for row in rows:
            row['ELEMENT_SOURCE'] = by_file.get(row['ELEMENT_SOURCE'], row['ELEMENT_SOURCE'])
    def write(name, records):
        with (folder / name).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, FIELDS, extrasaction='ignore', lineterminator='\n')
            writer.writeheader()
            writer.writerows(records)
    write('selected.csv', rows)
    source = archive['inputs'][0].get('url', archive['inputs'][0]['file'])
    primary = {'id': 'archive', 'role': 'catalogued', 'file': 'selected.csv', 'source_url': source}
    groups = []
    for group in profile['catalogs']['groups']:
        members = [row for row in rows if group['id'] in (row.get('GROUP_IDS') or '').split()]
        if members:
            name = group['id'] + '.csv'
            write(name, members)
            group_url = archive.get('group_sources', {}).get(group['id'], source)
            groups.append(dict(group, file=name, source_url=group_url))
    profile.update(timestamp=event['utc'], reference_point=event['point'], name=event['place'],
                   catalogs={'primary': primary, 'groups': groups}, snapshot={'checksum_file': 'SHA256SUMS'})
    profile['display']['maximum_active_objects'] = len(rows)
    atomic_json(folder / 'profile.json', profile)
    atomic_json(folder / 'archive.json', archive)
    (folder / 'SHA256SUMS').write_text(''.join(digest(p) + '  ' + p.name + '\n' for p in sorted(folder.glob('*.csv'))))
    return {'status': 'available', 'profile': 'orbit/profile.json', 'provider': archive['provider'],
            'coverage': archive['coverage'], 'receipt': 'orbit/archive.json'}


def groundstations(event, dest):
    day = date.fromisoformat(event['utc'][:10])
    if day < date(2018, 2, 22):
        return {'status': 'skipped', 'reason': 'predates Starlink'}
    path = GROUND / 'network-groundstations-profile.json'
    if not path.is_file():
        return {'status': 'skipped', 'reason': 'no period inventory'}
    source = read(path)['source']
    snapshot = datetime.strptime(source['datestamp'], '%Y%m%d').date()
    if not 0 <= (day - snapshot).days <= 7:
        return {'status': 'skipped', 'reason': 'no period inventory'}
    folder = dest / 'groundstations'
    folder.mkdir()
    shutil.copyfile(path, folder / path.name)
    name = source['geojson']
    verify_snapshot(GROUND)
    shutil.copyfile(GROUND / name, folder / name)
    kml = source['kml']
    shutil.copyfile(GROUND / kml, folder / kml)
    return {'status': 'available', 'catalog_date': snapshot.isoformat(), 'inventory': 'groundstations/' + name,
            'profile': 'groundstations/' + path.name}


def verify_bundle(path):
    manifest = read(path / 'sources.json')
    for name, expected in manifest['files'].items():
        if digest(path / name) != expected:
            raise ValueError(f'observation bundle checksum mismatch: {name}')
    return manifest


def publish_directory(stage, output, marker):
    """Replace a managed directory, retaining the previous edition until publication succeeds."""
    backup = output.with_name('.' + output.name + '.previous')
    if backup.exists():
        if not (backup / marker).is_file():
            raise ValueError(f'unrecognized previous directory: {backup}')
        if output.exists():
            if not (output / marker).is_file():
                raise ValueError(f'unrecognized destination: {output}')
            shutil.rmtree(backup)
        else:
            backup.rename(output)
    if output.exists():
        if any(output.iterdir()) and not (output / marker).is_file():
            raise ValueError(f'output already contains unrelated files: {output}')
        output.rename(backup)
    try:
        stage.rename(output)
    except OSError:
        if backup.exists():
            backup.rename(output)
        raise
    if backup.exists():
        shutil.rmtree(backup)


def retrieve(event, output, *, offline=False, imports=(), satcat=None, cache=CACHE):
    output = Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    hashes = read(PINNED / 'checksums.json')
    pinned = next((PINNED / ref['local'][:10] for _, _, ref in registered() if ref['utc'] == event['utc']), None)
    with lock(output.parent / '.observation-locks', output.name):
        backup = output.with_name('.' + output.name + '.previous')
        if (backup/'sources.json').is_file() and not output.exists():
            backup.rename(output)
        if output.exists() and any(output.iterdir()):
            if not (output / 'sources.json').is_file():
                raise ValueError(f'output already contains unrelated files: {output}')
            old = verify_bundle(output)
            if (offline and not imports and satcat is None and read(output / 'event.json') == event
                    and old.get('edition_sha256') == digest(PINNED / 'checksums.json')):
                return old
        with tempfile.TemporaryDirectory(dir=output.parent, prefix='.observation-') as scratch:
            stage = Path(scratch) / 'bundle'
            stage.mkdir()
            atomic_json(stage / 'event.json', event)
            result = {'schema': 'cartofreako-observation-v1', 'utc': event['utc'], 'assembled_at': utcnow(),
                      'edition_sha256': digest(PINNED / 'checksums.json')}
            for name, func, args in (
                ('sky', astronomy, (event, stage, pinned, hashes, cache, offline)),
                ('orbit', orbital, (event, stage, pinned, hashes, cache, offline, imports, satcat)),
                ('groundstations', groundstations, (event, stage))):
                try:
                    result[name] = func(*args)
                except EvidenceError:
                    raise
                except (OSError, ValueError, ImportError) as exc:
                    result[name] = {'status': 'pending', 'reason': str(exc)}
            result['files'] = {str(p.relative_to(stage)): digest(p) for p in sorted(stage.rglob('*')) if p.is_file()}
            atomic_json(stage / 'sources.json', result)
            verify_bundle(stage)
            publish_directory(stage, output, 'sources.json')
            return result
