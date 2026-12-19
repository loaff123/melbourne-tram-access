# Melbourne trams

[GitHub Pages demo](https://loaff123.github.io/melbourne-tram-access/) · [Platform results CSV](https://loaff123.github.io/melbourne-tram-access/platforms.csv) · [中文说明](#中文说明)

**Which stops still get you to class by 08:45?** On Wednesday 3 March 2027, 94 of 279 platforms have an on-time direct tram to Melbourne University if you arrive at the platform at 08:00. **Removing Route 3 leaves 88.** Six become late. Another 13 lose direct service, but all 13 were already late.

![A Melbourne tram map and the scheduled trip from St Kilda Town Hall](docs/desktop.png)

[After removing Route 3](docs/desktop-removed.png) · [Phone](docs/mobile.png) · [Phone after removal](docs/mobile-removed.png) · [Verification notes](docs/verification.md)

## Follow the change

1. Choose **Remove one route**. Route 3 is the default because an alternative still runs from St Kilda Town Hall, but arrives too late.
2. Select a pink-ringed marker or **Next change**. **Compare trips** shows the original and simulated journeys. Open **Timetable evidence** for trip IDs and stop sequences.
3. Choose **Stop list** to search by street, stop or platform ID. Filter to **Lost on-time trip** for the six affected platforms. Compare any of the eight route removals, including cases with zero losses.
4. Use **中文** to switch language without losing your place. **Reset** restores the opening trip and map while keeping your language. Playback starts on request and can be paused. Use Tab and Enter for controls, arrow keys to pan the focused map, + and − to zoom, and Escape to close a dialog. The list gives keyboard access to every platform.

### St Kilda Town Hall, platform 19115

| Journey | Wait from 08:00 | Board | Ride | Arrive at stop 1 | Outcome |
| --- | ---: | ---: | ---: | ---: | --- |
| Scheduled Route 3 | 2 min | 08:02 | 41 min | **08:43** | 2 min early |
| Route 16 when 3 is removed | 8 min | 08:08 | 49 min | **08:57** | 12 min late |

**Why rank by arrival?** If you miss the 08:02, Route 3 at 08:13 arrives at 08:54, three minutes before Route 16 at 08:08. [Three traces to timetable rows](docs/traces.md) include this counterexample, the still-qualifying Shrine of Remembrance and the loss of service at Caulfield Station.

| Removed route | On time | Late | No direct service | Uncertain | Newly late | Lost on-time trip |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| None | 94 | 185 | 0 | 0 | 0 | 0 |
| 1 | 72 | 185 | 22 | 0 | 0 | 22 |
| **3** | **88** | **178** | **13** | **0** | **6** | **6** |
| 5 | 94 | 174 | 11 | 0 | 0 | 0 |
| 6 | 80 | 169 | 30 | 0 | 0 | 14 |
| 16 | 94 | 142 | 43 | 0 | 0 | 0 |
| 64 | 90 | 164 | 25 | 0 | 4 | 4 |
| 67 | 94 | 154 | 31 | 0 | 0 | 0 |
| 72 | 85 | 152 | 42 | 0 | 0 | 9 |

The first four outcome columns sum to 279 in every row. “Newly late” and “Lost on-time trip” count changes from the baseline. A lost on-time trip can mean a later arrival or no remaining departure.

## What is measured

- **Assumptions** — Be on the exact platform at 08:00 Melbourne time. Board between 08:00 and 10:00 inclusive. Reach [Melbourne University/Swanston St #1](https://transport.vic.gov.au/stop/2214/) by 08:45:00. The [university directions](https://sgeas.unimelb.edu.au/about/contact) identify this stop. Timing ends at either platform 19696 or 19489 under parent 302214. No walking, transfers, live delays or door-to-door estimates.
- **Scheduled baseline** — [tram.py](tram.py) applies calendar additions and cancellations by service date. It maps extended GTFS clocks to local time using Australia/Melbourne, checking the preceding four dates for hours up to 99. The query date must have no clock change. Each regular pickup must precede a regular drop-off on the same trip in stop sequence order. Repeated visits are evaluated separately.
- **Fixed sample** — Count each distinct non-destination boarding stop ID upstream of such a drop-off at any time that day, even if the morning window has no service. Exclude station parents, entrances, platforms only serving the wrong direction and restricted or booking-only calls. Do not merge opposite platforms or stops with equal names.
- **Ranking and gaps** — Select the earliest arrival, breaking ties by departure, route ID, trip ID, boarding and alighting sequences, then service date. Wait plus ride equals total time. Missing times and unsupported frequency services create explicit gaps when they could improve a result. A known on-time trip proves feasibility. A gap that could change the classification gives an uncertain outcome. No such gaps affect this sample.
- **Simulation** — Filter one route out of the original candidates and gaps, keeping every other trip unchanged. No known earliest arrival may improve. This models no replacement services or network response.
- **Cached display** — [build.py](build.py) precomputes all 2,232 comparisons. The CSV repeats the original and replacement evidence for each platform and removal. Time fields use HH:MM:SS, durations use seconds and an absent trip leaves its fields empty. The map uses a local SVG, published platform coordinates and GTFS shapes. Animated movement illustrates the path at a constant, accelerated speed.

## Reproduce

Tested with Python 3.12.14, Node 24.22.3 and pnpm 11.25.0 on Linux with system time-zone data. The schedule pipeline uses only the Python standard library. The checked-in input and background make fresh transit and map downloads unnecessary.

```sh
python3 -m venv .venv
pnpm install --frozen-lockfile
pnpm exec playwright install chromium
pnpm check
pnpm start
```

Open [the local demo](http://localhost:3000/). To use an installed Chromium, skip the browser download and run `CHROMIUM_PATH=/usr/bin/chromium pnpm check`. The following commands run each step separately.

```sh
.venv/bin/python scripts/fetch.py
.venv/bin/python -m unittest discover -s tests -v
pnpm build
.venv/bin/python scripts/audit.py
SCREENSHOTS=1 pnpm test
DEMO_URL=https://loaff123.github.io/melbourne-tram-access/ pnpm test
```

The last command is a signed-out public check after deployment. The local tests use the same project subpath on a temporary test server. The independent SQL audit checks every exported row and map record against GTFS. See [rebuild instructions](docs/source.md) for the optional full archive and [map notes](docs/geography.md) for the optional GIS environment.

### Publish the static build

Build and test first. Publish only the contents of `dist/` at the root of the dedicated `gh-pages` branch. The site uses relative asset paths, `index.html` and `.nojekyll`. Select that branch and `/(root)` in the repository's Pages settings. Keep the source, input extract, tests and screenshots on `main`. [Deployment checks](docs/verification.md) record the tested state.

## Data and reuse

Adapted from [Transport Victoria GTFS Schedule](https://opendata.transport.vic.gov.au/dataset/gtfs-schedule), Department of Transport and Planning, State of Victoria, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retrieved 19 December 2026. The tram ZIP SHA-256 is `934e74d01e083afa71d6317d1fad51ab78a4214d54951c37ca1479ca6e7624b0`. [Source notes](docs/source.md) record the outer and filtered checksums, route IDs, date selection, precise filters and changes. The publisher describes a rolling 30 days, while this tram calendar extends to 21 March. The selected weekday matches a January weekday inside that horizon. Actual service can change.

The project filters the feed, projects coordinates, compares arrivals and renders a bilingual interface. Preserve credit, licence links and modification notices. The background is a simplified rendering of [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) via Geofabrik under ODbL 1.0. Original code and artwork use the [MIT licence](LICENSE). Inter uses the SIL Open Font License 1.1. Lucide uses the ISC and MIT licences. Their notices ship with the demo. The GitHub mark identifies the source link.

## 中文说明

**早上 08:00 在站台等车，哪些站台还能在 08:45 前到达墨尔本大学？** 以墨尔本当地时间 2027 年 3 月 3 日周三为例，279 个站台中有 94 个可准时到达。模拟移除 3 路后，仍有 **88 个**符合条件。6 个站台由准时变为迟到，另有 13 个站台失去直达班次，这 13 个原本就会迟到。

[打开交互地图](https://loaff123.github.io/melbourne-tram-access/) 并点击 **中文**。点击 **移除一条线路**，再选择粉色圆环或 **下一个变化**。**对比班次** 可查原班次、替代班次和时刻表依据。**车站列表** 支持按站名、街道或站台编号搜索、筛选和下载 CSV。切换语言保留当前选择，重置保留语言偏好。

在 St Kilda Town Hall 站台 19115，原本等 2 分钟，08:02 乘坐 3 路，乘车 41 分钟后于 08:43 到达。移除 3 路后，需等 8 分钟乘坐 16 路，乘车 49 分钟，08:57 到达。若错过 08:02 的车，08:13 发车的 3 路比 08:08 发车的 16 路早到 3 分钟。[查看三个站台的原始记录](docs/traces.md)。

**范围与限制**　仅比较 08:00 至 10:00（含两端）发车的直达电车。08:45:00 到达仍算准时。终点为 Melbourne University/Swanston St 1 号站的 19696 或 19489 站台，不含步行、换乘或实时延误。按站台 ID 去重，移除线路后样本不变。时刻表为缓存数据，线路停运为模拟，出发时间及截止时间为假设。缺失时间或不支持的频率服务可能导致数据不足。

**复现与许可**　按上方 Reproduce 命令创建虚拟环境、安装锁定依赖并运行 `pnpm check` 和 `pnpm start`。独立 SQL 核验覆盖 2,232 条对比记录和地图数据。2026 年 12 月 19 日下载的 [Transport Victoria 时刻表](docs/source.md) 按 CC BY 4.0 授权。项目对原数据进行了筛选、坐标投影、计算与可视化。底图来自 [OpenStreetMap 贡献者](docs/geography.md)，适用 ODbL 1.0。复用时请保留署名、许可及修改说明。原创代码和插图采用 MIT 许可。
