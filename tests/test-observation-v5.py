"""Civil-time edge cases, archive selection, sparse SGP4 and portable replay."""
import csv
from datetime import datetime, timedelta
import gzip
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from dataset import ROOT, atomic_json
from observation import PINNED, read, registered, resolve, retrieve
from observation_orbits import FIELDS, select


class ObservationTest(unittest.TestCase):
    def test_observations_and_dst(self):
        self.assertEqual({e['utc'] for _,_,e in registered()}, {
            '1971-04-04T07:10:00Z','1972-12-30T11:25:00Z','1973-08-01T20:58:00Z','1994-11-08T18:04:00Z',
            '2026-04-04T09:10:00Z','2026-08-01T20:58:00Z','2026-11-08T18:04:00Z','2026-12-31T03:25:00Z'})
        with self.assertRaisesRegex(ValueError, 'nonexistent'):
            resolve('2026-03-08','02:30','Brooklyn')
        with self.assertRaisesRegex(ValueError, 'repeated'):
            resolve('2026-11-01','01:30','Brooklyn')
        self.assertEqual([resolve('2026-11-01','01:30','Brooklyn',fold=i)['utc'] for i in (0,1)],
                         ['2026-11-01T05:30:00Z','2026-11-01T06:30:00Z'])
        self.assertEqual(resolve('1974-01-02','08:15',zone='Asia/Kolkata',latitude=22,longitude=88)['utc'],
                         '1974-01-02T02:45:00Z')

    def test_selection(self):
        t = datetime.fromisoformat('1971-04-04T07:10:00Z')
        with gzip.open(PINNED/'1971-04-04/orbits.csv.gz', 'rt') as stream:
            example = next(csv.DictReader(stream))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'elements.csv'
            with path.open('w',newline='') as stream:
                w = csv.DictWriter(stream,FIELDS)
                w.writeheader()
                for ident,hours in [(1,5),(1,-3),(1,-1),(1,-170),(2,7),(3,4),(3,2),(4,-168)]:
                    w.writerow(dict(example,NORAD_CAT_ID=ident,EPOCH=(t+timedelta(hours=hours)).isoformat()))
            rows,counts = select([path],t)
            self.assertEqual([int(r['NORAD_CAT_ID']) for r in rows], [1,3,4])
            self.assertEqual([r['EPOCH'] for r in rows],
                             [(t+timedelta(hours=h)).replace(tzinfo=None).isoformat(timespec='microseconds') for h in [-1,2,-168]])
            self.assertEqual((counts['eligible_rows'],counts['later_elements']), (6,1))

    def test_replay_and_missing_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'bundle'
            event = resolve('1971-04-04','02:10','Detroit')
            original = retrieve(event,out,offline=True)
            self.assertEqual(original,retrieve(event,out,offline=True))
            self.assertEqual(original['files'],retrieve(event,Path(tmp)/'copy',offline=True)['files'])
            self.assertEqual(original['groundstations']['reason'],'predates Starlink')
            (out/'sky/horizons.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'checksum mismatch'):
                retrieve(event,out,offline=True)
            other = resolve('1974-01-02','08:15',zone='Asia/Kolkata',latitude=22,longitude=88)
            missing = retrieve(other,Path(tmp)/'partial',offline=True,cache=Path(tmp)/'empty')
            self.assertEqual([missing[k]['status'] for k in ('sky','orbit','groundstations')],['pending','pending','skipped'])

    def test_sparse_observer_and_global(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            event = resolve('1971-04-04','02:10','Detroit')
            retrieve(event,work/'bundle',offline=True)
            folder = work/'bundle/orbit'
            profile = read(folder/'profile.json')
            with (folder/'selected.csv').open() as stream:
                rows = [r for r in csv.DictReader(stream) if r['NORAD_CAT_ID']=='51']
            self.assertEqual(len(rows),1)
            with (folder/'one.csv').open('w',newline='') as stream:
                writer = csv.DictWriter(stream,FIELDS)
                writer.writeheader()
                writer.writerows(rows)
            profile['catalogs']['primary']['file'] = 'one.csv'
            results = []
            for lat,lon in [(42.33143,-83.04575),(-42.33143,96.95425)]:
                profile['reference_point'].update(latitude_deg=lat, longitude_deg_east=lon)
                atomic_json(folder/'sparse.json',profile)
                by_product = {}
                for product in ('observer','global'):
                    env = dict(os.environ, NATURAL_EARTH_DIR=str(ROOT/'assets.static/natural-earth/10m-physical-vectors'))
                    subprocess.run([ROOT/'src.generate/generate-orbiting','authagraph',product,folder/'sparse.json'],
                                   cwd=work,env=env,check=True)
                    root = ET.parse(next(work.glob('orbital-technosphere-'+product+'-*.svg')))
                    by_product[product] = [n.attrib for n in root.findall('.//*[@data-object-kind="locpoint"]')]
                results.append(by_product)
            self.assertEqual([len(r['observer']) for r in results],[1,0])
            first,second = [r['global'][0] for r in results]
            for key in ['data-norad-id','data-subpoint-latitude-deg','data-subpoint-longitude-deg-east']:
                self.assertEqual(first[key], second[key])
            self.assertNotEqual(first['data-observer-elevation-deg'], second['data-observer-elevation-deg'])

    def test_partial_small_body_ephemeris(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            event = resolve('1971-04-04','02:10','Detroit')
            retrieve(event,work/'bundle',offline=True)
            sky = work/'bundle/sky'
            table = read(sky/'horizons.json')
            table['objects'] = [next(r for r in table['objects'] if r['kind']=='asteroid')]
            atomic_json(sky/'horizons.json',table)
            subprocess.run([ROOT/'src.generate/generate-astro','authagraph','all-sky',sky/'profile.json'],
                           cwd=work,check=True)
            root = ET.parse(next(work.glob('astro-all-sky-*.svg')))
            self.assertEqual(len(root.findall('.//*[@data-kind="asteroid"]')),1)
            self.assertEqual(len(root.findall('.//*[@data-kind="comet"]')),0)


if __name__ == '__main__':
    unittest.main()
