"""Retrieve geocentric astrometric ICRF directions for one civil observation."""
import csv
from datetime import datetime
import json
from pathlib import Path
import re
from urllib.parse import urlencode

from data_http import fetch
from dataset import digest

API = 'https://ssd.jpl.nasa.gov/api/horizons.api'
# CAP selects the comet solution closest to the requested apparition.
BODIES = {
    'ceres': ('2000001', 'Ceres', 'asteroid'), 'vesta': ('2000004', 'Vesta', 'asteroid'),
    'eros': ('433;', 'Eros', 'asteroid'), 'apophis': ('99942;', 'Apophis', 'asteroid'),
    'halley': ('DES=1P; CAP;', '1P/Halley', 'comet'),
    'encke': ('DES=2P; CAP;', '2P/Encke', 'comet'),
    '67p': ('DES=67P; CAP;', '67P/Churyumov-Gerasimenko', 'comet'),
    'moon': ('301', 'Moon', 'check'), 'mars': ('499', 'Mars', 'check'),
}


def horizons(timestamp, cache, offline=False):
    jd = datetime.fromisoformat(timestamp).timestamp() / 86400 + 2440587.5
    table = {'timestamp': timestamp, 'objects': [], 'checks': {}, 'omitted': {}, 'responses': {}}
    for key, (command, name, kind) in BODIES.items():
        params = {'format': 'json', 'COMMAND': f"'{command}'", 'EPHEM_TYPE': 'OBSERVER',
                  'CENTER': '500@399', 'TLIST': f'{jd:.10f}', 'QUANTITIES': '1',
                  'ANG_FORMAT': 'DEG', 'CAL_FORMAT': 'JD', 'CSV_FORMAT': 'YES', 'EXTRA_PREC': 'YES'}
        url = API + '?' + urlencode(params)
        raw = Path(cache) / 'horizons' / timestamp.replace(':', '') / (key + '.json')
        receipt = raw.with_suffix('.json.receipt.json')
        stored = json.loads(receipt.read_text()) if receipt.is_file() else {}
        matched = raw.is_file() and stored.get('url') == url and digest(raw) == stored.get('sha256')
        if not matched and offline:
            table['omitted'][key] = 'no cached Horizons response'
            continue
        if not matched:
            stored = fetch(url, raw, Path(cache) / 'http-cache', minimum_interval=.3)
        response = json.loads(raw.read_text())
        table['responses'][key] = {'url': url, 'sha256': digest(raw),
                                  'retrieved_at': stored['retrieved_at']}
        result = response.get('result', '')
        body = re.search(r'^Target body name:\s*(.+)$', result, re.M)
        if '$$SOE' not in result or '$$EOE' not in result or not body:
            table['omitted'][key] = response.get('error') or result.strip()[-300:] or 'no ephemeris returned'
            continue
        if name.casefold() not in body[1].casefold():
            raise ValueError(f'Horizons identified {body[1].strip()} for {name}')
        data = result.split('$$SOE', 1)[1].split('$$EOE', 1)[0].strip()
        row, = csv.reader(data.splitlines(), skipinitialspace=True)
        epoch, ra, dec = map(float, (row[0], row[3], row[4]))
        if abs(epoch - jd) > 1e-7 or not (0 <= ra < 360 and -90 <= dec <= 90):
            raise ValueError(f'Horizons returned invalid epoch or coordinates for {name}')
        position = {'ra_deg': ra, 'dec_deg': dec, 'solution': body[1].strip()}
        if kind == 'check':
            table['checks'][key] = position
        else:
            bands = ['infrared', 'optical', 'radio'] + (['ultraviolet'] if kind == 'comet' else [])
            table['objects'].append(dict(position, id='sbdb-' + key, name=name, kind=kind,
                                         bands=bands, source_url=url))
    return table
