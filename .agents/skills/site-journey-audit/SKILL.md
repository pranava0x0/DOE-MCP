---
name: site-journey-audit
description: Measure recorded-site journeys, useful content readiness and repeated navigation when reviewing DOE-MCP's generated site or changing its controls, downloads or page delivery.
---

# Site journey audit

Use this engineering skill for the generated site in `docs/`. Its scripts
exercise recorded publisher inputs, explicitly labelled retrospective
simulations and local import examples. They make no external model or
public publisher calls. Preserve each example's label and evidence scope.

Read `uat.md` and `issues.md` first. Preserve historical measurements and
append dated corrections. Change the renderers or source content when a
generated page is wrong, then rebuild it.

## Run

Build with `python tools/build_site.py --fixtures`. Install the exact browser
tooling with `npm ci --ignore-scripts` and
`npx --no-install playwright install chromium` if it is not already present.
An existing matching Playwright installation can be supplied through
`NODE_PATH`; report its version. An installed browser can be selected with
`UAT_BROWSER_EXECUTABLE_PATH`; report that override.

Serve `docs/` with:

```sh
python -m http.server 4192 --bind 127.0.0.1 --directory docs
```

In another process, run:

```sh
UAT_URL=http://127.0.0.1:4192 npm run uat
UAT_URL=http://127.0.0.1:4192 npm run uat:journeys
UAT_URL=http://127.0.0.1:4192 npm run uat:evaluation
UAT_URL=http://127.0.0.1:4192 npm run uat:accessibility
```

The first check exercises all demo selectors, section jumps and selected
downloads. The second follows landing-page search through samples, evidence,
worksheets and the Daymet download pair at phone, tablet and desktop sizes.
It follows the Install, Source coverage and Local guide shortcuts too.
The application journeys reach each bundle from the homepage and verify
its downloaded bytes. Recorded data, simulations and imports keep their
different labels; downloading an example does not validate a model or an
unrecorded publisher integration. The evaluation workbench also has the
functional `uat:evaluation` check and a shared measured journey in CI.
Every generated HTML page enters the link check.
It also cycles all demos repeatedly, checks internal link targets and records
useful content readiness under fourfold CPU slowdown.

The accessibility check runs pinned axe rules on every generated page and
selected demo at desktop and narrow widths. It also checks keyboard access,
focus, landmarks, current-section navigation, history, deep links, reflow and
the no-JavaScript fallback. Keep raw violations and incomplete results in
the report; incomplete checks need manual review and are not passes. Browser
accessibility trees do not replace VoiceOver or NVDA testing. CSS viewport
sizes used for reflow are not native browser zoom or physical-device tests.

Results and screenshots go to ignored `uat-screenshots/`. Set
`UAT_OUTPUT_DIR` to change that destination. `UAT_STABILITY_ROUNDS` accepts
2–10; the default is 3. CI runs the same checks on pull requests and pushes
to main.

## Read the results

Use `journeys.json` for action counts and paths. Clicks come from trusted
browser events. Wheel actions count issued wheel events; scroll pixels also
include focus and anchor movement. Document navigation counts include the
initial load; same-document history events are separate. Native select changes in the stability check are scripted
state transitions, with their own count. Do not convert any of these into
assumed human taps or swipes.

Each measured journey must end at useful content or a verified download.
Adjust the explicit readiness assertion when that content changes. A page
load event, empty container or arbitrary delay is insufficient.

Compare DOM checkpoints only after returning to the same selected panel.
Inspect heap and long tasks as diagnostics; approximate Chromium heap values
alone do not establish a memory leak. Repeated state changes must preserve
the selected demo, section access and browser history behavior.
Changed demo selections add one history entry; reselecting the current
fragment and passive section tracking add none. Open the mobile section
menu through its visible control and count that action in measured journeys.

CPU slowdown is a local browser diagnostic. The harness does not emulate a
phone network. External resource requests are blocked and listed. Raw and
calculated gzip sizes describe local files, not production transfer sizes.
Report the browser, viewport, readiness condition and these limits beside
timing claims. This is a scripted benchmark, not a human usability study or
field Core Web Vitals measurement.

Inspect screenshots from major transitions and any failure. Reproduce a
suspected issue against its target state before logging it in `issues.md`.
After a documentation edit, run the repository writing checker immediately.
Keep screenshots, downloaded files and browser packages out of commits.


## Published-site verification

Every harness uses tools/uat_browser.cjs for sandboxed Chromium, executable
overrides and the supported target boundary. Set `UAT_LIVE_SITE=1` with
`UAT_URL=https://pranava0x0.github.io/DOE-MCP` to test the owned Pages site.
Other remote targets remain refused. Use tools/live_site_check.cjs first
to compare published files with the merged checkout, then run all four npm
browser checks against that base. Keep hosted paths relative to /DOE-MCP/.
Record actual browser launch evidence; never fall back to `--no-sandbox`.
