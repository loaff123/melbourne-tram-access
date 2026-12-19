"""Compile the checked-in study day into a standalone, project-relative site."""
from __future__ import annotations

import csv
import json
from hashlib import sha256
import shutil
from collections import Counter, defaultdict
from pathlib import Path

from scripts.fetch import EXTRACT, verify_tables
from tram import analyse, rows

ROOT = Path(__file__).resolve().parent
WEB, DIST = ROOT / 'web', ROOT / 'dist'
DAY = '2027-03-03'
UNIVERSITY = ('19696', '19489')
START = 8 * 3600
FIELDS = ('status', 'departure', 'arrival', 'route_id', 'trip_id', 'service_date',
          'sequence', 'destination_id', 'destination_sequence', 'wait_s', 'ride_s',
          'service_id', 'gaps', 'shape_id')


def time_text(seconds):
    hours, rest = divmod(seconds, 3600)
    return f'{hours:02}:{rest // 60:02}:{rest % 60:02}'


def evidence(result):
    trip = result.trip
    fields = dict(status=result.status, gaps='|'.join(result.gaps))
    if trip:
        fields.update({name: getattr(trip, name) for name in FIELDS if hasattr(trip, name)})
        fields.update(departure=time_text(trip.departure), arrival=time_text(trip.arrival),
                      wait_s=trip.departure - START, ride_s=trip.arrival - trip.departure)
    return fields


def project(row, prefix='stop'):
    # Local equirectangular metres, same origin and scale as geography.svg.
    return [round((float(row[prefix + '_lon']) - 144.96) * 88000),
            round((-37.8 - float(row[prefix + '_lat'])) * 111000)]


def lines(report):
    """Retain the upstream portion of each GTFS track up to the university."""
    wanted = {shape for shapes in report.shapes.values() for shape in shapes}
    tracks = defaultdict(list)
    for row in rows(EXTRACT, 'shapes'):
        if row['shape_id'] in wanted:
            tracks[row['shape_id']].append((int(row['shape_pt_sequence']), project(row, 'shape_pt')))
    ends = [project(r) for r in report.destinations.values()]
    result = {}
    for key, track in sorted(tracks.items()):
        points = [p for _, p in sorted(track)]
        distances = [min((x-u)**2 + (y-v)**2 for u, v in ends) for x, y in points]
        if min(distances) > 80**2:
            raise ValueError(f'{key} misses the university')
        result[key] = points[:distances.index(min(distances)) + 1]
    return result


def write_data():
    verify_tables(EXTRACT)
    report = analyse(EXTRACT, DAY, UNIVERSITY)
    baseline = report.results[None]
    routes = {k: {'number': v['route_short_name'], 'name': v['route_long_name']}
              for k, v in sorted(report.routes.items(), key=lambda kv: int(kv[1]['route_short_name']))}
    stops = []
    tracks = lines(report)
    for key in [None, *routes]:
        altered = report.results[key]
        if set(altered) != set(report.stops):
            raise ValueError('Sample drift')
        for sid, result in altered.items():
            old = baseline[sid].trip
            if result.trip and (not old or result.trip.arrival < old.arrival):
                raise ValueError(f'Improved arrival after removal at {sid}')
        print(key or 'all', dict(Counter(r.status for r in altered.values())))

    with (DIST / 'platforms.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream)
        writer.writerow(['stop_id', 'stop_name', 'latitude', 'longitude', 'removed_route_id'] +
                        [f'{prefix}_{name}' for prefix in ['before', 'after'] for name in FIELDS])
        for sid, stop in sorted(report.stops.items(), key=lambda pair: pair[1]['stop_name']):
            before = evidence(baseline[sid])
            point = project(stop)
            entry = dict(id=sid, name=stop['stop_name'], point=point, base=before, without={})
            for route in routes:
                after = evidence(report.results[route][sid])
                if before != after:
                    entry['without'][route] = after
                writer.writerow([sid, stop['stop_name'], stop['stop_lat'], stop['stop_lon'], route] +
                                [r.get(k, '') for r in (before, after) for k in FIELDS])
            stops.append(entry)
    data = dict(date=DAY, stops=stops, routes=routes, tracks=tracks,
                destination={k: project(r) for k, r in report.destinations.items()})
    # A classic script also works directly from a local file:// copy.
    text = json.dumps(data, separators=(',', ':'), ensure_ascii=False)
    (DIST / 'schedule.js').write_text(f'const schedule = {text};\n', encoding='utf-8')


def write_site():
    modules = ROOT / 'node_modules'
    lucide = modules / 'lucide-static'
    inter = modules / '@fontsource-variable/inter'
    icons = ('calendar-days rotate-ccw map list pause play minus plus arrow-right '
             'circle-minus book-open locate-fixed clock-3 tram-front chevron-right '
             'chevron-down route arrow-up-right timer flag map-pin scan download '
             'search x check info graduation-cap circle-check circle-plus '
             'arrow-down-to-line circle-help navigation external-link list-filter')
    sprite = []
    for name in icons.split():
        svg = (lucide / 'icons' / f'{name}.svg').read_text()
        nodes = svg[svg.index('>', svg.index('<svg')) + 1:svg.index('</svg>')].strip()
        sprite.append(f'<symbol id="i-{name}" viewBox="0 0 24 24">{nodes}</symbol>')
    html = (WEB / 'index.html').read_text().replace('<!--ICONS-->', ''.join(sprite))
    for name in ['style.css', 'app.js', 'map.js', 'geography.svg', 'tram.svg', 'logo.svg']:
        shutil.copyfile(WEB / name, DIST / name)
    shutil.copyfile(inter / 'files/inter-latin-wght-normal.woff2', DIST / 'inter.woff2')
    for package, name in [(lucide, 'lucide'), (inter, 'inter')]:
        shutil.copyfile(package / 'LICENSE', DIST / f'{name}-license.txt')
    # Keep a cached script from a previous deployment out of a new release.
    for asset in ['style.css', 'schedule.js', 'app.js', 'map.js']:
        revision = sha256((DIST / asset).read_bytes()).hexdigest()[:12]
        html = html.replace(f'./{asset}"', f'./{asset}?v={revision}"')
    (DIST / 'index.html').write_text(html, encoding='utf-8')
    (DIST / '.nojekyll').touch()


if __name__ == '__main__':
    DIST.mkdir(exist_ok=True)
    write_data()
    write_site()
