#!/usr/bin/env python3
"""Retrieve date-specific sky, satellite and groundstation inputs for one observation."""
import argparse
from pathlib import Path
from observation import CACHE, resolve, retrieve


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--date', required=True)
    parser.add_argument('--time', required=True)
    parser.add_argument('--place')
    parser.add_argument('--timezone', help='IANA civil time zone')
    parser.add_argument('--latitude', type=float)
    parser.add_argument('--longitude', type=float, help='east-positive degrees')
    parser.add_argument('--elevation-m', type=float)
    parser.add_argument('--fold', type=int, choices=(0, 1))
    parser.add_argument('--orbit-file', type=Path, action='append', default=[], help='local TLE, GP CSV or annual Parquet')
    parser.add_argument('--satcat', type=Path, help='SATCAT CSV with launch and decay dates')
    parser.add_argument('--offline', action='store_true')
    parser.add_argument('--cache', type=Path, default=CACHE)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        event = resolve(args.date, args.time, args.place, args.timezone, args.latitude,
                        args.longitude, args.elevation_m, args.fold)
        result = retrieve(event, args.output, offline=args.offline, imports=args.orbit_file,
                          satcat=args.satcat, cache=args.cache)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f'{parser.prog}: {exc}\n')
    print(event['utc'], *(key + '=' + result[key]['status'] for key in ('sky', 'orbit', 'groundstations')),
          args.output / 'sources.json')


if __name__ == '__main__':
    main()
