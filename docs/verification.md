# Verification log

## Schedule and browser checks

- Verified the original metropolitan tram ZIP and the bundled extract. A second extraction yielded identical bytes. A deliberately corrupted copy failed verification as expected.
- All 13 fixture tests passed. They cover calendar changes, boarding and drop-off restrictions, after-midnight clocks, later departures, boundaries, ties, repeated visits, missing times and frequency templates.
- The full feed and compact extract produced the same results. A second implementation using an in-memory SQL join checked the 2,232 platform and removal pairs against the CSV and map. An intentionally altered arrival failed that comparison.
- Ten local Playwright tests passed in Chromium 156 at 1440×900 and 390×844 under the project subpath. They check the default journey, changed marker selection, before and after evidence, all marker and list IDs, counts, CSV download, route selection, language, keyboard, playback, reset and link targets. Four PNGs in this directory capture the initial and simulated states.
- The first phone layout let the date obstruct the language switch. Moving the date and tightening the timetable kept the controls accessible and wait and ride times visible. Desktop labels were moved clear of stop markers. The checks were repeated after these fixes.
- The managed browser blocked direct file navigation. Testing used HTTP. An offline copy can be served from the static site directory with Python's built-in HTTP server.

## Publication

GitHub initially denied repository creation and Pages configuration through the connected integration. The dedicated public repository subsequently became available. Pushing the dedicated `gh-pages` branch activated branch publishing. Only static output is on that branch.

The first signed-out run on the public URL exposed an intermittent startup error on desktop. A map resize observer could run while the interface script was still downloading. Delaying that script reproduced the error locally. The app now starts the observer after its controls and callbacks exist, and the build versions the scripts and CSS by content. Both viewport tests include the delayed load.

### Final public check · 19 December 2026

- [Tested source](https://github.com/loaff123/melbourne-tram-access/commit/5729f2bdcd623c2f7a5536ce651dc8e133a718d3) produced the [static release](https://github.com/loaff123/melbourne-tram-access/commit/46c2e977e7ed128e4b092971c054597c51f679f0). A clean installation with the frozen lockfile reproduced the build byte for byte.
- [Pages deployment](https://github.com/loaff123/melbourne-tram-access/actions/runs/50470549945) succeeded. The [public project URL](https://loaff123.github.io/melbourne-tram-access/) served the expected index. All 12 public files, including the CSV and licence notices, returned HTTP 200 and matched the local bytes.
- **10 of 10 public browser checks passed** in fresh, signed-out Chromium contexts. Desktop and touch emulation covered the same project path, controls and comparisons as the local checks. Both followed the source link to the public repository and the README link back to the working map. No failed demo requests, console errors or uncaught exceptions were recorded in the final run.
- An additional 390×844 check selected each of the eight removals. Every status count and lost on-time count matched the README table. All 279 markers remained present in every scenario. The four screenshots were captured again on the live site and matched the local captures.

## Scope

This is a cached study of one weekday. Actual operations, timetable changes after the snapshot, walking, transfers, fares and accessibility are outside this analysis. The phone check emulates touch and the specified viewport in Chromium. It does not establish compatibility with every handset or browser.
