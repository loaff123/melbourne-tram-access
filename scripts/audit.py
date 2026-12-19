"""Independently check the study CSV with a SQL self-join of scheduled calls."""

import argparse
import csv
import json
import math
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime
from io import TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
REMOVE = "aus:vic:vic-03-3:"
TRACE = ("19115", "19679", "18457")


def check(value, message):
    if not value:
        raise ValueError(message)


def rows(source, name):
    with TextIOWrapper(source.open(name + ".txt"), encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def load(db, source):
    """Check what makes a simpler independent calculation valid for this feed."""
    check("frequencies.txt" not in source.namelist(), "Unexpected frequency data")
    check(not list(rows(source, "calendar_dates")), "Unexpected calendar exceptions")
    for date, weekday in [("20270302", "tuesday"), ("20270303", "wednesday")]:
        active = {
            r["service_id"] for r in rows(source, "calendar")
            if r["start_date"] <= date <= r["end_date"] and r[weekday] == "1"
        }
        check(active == {"T5_9"}, f"Unexpected service on {date}")

    trips = {r["trip_id"]: (r["route_id"], r["shape_id"])
             for r in rows(source, "trips") if r["service_id"] == "T5_9"}
    db.execute("CREATE TABLE trips (trip TEXT PRIMARY KEY, route TEXT, shape TEXT)")
    db.executemany("INSERT INTO trips VALUES (?,?,?)", ((k, *v) for k, v in trips.items()))
    db.execute("""CREATE TABLE calls (
        trip TEXT, seq INTEGER, stop TEXT, arr TEXT, dep TEXT, PRIMARY KEY(trip, seq)
    ) WITHOUT ROWID""")

    def calls():
        with TextIOWrapper(source.open("stop_times.txt"), encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream)
            check(next(reader)[:8] == [
                "trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence",
                "stop_headsign", "pickup_type", "drop_off_type"
            ], "Unexpected stop_times fields")
            for trip, arr, dep, stop, seq, _, pickup, drop, *_ in reader:
                if dep >= "32:00:00":
                    raise ValueError(f"Unexpected spillover on {trip}")
                if trip in trips:
                    check(pickup == drop == "0", f"Unexpected restriction on {trip}")
                    # HH:MM:SS strings sort chronologically. No trip from Tuesday
                    # reaches Wednesday's window. The full-day service repeats.
                    check(len(arr) == len(dep) == 8 and "00:00:00" <= arr <= dep < "32:00:00",
                          f"Unsupported clock values on {trip}")
                    yield trip, int(seq), stop, arr, dep

    db.executemany("INSERT INTO calls VALUES (?,?,?,?,?)", calls())
    check(db.execute("SELECT count(*), count(DISTINCT trip) FROM calls").fetchone()
          == (232760, 5044), "Unexpected size of active service")
    return {r["stop_id"]: r for r in rows(source, "stops")}


def direct_rides(db):
    """Keep the same set of origins even when no departure fits the window."""
    result = defaultdict(list)
    for row in db.execute("""
        SELECT b.stop, d.arr, b.dep, t.route, b.trip, b.seq, d.stop, d.seq, t.shape
        FROM calls d JOIN calls b ON b.trip=d.trip AND b.seq<d.seq
        JOIN trips t ON b.trip=t.trip
        WHERE d.stop IN ('19489','19696') AND b.stop NOT IN ('19489','19696')
        ORDER BY d.arr, b.dep, t.route, b.trip, b.seq, d.seq
    """):
        choices = result[row[0]]
        if "08:00:00" <= row[2] <= "10:00:00":
            choices.append(row[1:])
    return result


def evidence(rides, skip=None):
    best = next((r for r in rides if r[2] != skip), None)
    if best is None:
        return dict(status="no_service", departure="", arrival="", route_id="", trip_id="",
                    service_date="", sequence="", destination_id="", destination_sequence="",
                    wait_s="", ride_s="", service_id="", gaps="", shape_id="")
    arrival, departure, route, trip, seq, destination, end, shape = best
    board = datetime.strptime(departure, "%H:%M:%S")
    alight = datetime.strptime(arrival, "%H:%M:%S")
    start = board.replace(hour=8, minute=0, second=0)
    check(alight >= board, f"Negative ride time on {trip}")
    return dict(status="on_time" if arrival <= "08:45:00" else "late",
                departure=departure, arrival=arrival, route_id=route, trip_id=trip,
                service_date="2027-03-03", sequence=seq, destination_id=destination,
                destination_sequence=end, wait_s=(board - start).seconds,
                ride_s=(alight - board).seconds, service_id="T5_9", gaps="", shape_id=shape)


def map_data(stops, rides, routes, path):
    script = path.read_text(encoding="utf-8").strip()
    data = json.loads(script.removeprefix("const schedule = ").removesuffix(";"))
    check(data["date"] == "2027-03-03" and set(data["routes"]) == routes, "Wrong map scenarios")
    markers = {m["id"]: m for m in data["stops"]}
    check(len(data["stops"]) == len(rides) and markers.keys() == rides.keys(), "Map sample drift")
    destinations = data["destination"]
    check(set(destinations) == {"19489", "19696"}, "Wrong destination group")
    for sid in [*markers, *destinations]:
        raw = stops[sid]
        x, y = destinations[sid] if sid in destinations else markers[sid]["point"]
        # Invert the projection, allowing half a metre of rounding on each axis.
        check(abs(144.96 + x / 88000 - float(raw["stop_lon"])) <= 0.51 / 88000 and
              abs(-37.8 - y / 111000 - float(raw["stop_lat"])) <= 0.51 / 111000,
              f"Wrong map position {sid}")
    for sid, m in markers.items():
        check(m["name"] == stops[sid]["stop_name"] and m["without"].keys() <= routes,
              f"Wrong marker details {sid}")
        for record in (m["base"], *m["without"].values()):
            if record["status"] == "no_service":
                continue
            track = data["tracks"][record["shape_id"]]
            check(min(math.dist(m["point"], p) for p in track) <= 20 and
                  math.dist(destinations[record["destination_id"]], track[-1]) <= 20,
                  f"GTFS shape does not reach both platforms for {record['trip_id']}")
    return markers


def audit(stops, rides, path):
    routes = {r[2] for choices in rides.values() for r in choices}
    expected = {(s, route) for s in rides for route in routes}
    check(len(rides) == 279 and len(routes) == 8, "Unexpected sample size")
    markers = map_data(stops, rides, routes, path.with_name("schedule.js"))
    counts = defaultdict(Counter)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            s, route = key = row["stop_id"], row["removed_route_id"]
            check(key in expected, f"Unexpected or duplicate CSV key {key}")
            expected.remove(key)
            stop = stops[s]
            check(stop["location_type"] in ("", "0") and row["stop_name"] == stop["stop_name"],
                  f"Wrong platform {key}")
            for field, coord in [("latitude", "stop_lat"), ("longitude", "stop_lon")]:
                check(abs(float(stop[coord]) - float(row[field])) < 1e-6, f"Wrong {field} {key}")
            before, after = evidence(rides[s]), evidence(rides[s], route)
            original = markers[s]["base"]
            simulated = markers[s]["without"].get(route, original)
            for side, values, mapped in [("before", before, original), ("after", after, simulated)]:
                for field, value in values.items():
                    actual = row[f"{side}_{field}"]
                    check(str(mapped.get(field, "")) == actual, f"Map/CSV mismatch {key} {side} {field}")
                    check(actual == str(value), f"{key} {side} {field}: {actual!r} != {value!r}")
            counts[route][before["status"], after["status"]] += 1
    check(not expected, f"Missing {len(expected)} comparison rows")
    check(counts[REMOVE] == {("on_time", "on_time"): 88, ("on_time", "late"): 6,
                             ("late", "late"): 172, ("late", "no_service"): 13},
          "Unexpected route 3 outcome")
    print(f"Matched {len(rides)} platforms × {len(routes)} routes in the CSV and map data.")
    print("Route 3 transitions", dict(counts[REMOVE]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", action="store_true", help="Read data/raw/tram.zip instead")
    parser.add_argument("--csv", type=Path, default=ROOT / "dist/platforms.csv",
                        help="CSV beside the generated schedule.js")
    args = parser.parse_args()
    path = ROOT / ("data/raw/tram.zip" if args.raw else "data/tram-day.zip")
    with ZipFile(path) as source, closing(sqlite3.connect(":memory:")) as db:
        stops = load(db, source)
        rides = direct_rides(db)
    audit(stops, rides, args.csv)
    for s in TRACE:
        print(s, stops[s]["stop_name"], len(rides[s]), "choices")
        print("  With all routes", rides[s][0])
        print("  Without route 3", next((r for r in rides[s] if r[2] != REMOVE), None))
    later = [r for r in rides["19115"] if r[1] > "08:02:00"]
    check(later[0][:2] == ("08:54:00", "08:13:00") and
          min(later, key=lambda r: r[1])[:2] == ("08:57:00", "08:08:00"),
          "Expected a later departure to win at St Kilda Town Hall")


if __name__ == "__main__":
    main()
