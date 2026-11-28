---
name: export-atb-selection
description: >
  Use when exporting every matching ATB assumption under explicit row, page and request budgets while retaining qualifiers and evidence.
compatibility: Requires doe-energy-tech and the energy-tech extra. Recorded runs need no credentials or network.
metadata:
  doe-mcp-capabilities: tech.cost_assumptions
  doe-mcp-servers: doe-energy-tech
  doe-mcp-credentials: none
---

# Export a bounded ATB selection

Choose an explicit edition and exact filters with the caller. Inspect qualifier
values with `tech.describe_atb`; numeric qualifiers are text and null is an
actual null. A complete export can contain many distinct financial or resource
cases. Exporting every match does not choose an assumption for the caller.

Read `tech.read_atb` from offset zero, keeping edition and filters fixed.
Advance by the number returned. Retain each page's envelope and each record's
row number, values and evidence reference. Evidence IDs belong to an envelope;
include the step or JSON pointer when combining pages. Preserve release hash,
currency basis and its publisher source. Keep null values and blank units.

Use the local application with --complete to enforce a row budget, page budget
and HTTP request limit. The limit counts attempts, including retries and
redirects; cache hits consume none. The existing one-page mode remains useful
for inspection. A complete selection requires a known, consistent total and
all distinct rows from offset zero. A changed total, release or repeated row
is a schema error. An exhausted budget leaves an incomplete export. Unknown
extent stays unknown; never replace the total with the number exported.

Run `doe-mcp demo atb-export --output ./atb-demo` for the complete recorded
example, or `doe-mcp demo atb-export-budget --output ./atb-limited` for the
stopped export. For a custom bundle, use `doe-mcp app energy-assumptions
--edition 2024 --complete --rows 50 --row-budget 100 --page-budget 2
--request-limit 4 --output ./atb-bundle` and supply exact filters through
--filters. Without supplied filters, the application uses its labelled PV
CAPEX preset. These are scenario assumptions, not observed project costs.

## Bench tasks

| # | Task | Passes when |
|---|---|---|
| 1 | Export 2024 offshore-wind fixed O&M, Moderate, 2035 within 100 rows and two pages. | Retains 56 rows across two envelopes and declares complete. |
| 2 | Repeat with a ten-row budget. | Retains ten of 56 and reports incomplete with a row-budget stop. |
| 3 | Check the complete export's source and page boundary. | Both pages retain the same pinned release, 2022 USD basis and distinct source rows; the second offset is 50. |
