# Source and scope

## Attribution and reuse

Adapted from [GTFS Schedule, Transport Victoria](https://opendata.transport.vic.gov.au/dataset/gtfs-schedule), Department of Transport and Planning, State of Victoria, Australia. The [catalogue metadata](https://opendata.transport.vic.gov.au/api/3/action/package_show?id=gtfs-schedule) identifies the creator and the [Creative Commons Attribution 4.0 International licence](https://creativecommons.org/licenses/by/4.0/). Credit the source, link the licence and identify your changes when reusing the data. The department has not endorsed this analysis.

The project filters the metropolitan tram timetable, groups the university platforms, calculates travel times, simulates route removals and renders a simplified map from the published coordinates and paths. The department cautions that route paths can differ from road operations.

## Snapshot

Downloaded the [official ZIP](https://opendata.transport.vic.gov.au/dataset/3f4e292e-7f8a-4ffe-831f-1953be0fe448/resource/8af7737c-5c9e-4022-aa98-911aa04370a7/download/gtfs.zip) on **19 December 2026 at 09:06 UTC** (20:06 Melbourne). HTTP Last-Modified was 18 December 2026 at 13:02:11 UTC. The publisher's folder 3 contains metropolitan trams.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| Publisher's `gtfs.zip` | 291,311,164 | `22cda7fdc30897adf1f1570df1c10e94eea5271c134299fb9e398bab25a12187` |
| Inner `3/google_transit.zip` | 44,626,626 | `934e74d01e083afa71d6317d1fad51ab78a4214d54951c37ca1479ca6e7624b0` |
| Bundled [tram-day.zip](../data/tram-day.zip) | 1,870,646 | `aa12d0f27058a0b6f0c444aed11551c0757825d968e059bc487ab2c7c82213c2` |

## Why Wednesday 3 March 2027

This is an ordinary Wednesday in the first week of [Semester 1 at the University of Melbourne](https://www.unimelb.edu.au/dates/semester-dates?queries_year_fquery=next_year) in 2027. It falls outside [Victorian public holidays](https://business.vic.gov.au/business-information/public-holidays/victorian-public-holidays-2027). The agency time zone is `Australia/Melbourne`. The offset stays at AEDT (UTC+11) for at least four weeks on either side of the study day.

**Coverage caveat.** The catalogue describes a rolling 30-day horizon and warns that some schedules can be incomplete. The actual tram archive has service dates from 17 December 2026 through 21 March 2027. Its Monday–Thursday service `T5_9` runs from 27 January through 7 March, including both Tuesday 2 and Wednesday 3 March. The analysis measures the published timetable for this date. It cannot establish what will actually run.

As a cross-check inside the stated 30-day horizon, Wednesday 13 January 2027 uses `T5_8`. All 5,044 trips match the March weekday timetable as a multiset of route, direction, headsign and ordered stop calls including times, sequences, pickup and drop-off. The comparison ignores identifiers that change between service periods and shape distances. The rebuild repeats this check on the original tram archive.

## Study extract

Only `T5_9` is active on both relevant dates. There are no exceptions in `calendar_dates.txt` and no `frequencies.txt` in this snapshot. The latest departure across the full tram feed is 28:32:00, so no earlier service day can contribute. The extract keeps every trip on those two dates, including both directions and after-midnight calls.

| Table | Retained records |
| --- | --- |
| `trips.txt` | 5,044 trips from all 24 routes on that service |
| `stop_times.txt` | 232,760 calls for those trips |
| `shapes.txt` | 24,416 points for the 117 referenced shapes |
| All remaining tables | Entire files, including 2,535 stops and parent records, 24 routes, calendar and exceptions |

Rows remain byte-for-byte in source order. Line numbers in the three filtered tables change. To locate a call in either archive, match `trip_id` and `stop_sequence`. The full calendar remains for inspection, but trip rows for unrelated dates have been removed. Use this extract only for the study date.

## University destination

[Transport Victoria's stop 2214](https://transport.vic.gov.au/stop/2214/) is **Melbourne University/Swanston St #1**. The university's [directions to Parkville](https://sgeas.unimelb.edu.au/about/contact) identify Swanston Street tram stop 1 as a place to alight for campus. The destination is the pair of child platforms of `302214` in `stops.txt`. Line numbers below count the header as line 1.

| GTFS stop ID | Line | Latitude | Longitude | Role |
| --- | ---: | ---: | ---: | --- |
| `19489` | 971 | −37.79920679 | 144.96421725 | Arrival platform |
| `19696` | 1,041 | −37.79881947 | 144.96422789 | Arrival platform |
| `302214` | 1,538 | −37.79899042 | 144.96421184 | Parent station only |

The measured trip ends at the scheduled arrival at either child after boarding. The walk to a classroom is excluded. A trip beginning at the destination only counts if it has a later valid destination call after the passenger boards.

The eight active tram route IDs with an upstream boarding and a permitted alighting at the group are `aus:vic:vic-03-1:`, `aus:vic:vic-03-3:`, `aus:vic:vic-03-5:`, `aus:vic:vic-03-6:`, `aus:vic:vic-03-16:`, `aus:vic:vic-03-64:`, `aus:vic:vic-03-67:` and `aus:vic:vic-03-72:`. The trailing colon is part of each ID.

## Reproduce and verify the extract

Run from the project root with Python 3.11 or later. The first command verifies the bundled input entirely offline. The second is optional and rebuilds only from the exact original feed.

```sh
.venv/bin/python scripts/fetch.py
.venv/bin/python scripts/fetch.py --rebuild
```

The rebuild reads `data/raw/tram.zip` (the inner ZIP), then falls back to `data/raw/gtfs.zip`, then the publisher's rolling URL. It checks the raw file against the recorded SHA-256 before extraction. A later release at that URL will fail the hash check and leave the bundled extract intact. Publication of a permanent upstream archive for this version was not verified.

The offline check hashes the uncompressed tables so changes to ZIP compression do not affect validation. In sorted filename order it hashes each filename in UTF-8, a zero byte and the 32-byte SHA-256 digest of the table, accumulating a single SHA-256 digest across all entries. The expected value is `9ce3b3f508318c1b24ece79822697527964824418c9cb55573c5e62703ed4704`.

## 中文摘要

本项目使用维多利亚州交通与规划厅于 2026 年 12 月发布的 [Transport Victoria GTFS 静态时刻表](https://opendata.transport.vic.gov.au/dataset/gtfs-schedule)，遵循 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.zh-hans) 许可。复用时请保留署名、许可链接及修改说明。项目筛选了大墨尔本地区的电车班次，合并目的地站台，计算直达时间，模拟撤除单条线路，并简化地图上的轨迹。

分析日期为墨尔本当地时间 2027 年 3 月 3 日（星期三）。数据目录说明通常覆盖滚动的 30 天，本次电车日历实际延伸至 3 月 21 日。3 月 3 日的 5,044 个班次与 30 天内的 1 月 13 日逐一核对，线路、方向、停靠顺序与时刻一致。结果仅反映这份快照中的计划班次。到达时间以 Swanston 街墨尔本大学 1 号站的任一站台（`19489` 或 `19696`）为准，不计下车后的步行时间。
