# Three checks against the timetable

**Six of the 94 on-time platforms become late if Route 3 is removed.** At St Kilda Town Hall the earliest arrival slips from 08:43 to 08:57. The sample stays at 279 platforms. The 13 platforms losing their only direct service were all late to begin with.

| With all routes | Still on time | Late without 3 | No direct service without 3 | Uncertain | Total |
|---|---:|---:|---:|---:|---:|
| On time | 88 | 6 | 0 | 0 | 94 |
| Late | 0 | 172 | 13 | 0 | 185 |
| Total | 88 | 178 | 13 | 0 | 279 |

## Follow a trip from the map to the feed

In the exported CSV, filter `removed_route_id` to `aus:vic:vic-03-3:` and look up the `stop_id` below. In the [bundled GTFS extract](../data/tram-day.zip), `calendar.txt` line 21 includes Wednesday 3 March 2027 in service `T5_9`. There are no calendar exceptions. Each journey below ends at the Melbourne University/Swanston St #1 platform `19696` (`stops.txt` line 1041). The query also accepts `19489` in the same station group. All times are local. The walk to class is excluded.

| Boarding platform | ID | `stops.txt` line | Eligible direct trips 08:00–10:00 | After removal |
|---|---:|---:|---:|---:|
| St Kilda Town Hall/Carlisle St #36 | 19115 | 770 | 21 | 10 |
| Shrine of Remembrance/St Kilda Rd #19 | 19679 | 1030 | 77 | 66 |
| Caulfield Station/Derby Rd #57 | 18457 | 406 | 10 | 0 |

The line numbers below count the header as line 1. Each pair gives **bundled extract / original tram archive**. Join on the whole `trip_id`. Each boarding has `pickup_type=0` and each later university call has `drop_off_type=0`.

| Platform | Route | `trip_id` | `trips.txt` | Board at sequence | `stop_times.txt` | Arrive at sequence | `stop_times.txt` |
|---|---:|---|---:|---|---:|---|---:|
| 19115 | 3 | `03-3--74-T5-146658786` | 1474 / 41041 | 08:02 at 25 | 71601 / 1987833 | 08:43 at 51 | 71627 / 1987859 |
| 19115 | 16 | `03-16--74-T5-146660454` | 936 / 27753 | 08:08 at 45 | 33324 / 1188134 | 08:57 at 76 | 33355 / 1188165 |
| 19679 | 3 | `03-3--74-T5-146658915` | 1560 / 41127 | 08:01 at 41 | 75631 / 1991863 | 08:21 at 51 | 75641 / 1991873 |
| 19679 | 64 | `03-64--74-T5-146658609` | 3306 / 87143 | 08:02 at 44 | 132418 / 3587914 | 08:22 at 54 | 132428 / 3587924 |
| 18457 | 3 | `03-3--74-T5-146658784` | 1472 / 41039 | 08:02 at 7 | 71481 / 1987713 | 09:04 at 51 | 71525 / 1987757 |

- **St Kilda Town Hall** starts with 2 minutes waiting and 41 riding. The replacement takes 8 minutes waiting and 49 riding. Starting at 08:00 gives 08:43 and 08:57, a 14-minute difference. The replacement misses 08:45 by 12 minutes.
- **Shrine of Remembrance** has a one-minute longer wait on Route 64. The ride still takes 20 minutes and arrival at 08:22 clears the deadline.
- **Caulfield Station** has a 2-minute wait and a 62-minute ride. All 10 eligible trips use Route 3. After removal there is no direct departure in the window from this particular platform.

### A real counterexample to taking the next tram

Suppose you miss the 08:02 at St Kilda Town Hall. The 08:08 Route 16 gets there at 08:57. The 08:13 Route 3 gets there **three minutes earlier**, at 08:54. Check `03-3--74-T5-146658923` on `trips.txt` line 1568 / 41135 and `stop_times.txt` lines 76023 / 1992255 and 76049 / 1992281. Either trip would miss the deadline. This example tests the choice of trip and leaves the main 08:00 assumption unchanged.

## Repeat the cross-check

After building the site, run `.venv/bin/python scripts/audit.py`. An independent in-memory SQLite query joins every boarding to a later call on the same trip and ranks the results by arrival. It checks the service dates and the feed conditions that permit this simpler calculation, then matches all 2,232 platform/removal pairs against `dist/platforms.csv`, including waits, ride durations, platform coordinates, sequences, statuses, shape IDs and trip identifiers. It compares these records to the map data in `dist/schedule.js`, reverses the map projection to verify every marker and checks that each winning shape passes within 20 metres of its origin and ends within 20 metres of its destination. It prints the three traces above and verifies the counterexample. With the [original tram archive](source.md) available locally, run `.venv/bin/python scripts/audit.py --raw` to repeat from that file.

Source of the timetable rows and derived results • [Transport Victoria, GTFS Schedule](https://opendata.transport.vic.gov.au/dataset/gtfs-schedule), State of Victoria, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [snapshot details and changes](source.md).
