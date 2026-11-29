"""Pin compact, date-selected v5 evidence. PYTHONPATH is implicit when invoked as a script."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
from zoneinfo import ZoneInfo

from data_http import fetch
from dataset import ROOT, atomic_json, digest, lock
from observation import publish_directory
from observation_orbits import select, tle_rows, write_rows
from observation_sky import horizons

REGISTER = ROOT / 'config/starlink-star-light-v5.json'
ASSETS = ROOT / 'assets.static/observation-v5'
ARCHIVE = ('https://huggingface.co/datasets/oxzoid/space-track-tle-history/resolve/'
           '4b4fb3a814e9f59459aacf4779def6cd183f649e/data/')
AUGUST = ('https://raw.githubusercontent.com/caelo-works/tle-mirror/'
          '4f5f7933306624e5d394cec361f2f13f71d10f6b/tle/')
ETH = ('https://satdb.ethz.ch/api/satellitedata/?start-datetime=20260401T0000'
       '&end-datetime=20260404T0910&without-frequency-data=True')
GROUPS = ('starlink', 'oneweb', 'gps-ops', 'glo-ops', 'galileo', 'science', 'stations', 'iridium-NEXT', 'planet')


def prepare(cache, offline, destination):
    register = json.loads(REGISTER.read_text())
    def acquire(name, url):
        path = cache / name
        if not path.is_file():
            if offline:
                raise FileNotFoundError(path)
            fetch(url, path, cache / 'http-cache')
        return path, {'url': url, 'file': name, 'sha256': digest(path),
                      'retrieved_at': datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat()}

    satcat, cat_record = acquire('satcat.csv', 'https://celestrak.org/pub/satcat.csv')
    for _, _, place, date, clock in register['events']:
        instant = datetime.fromisoformat(date + 'T' + clock).replace(
            tzinfo=ZoneInfo(register['places'][place][3])).astimezone(timezone.utc)
        stamp = instant.strftime('%Y-%m-%dT%H:%M:%SZ')
        dest = destination / date
        table = horizons(stamp, cache, offline)
        if len(table['objects']) != 7 or len(table['checks']) != 2:
            raise ValueError(f'Incomplete Horizons edition for {stamp}: {table["omitted"]}')
        atomic_json(dest / 'horizons.json', table)
        if date in ('2026-11-08', '2026-12-30'):
            continue
        groups = defaultdict(list)
        group_sources = {}
        records = []
        with tempfile.TemporaryDirectory() as tmp:
            if date == '2026-08-01':
                inputs = []
                for name in ('catalog', 'active'):
                    path, record = acquire(name + '-20260801.tle', AUGUST + name + '.tle')
                    inputs.append(path)
                    records.append(record)
                for name in GROUPS:
                    path, record = acquire('aug-' + name + '.tle', AUGUST + name + '.tle')
                    group_sources[name.lower()] = record['url']
                    inputs.append(path)
                    records.append(record)
                    with path.open() as stream:
                        for row in tle_rows(stream, Counter()):
                            groups[row['NORAD_CAT_ID']].append(name.lower())
                provider = 'CelesTrak public GP catalog and named groups, Sky Intruders mirror, 1 August 2026'
            else:
                name = f'tle_{instant.year}.parquet'
                path, record = acquire(name, ARCHIVE + name)
                inputs, records = [path], [record]
                provider = 'Space-Track annual elements, Julien Simon / oxzoid public archive'
                if date == '2026-04-04':
                    path, record = acquire('eth-20260404.json', ETH)
                    data = json.loads(path.read_text())
                    if data['next']:
                        raise ValueError('ETH archive page is incomplete')
                    supplemental = Path(tmp) / 'eth.tle'
                    supplemental.write_text(''.join(r['norad_str'].strip() + '\n' for r in data['results']))
                    inputs.append(supplemental)
                    records.append(record)
                    provider += ' through 31 March 2026 and ETH Zurich Satellite Database, 1–4 April'
            rows, counts = select(inputs, instant, satcat)
            by_file = {p.name: r['url'] for p, r in zip(inputs, records, strict=True)}
        if not rows:
            raise ValueError(f'No admissible orbital elements for {stamp}')
        for row in rows:
            row['ELEMENT_SOURCE'] = by_file[row['ELEMENT_SOURCE']]
            row['GROUP_IDS'] = ' '.join(sorted(set(groups.get(int(row['NORAD_CAT_ID']), ()))))
        extract = dest / 'orbits.csv.gz'
        write_rows(extract, rows)
        atomic_json(dest / 'archive.json', {
            'timestamp': stamp, 'provider': provider, 'inputs': records, 'satcat': cat_record,
            'coverage': counts, 'sha256': digest(extract), 'group_sources': group_sources,
            'membership': 'archived named groups and SATCAT object type' if groups else 'SATCAT object type only',
            'parquet_defaults': ('The published Parquet omits classification, element/revolution numbers and '
                                 'second derivative. The normalized CSV leaves classification empty and sets '
                                 'the unused numeric bookkeeping fields to zero.') if not groups else None,
        })
        print(stamp, counts['selected_ids'], flush=True)
    files = sorted(path for path in destination.glob('*/*') if path.is_file())
    atomic_json(destination / 'checksums.json', {str(p.relative_to(destination)): digest(p) for p in files})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=ROOT / '.cartofreako/data/observation-archives')
    parser.add_argument('--offline', action='store_true')
    args = parser.parse_args()
    with lock(args.cache / 'locks', 'prepare-v5'), tempfile.TemporaryDirectory(dir=ASSETS.parent) as tmp:
        staged = Path(tmp) / 'observation-v5'
        prepare(args.cache, args.offline, staged)
        publish_directory(staged, ASSETS, 'checksums.json')
