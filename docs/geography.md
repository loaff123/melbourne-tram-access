# Melbourne context map

[© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · [Open Database Licence 1.0](https://opendatacommons.org/licenses/odbl/1-0/).

[Geofabrik’s Victoria extract](https://download.geofabrik.de/australia-oceania/australia/victoria/index.html) supplies the background in [geography.svg](../web/geography.svg). The SVG is an offline rendering. Please preserve the visible attribution and licence link when you reuse it. The transformations in [geography.py](../scripts/geography.py) are available to reproduce the selection and adaptation of OpenStreetMap data under ODbL 1.0. The tram schedule, platform locations, track shapes and calculations come independently from [Transport Victoria](source.md).

The source was retrieved on 19 December 2026. The extract header reports data through 18 December 2026 at 21:21:19 UTC.

- File `victoria-261218.osm.pbf`
- Extract SHA-256 `61554f27222a48409bd47767e274a5cce9e3e39dcb7bc124530227b3bc652606`
- SVG SHA-256 `705e0f86cfa0dd183a5c0e349094f01353127979e4bf6585e3a7e9d94bc90aa7` across two independent runs on Linux

## Optional rebuild

The demo builds from the checked-in SVG and does not download a map. To regenerate just this file from the project root using Python 3.12 on Linux, run the following after setting up the project virtual environment.

```sh
.venv/bin/python -m pip install -r requirements-map.txt
mkdir -p data/raw
curl --fail --location --retry 3 --output data/raw/victoria-261218.osm.pbf \
  https://download.geofabrik.de/australia-oceania/australia/victoria/victoria-261218.osm.pbf
.venv/bin/python scripts/geography.py
sha256sum web/geography.svg
```

The script checks the 235 MiB input before reading it. Geofabrik rotates dated files. If this extract expires, keep the existing SVG to reproduce the project. Using a fresh extract requires updating the input filename and digest, checking the rendering and recording its provenance.

## Selection and display

The map covers a 35 × 34.5 km rectangle. A local equirectangular projection maps longitude to `(lon − 144.96) × 88000` and latitude to `(−37.8 − lat) × 111000`, in approximate metres. The SVG and transit overlay share this coordinate system.

The script assembles OSM multipolygons, closes the coastline at the frame and identifies Port Phillip using an offshore point. It includes selected parks, gardens, wooded areas, recreation grounds, golf courses and cemeteries, lakes, rivers and streets. It omits minor land patches, many service lanes, footpaths, tunnel segments and buildings. Simplified boundaries and exaggerated road and river widths help orient readers at city scale. This artwork does not describe accessible paths or walking distances.

## 中文摘要

底图采用 [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright) 提供的数据，遵循 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 许可。复用时请保留署名和许可链接。项目已内置静态 SVG，无需在线地图服务。上方命令仅用于重新制作底图。道路、河流和绿地经过简化，仅供定位。电车站点、线路和时刻表来自维多利亚州交通部门，独立计算。
