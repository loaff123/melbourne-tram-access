"""Direct, scheduled, same-trip access to a Melbourne destination group.

Every reported departure/arrival is elapsed seconds from local midnight of
the selected civil date. The analysis date is an ordinary non-DST-change day.
"""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from functools import lru_cache
import csv
from io import TextIOWrapper
from zipfile import ZipFile
from zoneinfo import ZoneInfo

MELBOURNE = ZoneInfo("Australia/Melbourne")
START, END, DEADLINE = 8 * 3600, 10 * 3600, 8 * 3600 + 45 * 60
DAY = 86400
LAST_CLOCK = 100 * 3600 - 1
WEEK = "monday tuesday wednesday thursday friday saturday sunday".split()
Row = dict[str, str]


@dataclass(frozen=True, slots=True)
class Trip:
    route_id: str
    trip_id: str
    service_id: str
    service_date: str
    stop_id: str
    sequence: int
    destination_id: str
    destination_sequence: int
    departure: int
    arrival: int
    shape_id: str

    def order(self):
        return (self.arrival, self.departure, self.route_id, self.trip_id,
                self.sequence, self.destination_sequence, self.service_date)


@dataclass(frozen=True)
class Result:
    status: str
    trip: Trip | None
    gaps: tuple[str, ...]


@dataclass
class Report:
    stops: dict[str, Row]
    destinations: dict[str, Row]
    routes: dict[str, Row]
    shapes: dict[str, set[str]]
    results: dict[str | None, dict[str, Result]]


def rows(path, table, *, optional=False, trip_ids=None):
    """Read a zipped GTFS table. Filter early on the large stop_times table."""
    name = table + ".txt"
    with ZipFile(path) as feed:
        if optional and name not in feed.namelist():
            return
        with feed.open(name) as raw, TextIOWrapper(raw, encoding="utf-8-sig", newline="") as text:
            reader = csv.reader(text)
            fields = next(reader)
            if trip_ids is not None:
                column = fields.index("trip_id")
            for row in reader:
                if row and (trip_ids is None or row[column] in trip_ids):
                    yield dict(zip(fields, row, strict=True))


def service_days(path, day):
    """Resolve calendar exceptions independently for each possible service day."""
    calendar = list(rows(path, "calendar", optional=True))
    exceptions = list(rows(path, "calendar_dates", optional=True))
    anchor = datetime.combine(day, time(), MELBOURNE)
    if anchor.utcoffset() != datetime.combine(day, time.max, MELBOURNE).utcoffset():
        raise ValueError("Select a date without a local clock change")
    active = defaultdict(list)
    # A GTFS H:MM:SS or HH:MM:SS clock can spill up to four dates ahead.
    for back in range(1 + LAST_CLOCK // DAY):
        service = day - timedelta(days=back)
        key = service.strftime("%Y%m%d")
        ids = {r["service_id"] for r in calendar
               if r["start_date"] <= key <= r["end_date"] and r[WEEK[service.weekday()]] == "1"}
        for r in exceptions:
            if r["date"] == key:
                if r["exception_type"] == "1":
                    ids.add(r["service_id"])
                elif r["exception_type"] == "2":
                    ids.discard(r["service_id"])
        # GTFS day zero is local noon minus twelve elapsed hours.
        noon = datetime.combine(service, time(12), MELBOURNE)
        offset = int(noon.timestamp() - 43200 - anchor.timestamp())
        for service_id in ids:
            active[service_id].append((service.isoformat(), offset))
    return active


@lru_cache(maxsize=16384)
def seconds(value):
    if not value:
        return None
    h, m, s = map(int, value.split(":"))
    if not (0 <= h <= 99 and 0 <= m < 60 and 0 <= s < 60):
        raise ValueError(f"Invalid GTFS clock {value}")
    return h * 3600 + m * 60 + s


@dataclass(frozen=True, slots=True)
class Call:
    stop: str
    sequence: int
    arrival: int | None
    departure: int | None
    pickup: bool
    drop: bool


def calls_by_trip(path, trips):
    calls = defaultdict(list)
    for r in rows(path, "stop_times", trip_ids=trips):
        calls[r["trip_id"]].append(Call(
            r["stop_id"], int(r["stop_sequence"]), seconds(r["arrival_time"]),
            seconds(r["departure_time"]), r.get("pickup_type", "") in ("", "0"),
            r.get("drop_off_type", "") in ("", "0"),
        ))
    for visits in calls.values():
        visits.sort(key=lambda v: v.sequence)
    return calls


@dataclass(frozen=True)
class Gap:
    route_id: str
    earliest_possible: int
    reason: str


def departure_bounds(visits, index, frequencies):
    """Yield possible departure intervals, never interpolate missing times."""
    departure = visits[index].departure
    if frequencies:
        first = visits[0].departure
        for start, end in frequencies:
            if departure is None or first is None:
                yield start, LAST_CLOCK
            else:
                delta = departure - first
                yield start + delta, end - 1 + delta
    elif departure is None:
        # A missing call sandwiched between two pre-window calls cannot help.
        before = [v.departure for v in visits[:index]] + [v.arrival for v in visits[:index + 1]]
        after = [t for v in visits[index + 1:] for t in (v.arrival, v.departure)]
        yield (max((t for t in before if t is not None), default=0),
               min((t for t in after if t is not None), default=LAST_CLOCK))
    else:
        yield departure, departure


def consider(choices, gaps, trip, service, src, dst, offset, first, frequency):
    """Record evidence or a conservative lower bound on an unknown arrival."""
    route = trip["route_id"]
    if frequency:
        ride = 0 if None in (src.departure, dst.arrival) else max(0, dst.arrival - src.departure)
        gaps.append(Gap(route, first + ride, "frequency"))
        return
    if src.departure is None:
        bound = first if dst.arrival is None else dst.arrival + offset
        gaps.append(Gap(route, bound, "missing_departure"))
    if dst.arrival is None:
        gaps.append(Gap(route, first, "missing_arrival"))
    if src.departure is None or dst.arrival is None:
        return
    if dst.arrival < src.departure:
        gaps.append(Gap(route, first, "invalid_order"))
        return
    choices.append(Trip(route, trip["trip_id"], trip["service_id"], service, src.stop,
                        src.sequence, dst.stop, dst.sequence, src.departure + offset,
                        dst.arrival + offset, trip.get("shape_id", "")))


def choose(choices, gaps, removed):
    """Removal filters both observed trips and holes in the timetable."""
    best = min((t for t in choices if t.route_id != removed), key=Trip.order, default=None)
    relevant = [g for g in gaps if g.route_id != removed
                and (best is None or g.earliest_possible < best.arrival)]
    if best and best.arrival <= DEADLINE:
        status = "on_time"  # A known qualifying ride proves feasibility.
    elif any(best is None or g.earliest_possible <= DEADLINE for g in relevant):
        status = "uncertain"
    else:
        status = "late" if best else "no_service"
    return Result(status, best, tuple(sorted({g.reason for g in relevant})))


def direct_pairs(visits, stops, destinations):
    """Pair actual visit occurrences. Either stop_id may repeat in a loop."""
    for dst in visits:
        if not dst.drop or dst.stop not in destinations:
            continue
        for i, src in enumerate(visits):
            if src.sequence >= dst.sequence:
                break
            if src.pickup and src.stop in stops and src.stop not in destinations:
                yield i, src, dst


def analyse(path, local_date, destination_ids):
    """Freeze all-day upstream platforms, then re-query after each deletion."""
    services = service_days(path, date.fromisoformat(local_date))
    stops = {r["stop_id"]: r for r in rows(path, "stops")
             if r.get("location_type", "") in ("", "0")}
    destinations = {s: stops[s] for s in destination_ids}
    routes = {r["route_id"]: r for r in rows(path, "routes") if r["route_type"] == "0"}
    trips = {r["trip_id"]: r for r in rows(path, "trips")
             if r["service_id"] in services and r["route_id"] in routes}
    frequencies = defaultdict(list)
    for r in rows(path, "frequencies", optional=True):
        frequencies[r["trip_id"]].append((seconds(r["start_time"]), seconds(r["end_time"])))

    sample, used = set(), set()
    shapes, choices, gaps = defaultdict(set), defaultdict(list), defaultdict(list)
    for trip_id, visits in calls_by_trip(path, trips).items():
        trip = trips[trip_id]
        route = trip["route_id"]
        pattern = frequencies.get(trip_id)
        for i, src, dst in direct_pairs(visits, stops, destinations):
            for low, high in departure_bounds(visits, i, pattern):
                for service, offset in services[trip["service_id"]]:
                    if low + offset >= DAY or high + offset < 0:
                        continue
                    sample.add(src.stop)
                    used.add(route)
                    if trip.get("shape_id"):
                        shapes[route].add(trip["shape_id"])
                    if low + offset <= END and high + offset >= START:
                        consider(choices[src.stop], gaps[src.stop], trip, service,
                                 src, dst, offset, max(START, low + offset), pattern)

    platforms = {s: stops[s] for s in sorted(sample)}
    active = {r: routes[r] for r in sorted(used)}
    results = {}
    for removed in [None, *active]:
        results[removed] = {s: choose(choices[s], gaps[s], removed) for s in platforms}
        for s, result in results[removed].items():
            baseline = results[None][s].trip
            if result.trip and (not baseline or result.trip.arrival < baseline.arrival):
                raise AssertionError(f"Removing {removed} improved arrival at {s}")
    return Report(platforms, destinations, active, dict(shapes), results)
