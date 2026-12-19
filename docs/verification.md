# Verification log

## Schedule and browser checks

- Verified the original metropolitan tram ZIP and the bundled extract. A second extraction yielded identical bytes. A deliberately corrupted copy failed verification as expected.
- All 13 fixture tests passed. They cover calendar changes, boarding and drop-off restrictions, after-midnight clocks, later departures, boundaries, ties, repeated visits, missing times and frequency templates.
- The full feed and compact extract produced the same results. A second implementation using an in-memory SQL join checked the 2,232 platform and removal pairs against the CSV and map. An intentionally altered arrival failed that comparison.
- Eight local Playwright tests passed in Chromium at 1440×900 and 390×844 under the project subpath. They check the default journey, changed marker selection, before and after evidence, all marker and list IDs, counts, CSV download, route selection, language, keyboard, playback, reset and link targets. Four PNGs in this directory capture the initial and simulated states.
- The first phone layout let the date obstruct the language switch. Moving the date and tightening the timetable kept the controls accessible and wait and ride times visible. Desktop labels were moved clear of stop markers. The checks were repeated after these fixes.
- The managed browser blocked direct file navigation. Testing used HTTP. An offline copy can be served from the static site directory with Python's built-in HTTP server.

## Publication

GitHub initially denied repository creation and Pages configuration through the connected integration. The dedicated public repository subsequently became available. The release uses only the generated static files on the gh-pages branch. Public checks are tracked separately from local checks.

## Scope

This is a cached study of one weekday. Actual operations, timetable changes after the snapshot, walking, transfers, fares and accessibility are outside this analysis. The phone check emulates touch and the specified viewport in Chromium. It does not establish compatibility with every handset or browser.
