"""Build the optional local Melbourne context map from a Geofabrik OSM extract."""

import hashlib
from collections import defaultdict
from pathlib import Path

import osmium
import shapely as geo
from shapely.ops import polygonize

ROOT = Path(__file__).resolve().parents[1]
PBF = ROOT / "data/raw/victoria-261218.osm.pbf"
SVG = ROOT / "web/geography.svg"
CHECKSUM = "61554f27222a48409bd47767e274a5cce9e3e39dcb7bc124530227b3bc652606"

FRAME = geo.box(-15000, -12000, 20000, 22500)
PARKS = {
    "leisure": ("park", "garden", "nature_reserve", "golf_course", "recreation_ground"),
    "landuse": ("recreation_ground", "forest", "grass", "cemetery"),
    "natural": ("wood", "grassland", "scrub"),
}
WATER = {"natural": ("water",), "waterway": ("riverbank",)}
ROADS = {
    "streets": ("residential", "unclassified", "living_street"),
    "collectors": ("tertiary", "secondary_link", "primary_link", "tertiary_link"),
    "arterials": ("primary", "secondary", "trunk", "motorway_link", "trunk_link"),
    "motorways": ("motorway",),
}


def tag_pairs(tags):
    return [(k, v) for k, values in tags.items() for v in values]


def project(lon, lat):
    # Match the GTFS overlay. Positive y is south, as in the SVG viewBox.
    return (lon - 144.96) * 88000, (-37.8 - lat) * 111000


def extract():
    """Read OSM ways with node locations and assembled multipolygon areas."""
    area_pairs = tag_pairs(PARKS) + tag_pairs(WATER)
    road_layer = {value: layer for layer, values in ROADS.items() for value in values}
    line_pairs = [("highway", value) for value in road_layer]
    line_pairs += [("natural", "coastline"), ("waterway", "river")]
    data = (
        osmium.FileProcessor(PBF)
        .with_areas(osmium.filter.TagFilter(*area_pairs))
        .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY | osmium.osm.AREA))
        .with_filter(osmium.filter.TagFilter(*area_pairs, *line_pairs))
    )
    wkb = osmium.geom.WKBFactory()
    layers = defaultdict(list)
    for obj in data:
        tags = obj.tags
        if obj.is_area():
            water = any(tags.get(k) in values for k, values in WATER.items())
            if not water and not any(tags.get(k) in vs for k, vs in PARKS.items()):
                continue
            layer = "water" if water else "parks"
            raw = wkb.create_multipolygon(obj)
        elif tags.get("natural") == "coastline":
            layer = "coast"
            raw = wkb.create_linestring(obj)
        else:
            if tags.get("tunnel") == "yes" or tags.get("area") == "yes":
                continue
            layer = "rivers" if tags.get("waterway") == "river" else road_layer.get(tags.get("highway"))
            if not layer or len(obj.nodes) < 2:
                continue
            # City streets and river reaches are short. Cull distant ways first.
            node = obj.nodes[0]
            if not (144.7 < node.lon < 145.3 and -38.1 < node.lat < -37.6):
                continue
            raw = wkb.create_linestring(obj)

        feature = geo.transform(geo.from_wkb(raw), project, interleaved=False)
        if not FRAME.intersects(feature):
            continue
        if obj.is_area() and not feature.is_valid:
            feature = geo.make_valid(feature)
        if not FRAME.covers(feature):
            feature = feature.intersection(FRAME)
        layers[layer].extend(geo.get_parts(feature))

    # Close the segmented coast against the clipping frame and retain the
    # polygon containing a known open-water point inside Port Phillip.
    edges = geo.union_all(layers.pop("coast") + [FRAME.boundary])
    bay, = [part for part in polygonize(edges) if part.contains(geo.Point(-4000, 14000))]
    assert 65e6 < bay.area < 330e6
    layers["water"].append(bay)
    return layers


def path(coords, close=False):
    """Use relative coordinates in four-metre units for a compact SVG."""
    points = [(round(x / 4), round(y / 4)) for x, y in coords]
    x, y = points[0]
    sections = [f"M{x} {y}l"]
    for xx, yy in points[1:-1] if close else points[1:]:
        if (xx, yy) != (x, y):
            sections.append(f"{xx-x} {yy-y}")
            x, y = xx, yy
    if len(sections) < (3 if close else 2):
        return ""
    return sections[0] + " ".join(sections[1:]) + ("z" if close else "")


def polygons(features, minimum):
    for poly in features:
        if not isinstance(poly, geo.Polygon) or poly.area < minimum:
            continue
        poly = poly.simplify(10)
        # Same nonzero winding across overlapping parks. Holes run clockwise.
        poly = geo.orient_polygons(poly)
        yield path(poly.exterior.coords, True)
        for ring in poly.interiors:
            if geo.Polygon(ring).area > minimum:
                yield path(ring.coords, True)


def lines(features, minimum):
    # Connect ways sharing an endpoint before simplifying to preserve continuity.
    segments = [feature for feature in features if isinstance(feature, geo.LineString)]
    for line in geo.get_parts(geo.line_merge(geo.MultiLineString(segments))):
        if line.length >= minimum:
            yield path(line.simplify(8).coords)


def render(layers):
    def shape(name, segments, style):
        d = "".join(segments)
        print(f"{name:12} {len(layers[name]):>6,} features  {len(d):>8,} bytes")
        return f'<path id="{name}" {style} d="{d}"/>'

    output = [
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="-15000 -12000 35000 34500">',
        '<title>Melbourne • © OpenStreetMap contributors, ODbL 1.0 • https://www.openstreetmap.org/copyright</title>',
        '<rect x="-15000" y="-12000" width="35000" height="34500" fill="#f6f5f0"/>',
        '<g transform="scale(4)" fill="none" stroke-linejoin="round" stroke-linecap="round">',
        shape("parks", polygons(layers["parks"], 13000), 'fill="#dce8d8"'),
        shape("water", polygons(layers["water"], 3000), 'fill="#b9dae8"'),
        shape("rivers", lines(layers["rivers"], 0), 'stroke="#b9dae8" stroke-width="14"'),
        shape("streets", lines(layers["streets"], 80), 'stroke="#ffffff" stroke-width="4"'),
        shape("collectors", lines(layers["collectors"], 20), 'stroke="#ffffff" stroke-width="6"'),
        "<defs>",
        shape("arterials", lines(layers["arterials"], 0), ""),
        shape("motorways", lines(layers["motorways"], 0), ""),
        "</defs>",
        '<use xlink:href="#arterials" stroke="#e5e1d6" stroke-width="12"/>',
        '<use xlink:href="#motorways" stroke="#e5e1d6" stroke-width="16"/>',
        '<use xlink:href="#arterials" stroke="#fff" stroke-width="8"/>',
        '<use xlink:href="#motorways" stroke="#fff" stroke-width="11"/>',
        "</g></svg>",
    ]
    return "\n".join(output) + "\n"


if __name__ == "__main__":
    with PBF.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != CHECKSUM:
            raise SystemExit("Unexpected Victoria extract. See docs/geography.md.")
    SVG.parent.mkdir(exist_ok=True)
    SVG.write_text(render(extract()), encoding="utf-8")
