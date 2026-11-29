"""Select a dated orbital population from public TLE, GP CSV or annual Parquet."""
from collections import Counter
import csv
from datetime import datetime, timedelta, timezone
import gzip
import io
import math
from pathlib import Path

FIELDS = ('OBJECT_NAME OBJECT_ID EPOCH MEAN_MOTION ECCENTRICITY INCLINATION RA_OF_ASC_NODE '
          'ARG_OF_PERICENTER MEAN_ANOMALY CLASSIFICATION_TYPE NORAD_CAT_ID ELEMENT_SET_NO '
          'REV_AT_EPOCH BSTAR MEAN_MOTION_DOT MEAN_MOTION_DDOT OBJECT_TYPE GROUP_IDS ELEMENT_SOURCE').split()
PARQUET = dict(zip(FIELDS[3:9] + ['BSTAR', 'MEAN_MOTION_DOT'],
                   ('mean_motion', 'eccentricity', 'inclination', 'raan', 'arg_perigee',
                    'mean_anomaly', 'bstar', 'mean_motion_dot')))
PAST = timedelta(days=7)
FUTURE = timedelta(hours=6)


def year(yy):
    return (1900 if yy >= 57 else 2000) + yy


def designator(short):
    short = ''.join(short.split())
    return f'{year(int(short[:2]))}-{short[2:]}' if short[:2].isdigit() else short


def decode_id(value):
    alphabet = '0123456789ABCDEFGHJKLMNPQRSTUVWXYZ'
    return int(value) if value.strip().isdigit() else alphabet.index(value[0]) * 10000 + int(value[1:])


def tle_exponent(field):
    return float((field[0].strip() or '+') + '0.' + field[1:6]) * 10 ** int(field[6:])


def tle_rows(lines, counts=None):
    name, line1 = '', None
    for raw in lines:
        line = raw.rstrip('\r\n')
        if not line.strip():
            continue
        if line.startswith('1 '):
            if line1 is not None:
                raise ValueError('TLE line 2 missing')
            line1 = line
        elif line.startswith('2 '):
            if line1 is None or line1[2:7] != line[2:7] or min(len(line), len(line1)) < 68:
                raise ValueError('TLE lines have missing or mismatched catalog IDs')
            good = True
            for entry in (line1, line):
                if len(entry) >= 69 and entry[68].isdigit():
                    checksum = sum(int(c) if c.isdigit() else int(c == '-') for c in entry[:68])
                    if checksum % 10 != int(entry[68]):
                        good = False
            if not good:
                if counts is None:
                    raise ValueError(f'bad TLE checksum for {line[2:7]}')
                counts['bad_tle_checksums'] += 1
                counts['input_rows'] += 1
                name, line1 = '', None
                continue
            ident = decode_id(line[2:7])
            epoch = datetime(year(int(line1[18:20])), 1, 1, tzinfo=timezone.utc)
            epoch += timedelta(days=float(line1[20:32]) - 1)
            values = (name.removeprefix('0 ') or f'NORAD {ident}', designator(line1[9:17]), epoch,
                      float(line[52:63]), float('0.' + line[26:33]), float(line[8:16]),
                      float(line[17:25]), float(line[34:42]), float(line[43:51]), line1[7],
                      ident, int(line1[64:68]), int(line[63:68]), tle_exponent(line1[53:61]),
                      float(line1[33:43]), tle_exponent(line1[44:52]), '')
            yield dict(zip(FIELDS, values))
            name, line1 = '', None
        else:
            if line1 is not None:
                raise ValueError('TLE line 2 missing before object name')
            name = line.strip()
    if line1 is not None:
        raise ValueError('incomplete final TLE')


def archive_rows(path, instant, counts):
    if path.suffix == '.parquet':
        import pyarrow.parquet as parquet
        source = parquet.ParquetFile(path)
        counts['input_rows'] += source.metadata.num_rows
        table = parquet.read_table(path, filters=[('epoch', '>=', instant - PAST),
                                                  ('epoch', '<=', instant + FUTURE)])
        for row in table.to_pylist():
            ident = row['norad_id']
            yield dict({key: row[col] for key, col in PARQUET.items()}, EPOCH=row['epoch'],
                       NORAD_CAT_ID=ident, OBJECT_ID=designator(row['intl_designator'] or ''),
                       OBJECT_NAME=f'NORAD {ident}', CLASSIFICATION_TYPE='', ELEMENT_SET_NO=0,
                       REV_AT_EPOCH=0, MEAN_MOTION_DDOT=0, OBJECT_TYPE='')
        return
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf-8-sig') as stream:
        is_csv = path.name.endswith(('.csv', '.csv.gz'))
        reader = csv.DictReader(stream) if is_csv else tle_rows(stream, counts)
        if is_csv:
            required = set(FIELDS[2:9] + ['NORAD_CAT_ID','BSTAR'])
            missing = sorted(required.difference(reader.fieldnames or ()))
            if missing:
                raise ValueError(f'{path.name} lacks orbital fields: {", ".join(missing)}')
        for row in reader:
            counts['input_rows'] += 1
            if is_csv:
                epoch = datetime.fromisoformat(row['EPOCH'])
                row['EPOCH'] = epoch.replace(tzinfo=timezone.utc) if epoch.tzinfo is None else epoch.astimezone(timezone.utc)
                row['OBJECT_NAME'] = row.get('OBJECT_NAME') or f"NORAD {int(row['NORAD_CAT_ID'])}"
                for key in ('OBJECT_ID','OBJECT_TYPE','CLASSIFICATION_TYPE'):
                    row.setdefault(key, '')
                for key in ('ELEMENT_SET_NO','REV_AT_EPOCH','MEAN_MOTION_DOT','MEAN_MOTION_DDOT'):
                    row[key] = row.get(key) or 0
            if instant - PAST <= row['EPOCH'] <= instant + FUTURE:
                yield row


def select(inputs, instant, satcat=None):
    catalog = {}
    if satcat:
        with Path(satcat).open(newline='') as stream:
            catalog = {int(row['NORAD_CAT_ID']): row for row in csv.DictReader(stream)}
    counts = Counter(input_rows=0, eligible_rows=0, invalid_elements=0)
    winners = {}
    excluded = set()
    for path in inputs:
        for row in archive_rows(Path(path), instant, counts):
            counts['eligible_rows'] += 1
            ident = int(row['NORAD_CAT_ID'])
            fields = [float(row[key]) for key in FIELDS[3:9] + FIELDS[13:16]]
            if not all(map(math.isfinite, fields)) or fields[0] <= 0 or not 0 <= fields[1] < 1:
                counts['invalid_elements'] += 1
                continue
            record = catalog.get(ident, {})
            day = instant.date().isoformat()
            if ((record.get('LAUNCH_DATE') or day) > day or (record.get('DECAY_DATE') or day) < day):
                excluded.add(ident)
                continue
            epoch = row['EPOCH']
            # An earlier eligible element wins over every later one. Prefer the nearest in each class.
            rank = (epoch > instant, abs(instant - epoch))
            if ident in winners and winners[ident][0] <= rank:
                continue
            if row['OBJECT_NAME'] == f'NORAD {ident}':
                row['OBJECT_NAME'] = record.get('OBJECT_NAME') or row['OBJECT_NAME']
            row['OBJECT_ID'] = record.get('OBJECT_ID') or row['OBJECT_ID']
            row['OBJECT_TYPE'] = record.get('OBJECT_TYPE') or row['OBJECT_TYPE']
            row['ELEMENT_SOURCE'] = row.get('ELEMENT_SOURCE') or Path(path).name
            winners[ident] = (rank, row)
    rows = [winners[ident][1] for ident in sorted(winners)]
    epochs = [row['EPOCH'] for row in rows]
    counts.update(selected_ids=len(rows), later_elements=sum(epoch > instant for epoch in epochs),
                  launch_decay_exclusions=len(excluded))
    counts['object_types'] = dict(sorted(Counter(row['OBJECT_TYPE'] or 'unknown' for row in rows).items()))
    counts['epoch_min'] = min(epochs).isoformat() if rows else None
    counts['epoch_max'] = max(epochs).isoformat() if rows else None
    for row in rows:
        row['EPOCH'] = row['EPOCH'].astimezone(timezone.utc).replace(tzinfo=None).isoformat(timespec='microseconds')
    return rows, dict(counts)


def write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = io.StringIO(newline='')
    writer = csv.DictWriter(data, FIELDS, extrasaction='ignore', lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    path.write_bytes(gzip.compress(data.getvalue().encode(), mtime=0))
