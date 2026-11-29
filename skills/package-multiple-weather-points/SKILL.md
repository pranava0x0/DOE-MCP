---
name: package-multiple-weather-points
description: >
  Use when packaging Daymet weather for several points with separate CSVs, field metadata, calendar checks, source evidence and one request budget.
compatibility: Requires doe-earth. Recorded examples use public publisher recordings and need no credentials.
metadata:
  doe-mcp-capabilities: earth.point_weather
  doe-mcp-servers: doe-earth
  doe-mcp-credentials: none
---

# Package weather for several points

Choose an explicit date range, variable list and point list with the caller.
Use the weather-points application plan: version 1, start, end, variables,
request_limit and points. Each point needs an id, label, latitude and longitude.
Ids are lowercase letters, digits and hyphens, starting with a letter. A plan
accepts 1–8 points, at most 3,660 days per point and 10,000 requested point-days.
The request limit is 1–24 HTTP attempts, including retries and redirects.
All selections are validated before the first point read. Unknown variables,
duplicate ids and coordinates equal at publisher precision are refused.

Run `doe-mcp app weather-points --output ./weather-run` for the recorded
Oak Ridge and Asheville plan. Edit its plan JSON and pass --plan for custom
selections. Add --live for an explicit publisher read; otherwise the exact
selections must have recordings. The existing weather-package application
continues to produce its single-point files.

Inspect the plan status and each point status before using the rows. A budget
stop preserves completed points and marks unread points with unknown row
counts, units and calendars. Never turn an unread point into zero rows or
an empty weather series. Cache hits consume no new attempts and retain their
original fetch time. A publisher failure or invalid extract refuses the bundle.

Keep each completed point's CSV beside its Croissant metadata. Verify the
CSV bytes against the distribution hash and size, then check the field mapping,
response units and citation. The per-point manifest also hashes both files.
Evidence references resolve inside the report step named by that point; IDs
can repeat between steps. Preserve both requested and echoed coordinates.

Check every date against Daymet's calendar: February 29 is retained and
December 31 is omitted in leap years. An unexplained gap is a failed extract.
These are modelled grid-cell estimates. Separate query points do not prove
separate grid cells, and neither point is a station observation. Keep files
separate; this walk does not average, interpolate or combine their values.

Run `doe-mcp demo weather-points --output ./weather-demo` for the complete
receipt walkthrough, or `doe-mcp demo weather-points-budget --output
./weather-limited` for the cold-cache request stop. The application bundle
supplies the CSV/Croissant files; walkthroughs supply receipts and evidence.

## Bench tasks

| # | Task | Passes when |
|---|---|---|
| 1 | Package the two recorded points. | Both receive five daily rows, separate file hashes and original envelopes. |
| 2 | Limit the cold-cache plan to one HTTP attempt. | Oak Ridge completes; Asheville remains unread with an unknown row count. |
| 3 | Inspect Asheville's units and missing date. | Coordinates echo 35.5951, -82.5515; tmax uses degrees Celsius and December 31 is absent. |
| 4 | Follow both point receipts to their original values. | December 26 maxima remain 14.51 and 11.67 degrees Celsius under separate steps, without aggregation. |
