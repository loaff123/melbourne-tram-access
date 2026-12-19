"""Rebuild or verify the compact study extract. No download is needed to run the demo."""
import argparse
import csv
from collections import Counter, defaultdict
from hashlib import file_digest, sha256
from io import BytesIO, TextIOWrapper
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

DATA = Path(__file__).resolve().parents[1] / "data"
RAW = DATA / "raw"
EXTRACT = DATA / "tram-day.zip"
URL = (
    "https://opendata.transport.vic.gov.au/dataset/3f4e292e-7f8a-4ffe-831f-1953be0fe448/"
    "resource/8af7737c-5c9e-4022-aa98-911aa04370a7/download/gtfs.zip"
)
OUTER_SHA = "22cda7fdc30897adf1f1570df1c10e94eea5271c134299fb9e398bab25a12187"
TRAM_SHA = "934e74d01e083afa71d6317d1fad51ab78a4214d54951c37ca1479ca6e7624b0"
TABLES_SHA = "9ce3b3f508318c1b24ece79822697527964824418c9cb55573c5e62703ed4704"
# Both the study day and the previous service day have this one service ID.
# This pre-filter applies only to the exact pinned file. See docs/source.md.
SERVICE = "T5_9"
JANUARY = "T5_8"


def verify_file(path, expected):
    with path.open("rb") as stream:
        actual = file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise SystemExit(
            f"Expected {expected} for {path.name}, got {actual}. "
            "The source may have rotated. Use the bundled extract."
        )


def verify_tables(path):
    # Verify table contents separately from ZIP metadata and zlib implementation.
    digest = sha256()
    with ZipFile(path) as archive:
        for name in sorted(archive.namelist()):
            digest.update(name.encode() + b"\0")
            digest.update(sha256(archive.read(name)).digest())
    actual = digest.hexdigest()
    if actual != TABLES_SHA:
        raise SystemExit(f"Unexpected digest of filtered GTFS tables: {actual}")
    print(f"Verified {path.name} (tables SHA-256 {actual})")


def get_trams(temp):
    source = RAW / "tram.zip"
    if not source.exists():
        outer = RAW / "gtfs.zip"
        if not outer.exists():
            print(f"Downloading {URL}")
            outer = temp / "gtfs.zip"
            with urlopen(URL, timeout=120) as response, outer.open("wb") as out:
                copyfileobj(response, out)
        verify_file(outer, OUTER_SHA)
        with ZipFile(outer) as archive:
            candidate = temp / "tram.zip"
            candidate.write_bytes(archive.read("3/google_transit.zip"))
        verify_file(candidate, TRAM_SHA)
        candidate.replace(source)
    verify_file(source, TRAM_SHA)
    return source


def audit_coverage(source):
    """Check spillover bounds and compare the weekday schedule to 13 January."""
    with ZipFile(source) as archive:
        with archive.open("trips.txt") as stream:
            trips = {
                row["trip_id"]: (row["service_id"], row["route_id"],
                                 row["direction_id"], row["trip_headsign"])
                for row in csv.DictReader(TextIOWrapper(stream, encoding="utf-8-sig"))
                if row["service_id"] in (SERVICE, JANUARY)
            }
        latest = 0
        calls = defaultdict(list)
        with archive.open("stop_times.txt") as stream:
            rows = csv.reader(TextIOWrapper(stream, encoding="utf-8-sig"))
            next(rows)
            for row in rows:
                # Include every service to rule out departures two or more days later.
                latest = max(latest, int(row[2].split(":")[0]))
                if row[0] in trips:
                    calls[row[0]].append(tuple(row[1:-1]))  # omit ID and shape distance
    if latest >= 48 or len(calls) != len(trips):
        raise SystemExit("Recheck spillover and stop-time coverage before extracting.")
    patterns = defaultdict(Counter)
    for trip_id, (service, route, direction, headsign) in trips.items():
        patterns[service][route, direction, headsign, tuple(calls[trip_id])] += 1
    if patterns[SERVICE] != patterns[JANUARY]:
        raise SystemExit("January and March weekday schedules differ.")
    print(f"Matched {patterns[SERVICE].total()} trip patterns including repeats.")


def subset(archive, name, ids):
    # In this checksum-pinned source the first column is always a quoted ID,
    # with no embedded commas or line breaks. Preserve the entire row verbatim.
    wanted = {f'"{value}"'.encode() for value in ids}
    with archive.open(name) as source:
        out = BytesIO()
        out.write(next(source))
        for line in source:
            if line.partition(b",")[0] in wanted:
                out.write(line)
        return out.getvalue()


def compact(source, dest):
    with ZipFile(source) as archive, ZipFile(dest, "w") as result:
        trips = archive.read("trips.txt").splitlines(keepends=True)
        retained = [trips[0]]
        trip_ids, shape_ids = set(), set()
        for line in trips[1:]:
            _, service, trip, shape, *_ = next(csv.reader([line.decode()]))
            if service == SERVICE:
                retained.append(line)
                trip_ids.add(trip)
                shape_ids.add(shape)
        tables = {
            "trips.txt": b"".join(retained),
            "stop_times.txt": subset(archive, "stop_times.txt", trip_ids),
            "shapes.txt": subset(archive, "shapes.txt", shape_ids),
        }
        for name in sorted(archive.namelist()):
            content = tables[name] if name in tables else archive.read(name)
            # Fixed ZIP timestamp and permissions keep generation reproducible.
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            result.writestr(entry, content, compress_type=ZIP_DEFLATED, compresslevel=9)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild", action="store_true", help="Use a raw copy or fetch the pinned feed")
    args = parser.parse_args()
    if args.rebuild:
        RAW.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=RAW) as directory:
            temp = Path(directory)
            staged = temp / EXTRACT.name
            source = get_trams(temp)
            audit_coverage(source)
            compact(source, staged)
            verify_tables(staged)
            staged.replace(EXTRACT)
    else:
        verify_tables(EXTRACT)


if __name__ == "__main__":
    main()
