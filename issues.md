# UAT issues

Last updated: 2026-11-28.

## Review findings, 2026-11-21

### REVIEW-001: Credential input and storage

Status: resolved 2026-11-21. Category: config. Complexity: medium.
Credential writes follow links and apply private permissions after writing.
Multiline values can add assignments, and an unknown credential name is echoed.
The fix must reject unsafe input without printing it and write privately.

### REVIEW-002: Credentials in publisher errors and request logs

Status: resolved 2026-11-21. Category: backend. Complexity: medium.
Publisher error messages and HTTP request logs can contain the query key.
The fix must redact the value before either reaches a caller or log handler.

### REVIEW-003: Catalog coverage after a blocked search

Status: resolved 2026-11-21. Category: data. Complexity: medium.
Discovery reports an empty, covered search when every catalog is blocked.
It also reports truncated pagination for both zero and unknown totals.

### REVIEW-004: Separate retrieval metadata for facility outages

Status: resolved 2026-11-21. Category: data. Complexity: medium.
A cached system board and a fresh planned-outage response share the board's
retrieval metadata. Outage evidence must retain its own fetch metadata.

### REVIEW-005: Homepage keyboard navigation and deep links

Status: resolved 2026-11-21. Category: frontend. Complexity: low.
Section links scroll without moving keyboard focus. The page lacks a main
landmark and a skip link. A malformed URL fragment raises an uncaught error.

### REVIEW-006: Finding a workflow in the expanded demo catalog

Status: resolved 2026-11-21. Category: frontend. Complexity: low.
The homepage presents every demo without a search control. Add a text filter,
a result count and a visible empty state while keeping all links available
when JavaScript is disabled.

### REVIEW-007: Dependency advisory ranges

Status: resolved 2026-11-21. Category: config. Complexity: low.
The MCP and Pydantic pins matched publisher advisory ranges. Updated to
2.2.0 and 2.14.2, respectively, with version-floor regression tests.
The reviewed application paths do not demonstrate exploitation of those
advisories. SDK contracts and the local stdio client pass with the new pins.

### REVIEW-008: Nested credential fields in recordings

Status: current recording and recorder resolved 2026-11-21.
Category: data. Complexity: medium.
One EIA response contained an unredacted credential-shaped value under
`body.request.params.api_key`. The recorder now discovers named credentials
recursively and removes their values from the full response. Its helper
sanitized that field in the existing recording; no response was invented or
re-recorded. A fixture scan checks named credential fields without printing
values. Prior repository history was not changed. Credential ownership and
whether the value remains valid were not tested; a maintainer must assess
rotation and any historical cleanup.

### REVIEW-009: GCAM table discovery

Status: resolved 2026-11-21. Category: backend. Complexity: low.
Source descriptions now list table tools and exact filter columns from the
existing manifests. Metadata inspection makes no publisher request, and a
proposed source still refuses a table read. New replay tests cover both paths.

### REVIEW-010: Semantic skill evaluation coverage

Status: preparation resolved 2026-11-21; model runs remain future work.
Category: tests. Complexity: low.
Added optional tasks and human rubrics for region conventions, blank cells,
units and model inputs versus observations. Preparation and profile tests
pass. These tasks do not establish model accuracy until answers are graded.

## Resolved

### UAT-001: Repeated scrolling to results and demo selector

Severity: high. Resolved 2026-10-22.
The microbiome samples section started 1,823 px below the viewport top.
Added persistent demo selection and section buttons. Chrome verified all
78 jumps across 14 demos and three viewport sizes; focused sections remain
below the controls. The samples section now takes one tap to reach.

### UAT-002: Wide tables require horizontal movement on phones

Severity: low. Resolved 2026-10-22.
Tables with more than two columns become labeled rows below 600 px. Column
headers remain in the accessibility tree. The sample table has no horizontal
overflow. Record-source cards duplicating a displayed result are expandable.

### UAT-003: Unnecessary favicon request

Severity: low. Resolved 2026-10-22.
An inline empty favicon removes the request for a nonexistent favicon file.
Chrome recorded no secondary resource requests on the demos page.

### UAT-004: Published guide linked outside the site

Severity: low. Discovered and resolved 2026-11-21.
The generated guide linked to `../examples/README.md`, which was outside
the published site. The metadata renderer now resolves repository files to
their repository URLs. The authored guide also uses the repository link.
The browser audit verifies every local target instead of skipping missing
Markdown-backed routes. All 281 checked local links now resolve.

### UAT-005: Install shortcut landed under sticky navigation

Severity: low. Discovered and resolved 2026-11-21.
The Install anchor opened its section but left the heading and the start
of the command behind the sticky navigation bar on phones. Install-step
anchors now have a scroll margin. The browser assertion checks the target's
position below the bar, and the phone screenshot exposes the heading and
command after one click without a wheel action.

### UAT-006: Registry columns were clipped on phones

Severity: low. Discovered and resolved 2026-11-21.
The Source coverage shortcut reached the filter, but the wide registry
table clipped its later columns at phone width. The table now becomes
labelled cards on narrow screens. The browser audit verifies that the
table and its cells fit without horizontal movement; the phone screenshot
shows Source, Publisher, Scope and limits, and Records together.

### UAT-007: Page location and browser history

Severity: medium. Discovered and resolved 2026-11-21.
The site lacked persistent page-position feedback outside demo step buttons.
Shared navigation now provides a desktop sidebar and a compact mobile
section menu with the current section. Regression checks cover deep links,
Back/Forward, invalid fragments, focus after changing demos and resizing,
and the final section when the page cannot scroll farther. Passive scrolling
updates the marker without moving focus or adding history entries. Static
layout and links remain usable with JavaScript disabled.

### UAT-008: Contrast, control names and keyboard scrolling

Severity: medium. Discovered and resolved 2026-11-21.
Automated accessibility checks found low-contrast homepage text, an unnamed
mobile demo selector and code/table regions that keyboard users could not
scroll. Text colors now pass the scan, the selector has a visible label,
and overflow regions accept keyboard focus with a visible indicator. Named
demo groups use semantic sections. Empty recording tables have explicit
no-captures text. The pinned axe audit runs with the browser checks in CI;
incomplete results remain recorded for manual review.

### UAT-009: Install shortcut under the mobile section bar

Severity: low. Discovered and resolved 2026-11-21.
The new mobile section bar exposed a higher-specificity legacy scroll margin.
The Install target landed at 72 pixels while the controls extended to 108.
Fragment rules now use the measured combined offset. At 375 pixels wide,
the focused Install target starts at 124 pixels, below the controls.
The measured journey checks both bars when asserting target visibility.


## Multi-point weather follow-up, 2026-11-28

### UAT-010: Point files opened instead of downloading

Severity: medium. Resolved 2026-11-28. Category: downloads.
The homepage-to-application journey downloaded the bundle and plan, then
navigated into the point manifest instead of producing a download. The
new manifest, CSV and Croissant links lacked explicit download attributes.
The generated-page renderer now adds them for the weather-point files.
The final journey run downloads the point plan, manifest and both file
pairs at phone, tablet and desktop widths, compares their bytes and checks
the CSV hashes against Croissant metadata. All 54 journeys pass.


## Release review, 2026-11-28

### UAT-011: Browser sandbox and executable consistency

Resolved in PR #32, closing GitHub issue #10. Browser UAT omitted the
Chromium sandbox option. The new contrast stage also ignored the documented
executable override. All browser checks now share one sandboxed launch,
verify the actual command line lacks `--no-sandbox`, and record the version
and override. Launch failure never falls back to a disabled sandbox.
A complete accessibility run uses the explicit executable with the managed
browser cache absent. Other targets are refused unless the caller selects
the owned Pages site through the explicit live-site flag.

### Review corrections

Weather plans now reject huge coordinate integers as invalid input and
treat positive and negative zero as the same rounded coordinate. Both
cases are refused before a read. Contrast review now rejects SVG labels
covered by another shape; the covering sibling cannot count as exposed text.
Regression checks exercise these cases. The deferred CI branch's envelope
type check and installed-wheel workflow checks are included in PR #32.


### CI sandbox follow-up, 2026-11-28

The first sandbox-enabled CI run stopped before UAT because Ubuntu's
AppArmor policy refused the downloaded browser's user namespace. The CI
host now loads a profile for the exact pinned Chromium executable. The
machine-wide restriction stays enabled. Harnesses select the full Chromium
binary for the managed launch so the profile and executable agree; explicit
overrides still work. The launch assertion and sandbox option remain required.


### Post-merge UAT readiness correction, 2026-11-28

The main-branch run after PR #32 exposed an intermittent test failure on
the weather landing link. The test read the select's initial value while
its picker was still hidden and the large demo page was initializing.
Live journeys, downloads and accessibility checks passed. The harness now
waits for the requested selection, visible picker and active article before
asserting the link result. A delayed-initialization regression first checks
that the wait refuses the hidden initial state, then observes readiness.
This test-only follow-up is linked from PR #32; no second PR is opened.


### Homepage content and navigation, 2026-11-28 — fixed

The homepage repeated its introduction, definitions and destination links
before showing demos. Separate site navigation, section navigation and hero
shortcuts made the same destinations look like different choices. The
shared menu now handles navigation across all generated pages, including
demo sections. One demo list follows the short introduction; explanatory
material and counts are in About. Redundant licensing commentary and
footer destination lists are removed.

Removing category headings initially left the search handler updating
missing labels. The browser journey run caught the resulting exception.
The handler now filters the single list, preserves skill-name search in
data attributes and restores every card when the search is cleared.
Regression journeys cover these states and require no browser errors.


### Shared navigation scroll measurement, 2026-11-28 — fixed

Review found that the journey helper measured the mobile menu's scroll
position but omitted the desktop sidebar. A tall sidebar could move while
the helper reported no movement. The helper now tracks both navigation
containers and the document when revealing targets and waiting for scroll
to settle. The same trusted-click checks continue to verify hit targets.


### Application journey document readiness, 2026-11-28 — fixed

The main run after PR #33 exposed a test timing error. The trusted mouse
click returned before Applications finished loading, so the helper read the
old homepage's open menu and skipped opening the new page's closed menu.
It then timed out waiting for a hidden section link. The journey now waits
for the destination URL and DOM content before reading its disclosure.
The focus, download and visibility assertions remain required. Live site
journeys and accessibility checks passed; this correction changes the test
harness only.
