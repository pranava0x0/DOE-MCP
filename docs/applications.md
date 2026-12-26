# Applications built on DOE-MCP

These local command-line applications use read-only tools or declared input files. Examples use recorded publisher responses or clearly labelled synthetic simulations. They are not live services. Download a complete sample bundle or run a command to create your own.

A server hosts tools. A tool returns data and provenance. A skill describes a tested workflow. An application combines tools or declared inputs and writes a result bundle. [Installation and application options](apps.html) · [Servers](index.html#servers-list) · [Tool reference](reference.html) · [Scientific skills](guide.html#connect-a-client-and-provide-a-skill)

Recorded site examples normalize replay retrieval clocks and request IDs for repeatable builds. The normalized clock is not a capture date. Source data and fixture hashes are preserved. CLI runs preserve their original tool envelopes.

## Grid forecast benchmark lab

**Recorded example. Runs locally.**

```bash
doe-mcp app forecast-benchmark --output ./forecast-benchmark-run
```

[Download complete bundle](data/apps/forecast-benchmark/bundle.zip) · [View report and source evidence](data/apps/forecast-benchmark/report.json) · [File checksums](data/apps/forecast-benchmark/manifest.json)

Compare uploaded forecasts with BPA timestamped load samples. The preset creates retrospective forecasts for illustration; it does not measure prospective skill.

Run status: **scored**. Matched 46 of 46 forecasts.

| Model | Lead seconds | Matched | MAE MW | RMSE MW | Bias MW |
|---|---:|---:|---:|---:|---:|
| retrospective-persistence | 300.000 | 23 | 33.522 | 40.689 | 12.043 |
| retrospective-plus-10 | 300.000 | 23 | 36.739 | 44.682 | 22.043 |

Table metrics are rounded to three decimals; the report retains full precision.

[Forecast input CSV](data/apps/forecast-benchmark/forecasts.csv) · [Scored rows](data/apps/forecast-benchmark/scores.csv)

For your forecasts, pass `--forecasts path/to/forecasts.csv` and an explicit `--actual-timezone` when the publisher timestamps lack offsets. An unscored run retains exclusions and does not claim calculated metrics.

### Scope and limits

- Actuals are BPA timestamped five-minute sample MW readings, not interval means.
- Issuance times are supplied assertions; this application cannot prove forecasts existed before their targets.
- Persistence uses only observations at or before issuance; gaps and unavailable targets are excluded with reasons.
- Scores compare each model and lead on its own matched rows; differing match sets are not a controlled model comparison.
- The sample forecasts were created retrospectively from recorded BPA readings; they are not publisher forecasts or evidence of prospective performance.
- Unlabelled BPA Pacific clock readings use the supplied IANA timezone assumption; the publisher did not supply an offset for each reading.

## Weather package builder

**Recorded example. Runs locally.**

```bash
doe-mcp app weather-package --output ./weather-package-run
```

[Download complete bundle](data/apps/weather-package/bundle.zip) · [View report and source evidence](data/apps/weather-package/report.json) · [File checksums](data/apps/weather-package/manifest.json)

Build a point-weather CSV and Croissant metadata with a verified CSV checksum. Coordinates, date range and variables are CLI parameters.

This preset contains **5 days**. Daymet keeps February 29 and omits December 31 in leap years; it reports modelled grid-cell weather.

[Weather CSV](data/apps/weather-package/weather.csv) · [Croissant metadata](data/apps/weather-package/weather-croissant.json)

### Scope and limits

- Daymet reports modelled weather for a 1 km grid cell, not station observations.
- Leap day is retained; December 31 is omitted in leap years. No absent or missing values are imputed.
- Croissant metadata describes this exported CSV; its checksum does not identify the publisher&#x27;s full archive.

## Multi-point weather packages

**Recorded example. Runs locally.**

```bash
doe-mcp app weather-points --output ./weather-points-run
```

[Download complete bundle](data/apps/weather-points/bundle.zip) · [View report and source evidence](data/apps/weather-points/report.json) · [File checksums](data/apps/weather-points/manifest.json)

Package separate Daymet extracts for Oak Ridge and Asheville from one bounded plan. Each point keeps its own CSV, Croissant metadata, response units, calendar and original envelope evidence.

Plan status: **complete**. Completed **2 of 2 points** using 2 of 4 allowed HTTP attempts.

[Complete walkthrough](demos.html#weather-points) · [One-request budget stop](demos.html#weather-points-budget) · [Custom plan options](apps.html#multi-point-weather-packages)

[Point plan JSON](data/apps/weather-points/plan.json) · [Per-point manifest](data/apps/weather-points/points.json)

| Point | Coordinates | Daily rows | Calendar dates absent | Units |
|---|---|---:|---|---|
| Oak Ridge | 35.9313, -84.3104 | 5 | 2024-12-31 | deg c |
| Asheville | 35.5951, -82.5515 | 5 | 2024-12-31 | deg c |

Daymet values are modelled grid-cell estimates. Each point's calendar omits December 31, 2024; no missing values are filled.

Oak Ridge: [Weather CSV](data/apps/weather-points/oak-ridge-weather.csv) · [Croissant metadata](data/apps/weather-points/oak-ridge-croissant.json)

Asheville: [Weather CSV](data/apps/weather-points/asheville-weather.csv) · [Croissant metadata](data/apps/weather-points/asheville-croissant.json)

### Scope and limits

- Each point remains a separate modelled 1 km grid-cell extract, not a station observation. Distinct query coordinates do not prove distinct grid cells; the service gives no cell centre.
- Every completed point has a complete Daymet calendar and its own response-derived units, citation, CSV hash and Croissant field mapping. Leap day is retained and December 31 is omitted in leap years.
- No missing dates or measurements are imputed, and values are not averaged or joined across points. Coordinate echoes retain the publisher&#x27;s four-decimal precision.
- A request-budget stop retains completed points and explicitly lists unread points with unknown row counts. A publisher failure or malformed extract refuses the bundle before publication.
- The top-level manifest hashes exported bytes; report envelopes preserve original fetch and cache metadata. Replay clocks describe execution, with fixture capture dates separate.

## DOE docket notice tracker

**Recorded example. Runs locally.**

```bash
doe-mcp app docket-tracker --output ./docket-tracker-run
```

[Download complete bundle](data/apps/docket-tracker/bundle.zip) · [View report and source evidence](data/apps/docket-tracker/report.json) · [File checksums](data/apps/docket-tracker/manifest.json)

Track Federal Register DOE notices, retain separate publication/effective/comment dates, group publisher-supplied docket IDs, and compare saved snapshots. Regulations.gov document metadata is a **gated integration**, awaiting a real recording after the public exploration key returned HTTP 429. No comment bodies or attachments are collected.

This bounded snapshot contains **1 notices**. Complete pagination: **false**. Absence in a snapshot never means deletion or withdrawal.

| Notice | Title | Publication | Comment close |
|---|---|---|---|
| 2026-18370 | Securing the United States Bulk-Power System | 2026-09-09 | Unknown |

[Notice CSV](data/apps/docket-tracker/notices.csv)

### Scope and limits

- Federal Register DOE notice metadata only; Regulations.gov docket comments and supporting materials were not retrieved.
- Publication, effective and comment-close dates are separate publisher fields; absent dates remain unknown.
- Search totals include FERC records excluded by the existing DOE source scope. Pagination continues through pages containing only excluded records.
- Multiple docket identifiers retain separate group memberships; records with no docket ID remain explicitly ungrouped.
- A snapshot records what the bounded search returned; absence does not establish deletion, withdrawal or current legal effect.

## GCAM comparison receipts

**Recorded example. Runs locally.**

```bash
doe-mcp app gcam-comparison --output ./gcam-comparison-run
```

[Download complete bundle](data/apps/gcam-comparison/bundle.zip) · [View report and source evidence](data/apps/gcam-comparison/report.json) · [File checksums](data/apps/gcam-comparison/manifest.json)

[Selection plan JSON](data/apps/gcam-comparison/plan.json) · [Receipt CSV](data/apps/gcam-comparison/receipts.csv) · [Receipts with source notes](data/apps/gcam-comparison/receipts.json) · [Pair assessments](data/apps/gcam-comparison/comparisons.json)

Select exact rows from released GCAM input tables and place their values side by side. Each value retains a file, row, column, source note and evidence reference. No arithmetic or unit conversion is performed.

The preset follows the publisher's country mappings for Japan, Indonesia, Kenya and Canada. Indonesia maps to the legacy **Southeast Asia** region; that value is not an Indonesia observation. The soil table uses numeric region IDs and prints `Units: NA`; its source description explains recovery in years. The 2100 desalination energy and cost fields are different inputs with different units.

| Selection | Column | Original value | Region convention and value | Publisher unit statement |
|---|---|---|---|---|
| japan-geothermal | available | 0.56582 | region\_GCAM3: Japan | Units: available in Thermal EJ/yr (i.e. heat input to geothermal power plants); extractioncost in 1975$/GJ |
| indonesia-geothermal | available | 5.65548 | region\_GCAM3: Southeast Asia | Units: available in Thermal EJ/yr (i.e. heat input to geothermal power plants); extractioncost in 1975$/GJ |
| kenya-soil | soilTimeScale | 25 | GCAM\_region\_ID: 2 | Units: NA |
| canada-soil | soilTimeScale | 75 | GCAM\_region\_ID: 8 | Units: NA |
| desalination-energy | 2100 | 0.0063 | No country mapping requested | Units: GJ of energy per cubic meter of water (GJ/m3) |
| desalination-cost | 2100 | 0.38 | No country mapping requested | Units: 1975$ per cubic meter of desalinated water (1975$/m3) |

| Left selection | Right selection | Receipt relationship | Arithmetic |
|---|---|---|---|
| japan-geothermal | indonesia-geothermal | same\_table\_field | not\_performed |
| kenya-soil | canada-soil | units\_unspecified | not\_performed |
| desalination-energy | desalination-cost | different\_table\_or\_field | not\_performed |

A relationship describes table and field identity, not scientific interchangeability. The report retains each full row and its original envelope. Blank publisher values stay null.

Download the plan, edit its exact filters and selected columns, then run:

```bash
doe-mcp app gcam-comparison --plan ./plan.json --output ./gcam-custom
```

### Scope and limits

- These are released GCAM configuration inputs, not observations, current prices, forecasts or scenario outputs.
- Every selector must match exactly one row. Original decimal strings, categories and null cells are preserved.
- Country mapping uses the region convention present in the selected table. A country&#x27;s membership does not make a regional input a country measurement.
- Unit statements are retained verbatim from publisher table notes. NA or absent statements remain unspecified; source descriptions may give further context.
- Pairs are side-by-side receipts only. No addition, subtraction, ranking, conversion or aggregation is performed, including for matching table fields.
- Different tables can use the same year column for unrelated concepts. Read full row qualifiers, release, source notes and region mappings before interpreting a pair.

## Research artifact linkage explorer

**Recorded example. Runs locally.**

```bash
doe-mcp app research-linkage --dataset-query EAGLE-I --resolve-relationships --output ./research-linkage-run
```

[Download complete bundle](data/apps/research-linkage/bundle.zip) · [View report and source evidence](data/apps/research-linkage/report.json) · [File checksums](data/apps/research-linkage/manifest.json)

Search literature, dataset and software catalogs, then inspect source-linked inventory, shared DOI identity and typed publisher relationship assertions separately. This recorded example follows one EAGLE-I IsPartOf assertion by DOI. The three discovery topics are independent; co-returned records do not establish relationships.

Returned **10 records** and **1 explicit publisher assertion**. One-hop follow-up used **4 of 4 allowed requests**.

| Publisher relationship | Target DOI | Resolution | Candidate source records |
|---|---|---|---|
| IsPartOf | 10.13139/ornlnccs/1975203 | ambiguous | osti-data-explorer:1975203; osti-gov-records:1975203 |

**Ambiguous means two source records share the target DOI.** OSTI.GOV and DOE Data Explorer both returned a matching record; this does not establish two different artifacts. The receipt retains both candidates and the originating publisher assertion with evidence pointers.

Only the original typed DOI assertions enter follow-up. Exact normalized DOI matching is required; titles, topics, grants and contracts never create edges. Unknown totals, failed sources and request limits cannot establish uniqueness or absence. No DOI landing page, repository or further relationship is fetched.

<a download href="data/apps/research-linkage/inventory.csv">Inventory CSV</a> · <a download href="data/apps/research-linkage/linkage.json">Linkage receipt</a> · <a download href="data/apps/research-linkage/report.json">Download original assertions and follow-up evidence</a>

Use `--live --query YOUR_TOPIC` for one topic across the collections, or set separate `--literature-query`, `--dataset-query` and `--software-query` values. `--rows` and `--page-budget` bound discovery. Add `--resolve-relationships` for one hop and `--relationship-request-budget 4` to cap follow-up HTTP attempts, including retries and redirects. At most eight distinct original targets are searched. [Resolution rules and recorded evidence](research-relationships.html).

### Scope and limits

- Each collection is searched independently. The recorded preset uses different recorded topics; co-returned records are not relationship evidence.
- Only exact normalized DOIs establish shared identity. Shared identity does not assert that a paper uses a dataset or software.
- Explicit links require a typed DOI assertion in the publisher related\_identifiers field. Grants, awards, journal prose, titles and authors never create links. Unparsed relationship values are counted.
- Optional follow-up searches only the original typed DOI assertion frontier in four fixed active research catalogs, under a shared HTTP request budget. It never follows returned assertions or downloads target artifact or repository content.
- Search scope retains every page&#x27;s coverage and publisher totals. Unmatched means unmatched within these bounded returned records, not proof that a relationship does not exist.
- The literature tool deduplicates its two collections by DOI; this inventory preserves its returned rows and original envelope evidence, rather than reconstructing discarded rows.
- Source text is third-party data. CSV cells that could be spreadsheet expressions are prefixed with an apostrophe; JSON retains original titles.

## Forecast panel with common cohorts

**Synthetic simulation. Fictitious regions. Runs locally.**

```bash
doe-mcp app forecast-panel --output ./forecast-panel-run
```

[Download complete bundle](data/apps/forecast-panel/bundle.zip) · [View report and source evidence](data/apps/forecast-panel/report.json) · [File checksums](data/apps/forecast-panel/manifest.json)

This example generates two fictitious regions, two illustrative forecast series and two lead times. It is a deterministic synthetic simulation, not publisher data or a real-world performance result. The measurement basis is five-minute instantaneous electric-power samples in MW.

Each model and persistence uses exactly the same eligible targets. In this preset's cross-region intersection mode, both regions also use the same target timestamps per lead. Missing peer forecasts and missing actuals remain explicit exclusions; persistence only sees observations available by issuance.

Status: **partial**. Included **42** of **48** declared region/lead/target slots. No ranking is produced.

- [Input plan JSON](data/apps/forecast-panel/plan.json)
- [Simulated actuals CSV](data/apps/forecast-panel/actuals.csv)
- [Simulated forecasts CSV](data/apps/forecast-panel/forecasts.csv)
- [Included targets CSV](data/apps/forecast-panel/included-targets.csv)
- [Row exclusions CSV](data/apps/forecast-panel/row-exclusions.csv)
- [Metrics CSV](data/apps/forecast-panel/metrics.csv)
- [Cohorts JSON](data/apps/forecast-panel/cohorts.json)

| Region | Lead seconds | Series | Common targets | MAE MW | RMSE MW | Bias MW |
|---|---:|---|---:|---:|---:|---:|
| sim-east | 300 | sim-trend | 11 | 4.091 | 4.167 | -4.091 |
| sim-east | 300 | sim-offset | 11 | 0.636 | 0.798 | -0.091 |
| sim-east | 300 | persistence | 11 | 3.182 | 3.451 | -3.182 |
| sim-east | 600 | sim-trend | 10 | 4.200 | 4.266 | -4.200 |
| sim-east | 600 | sim-offset | 10 | 0.600 | 0.775 | -0.200 |
| sim-east | 600 | persistence | 10 | 6.200 | 6.372 | -6.200 |
| sim-west | 300 | sim-trend | 11 | 4.091 | 4.167 | -4.091 |
| sim-west | 300 | sim-offset | 11 | 0.636 | 0.798 | -0.091 |
| sim-west | 300 | persistence | 11 | 3.636 | 4.134 | -3.636 |
| sim-west | 600 | sim-trend | 10 | 4.200 | 4.266 | -4.200 |
| sim-west | 600 | sim-offset | 10 | 0.600 | 0.775 | -0.200 |
| sim-west | 600 | persistence | 10 | 6.300 | 6.504 | -6.300 |

Display metrics are rounded to three decimals. The report retains full precision and every scored or excluded slot.

Import your own declared CSVs with `--plan`, `--actuals` and `--forecasts`. The import preserves raw input hashes and attribution but cannot establish that supplied observations, issuance times or availability times are historically true. A simulation declaration remains simulation on reimport. [Input format and measurement rules](apps.html#forecast-panel-with-common-cohorts).

### Scope and limits

- This panel compares declared inputs, not publisher-verified observations. A simulation run does not measure real-world model performance.
- Every compared model and persistence use the identical eligible target set within each region and lead. Cross-region intersection mode additionally uses the same targets in every declared region.
- Within-region mode permits different region cohorts. No cross-region aggregate score or ranking is produced in either mode.
- Blank availability is unknown and excluded from issuance-time baselines. Separate ex-post model-only metrics use common actual/forecast targets and must not be compared directly to persistence metrics on a different cohort.
- Availability and issuance timestamps are assertions in the supplied files; their historical truth cannot be established from a CSV.
- Persistence uses only observations effective and available at or before issuance, within the declared maximum age. Later observations never set its prediction.
- Quantity, unit, cadence, interval meaning and timestamp meaning must match the declaration. Power samples, interval means and energy totals cannot be mixed; no unit conversion or temporal aggregation is performed.
- Missing declarations are refused. Missing values, forecasts and observations remain explicit cohort exclusions; a region with no common targets stays in the report with null metrics.

## ATB energy assumptions reader

**Recorded example. Runs locally.**

```bash
doe-mcp app energy-assumptions --output ./energy-assumptions-run
```

[Download complete bundle](data/apps/energy-assumptions/bundle.zip) · [View report and source evidence](data/apps/energy-assumptions/report.json) · [File checksums](data/apps/energy-assumptions/manifest.json)

Read technology cost and performance assumptions from one pinned ATB edition. Every row retains its scenario, projection year, technology/resource detail, units and financial qualifiers.

This preset reads **ATB 2024 v4.0.0** and returns **10 of 40 matching rows**. Selection status: **multiple_matching_rows**. A page of qualified assumptions is not a project-specific estimate.

Currency basis: 2022 USD unless noted otherwise by the publisher; nonmonetary metrics keep their own units.

| Technology detail | Scenario | Projection year | Financial case | Tax credit | CRP | Metric | Units | Value |
|---|---|---:|---|---|---:|---|---|---:|
| Class1 | Moderate | 2035 | Market | PTC | 20 | CAPEX | $/kW | 895.321 |
| Class2 | Moderate | 2035 | Market | PTC | 20 | CAPEX | $/kW | 895.321 |
| Class3 | Moderate | 2035 | Market | PTC | 20 | CAPEX | $/kW | 895.321 |
| Class4 | Moderate | 2035 | Market | PTC | 20 | CAPEX | $/kW | 895.321 |
| Class5 | Moderate | 2035 | Market | PTC | 20 | CAPEX | $/kW | 895.321 |
| Class6 | Moderate | 2035 | Market | PTC | 20 | CAPEX | $/kW | 895.321 |
| Class7 | Moderate | 2035 | Market | PTC | 20 | CAPEX | $/kW | 895.321 |
| Class8 | Moderate | 2035 | Market | PTC | 20 | CAPEX | $/kW | 895.321 |
| Class9 | Moderate | 2035 | Market | PTC | 20 | CAPEX | $/kW | 895.321 |
| Class10 | Moderate | 2035 | Market | PTC | 20 | CAPEX | $/kW | 895.321 |

Displayed numbers are rounded to three decimals; JSON and CSV retain the parsed publisher values.

[Assumptions CSV](data/apps/energy-assumptions/assumptions.csv) · [Qualified rows and evidence pointers](data/apps/energy-assumptions/assumptions.json)

Pass `--edition 2025` for the separately pinned 2025 release, and `--filters` for exact JSON qualifiers. No edition is treated as latest, and differing currency bases are not converted or blended. [ATB reader and PVWatts activation limits](energy-readers.html).

PVWatts remains **proposed**: no user key, model call or real model recording is present. The report contains no fabricated photovoltaic production output.

### Scope and limits

- This run reads one pinned ATB electricity edition and release. It does not select a latest edition or blend currency bases.
- Rows retain publisher technology detail, resource class, metric, scenario, projection year, units, financial case, tax-credit case and capital recovery period. Multiple matches are explicit, not a chosen first row.
- These are published scenario assumptions, not observed costs, bids, economic advice or a project-specific estimate. Null metric values remain missing.
- A bounded page is not all matches when pagination is truncated. Refine filters or use the offset for subsequent pages.
- The full pinned release is verified locally; only selected rows are exported. Publisher row numbers are one-based data rows within those exact bytes.
- PVWatts remains proposed without a real credential-redacted recording. No model result, API request, DEMO\_KEY use or key configuration is part of this application.
- Source text is third-party data. CSV expression-like text is prefixed with an apostrophe; JSON retains original content.

## Geothermal dataset discovery

**Recorded example. Runs locally.**

```bash
doe-mcp app geothermal-discovery --output ./geothermal-discovery-run
```

[Download complete bundle](data/apps/geothermal-discovery/bundle.zip) · [View report and source evidence](data/apps/geothermal-discovery/report.json) · [File checksums](data/apps/geothermal-discovery/manifest.json)

Find GDR registrations through DOE Data Explorer. The recorded FORGE query retains publisher metadata and checks the returned repository codes.

Returned **3 records**. Repository coverage remains **unknown**; the catalog total describes this query in DOE Data Explorer, not the whole GDR repository.

[Inventory CSV](data/apps/geothermal-discovery/inventory.csv) · [Normalized catalog records](data/apps/geothermal-discovery/records.json)

Use `--live --query YOUR_TOPIC --rows 3 --page 1` for a bounded publisher query. This application never downloads dataset files. A topic match does not verify a well or experiment association.

### Scope and limits

- This is a bounded page of GDR registrations in DOE Data Explorer, not the complete GDR repository.
- The publisher&#x27;s returned repository codes are checked. Topic matching uses the publisher&#x27;s search semantics.
- Records provide catalog metadata and publisher links. No files, landing pages or scientific measurements are downloaded.
- A FORGE topic match does not establish a verified well, experiment or project association.

## BPA observations for forecast panels

**Recorded example. Runs locally.**

```bash
doe-mcp app forecast-panel --prepare-bpa --output ./bpa-observations-run
```

[Download complete bundle](data/apps/bpa-observations/bundle.zip) · [View report and source evidence](data/apps/bpa-observations/report.json) · [File checksums](data/apps/bpa-observations/manifest.json)

Prepare real recorded BPA Load observations for the existing forecast panel. This example imports **24 five-minute instantaneous MW samples**; it generates **zero forecasts**. All **24 availability timestamps are unknown**, so there are **zero issuance-time baseline candidates**. Retrieval time and Last-Modified do not establish when a sample was available to a forecasting system.

The raw local timestamps use the explicitly declared `America/Los_Angeles` timezone assumption. The original normalized replay envelope, SHA256 checksum and row-bound evidence receipts remain downloadable. This structural consistency check does not authenticate caller-supplied files as publisher originals.

- [Prepared actuals CSV](data/apps/bpa-observations/actuals.csv)
- [Observation and evidence receipts](data/apps/bpa-observations/observation-receipts.json)
- [Recorded BPA input envelope](data/apps/bpa-observations/bpa-envelope-01.json)

| Returned observations | Unknown availability | Baseline candidates | Generated forecasts |
|---:|---:|---:|---:|
|24|24|0|0|

Unknown availability stays blank in the CSV. These outcomes can support separately labelled ex-post model-only scores when you supply actual forecast inputs; they cannot supply persistence by issuance. No prospective model skill is claimed. [Preparation options and evidence format](apps.html#bpa-observation-preparation).

### Scope and limits

- BPA Load is a five-minute instantaneous electric-power sample in MW, not an interval mean or energy total. No aggregation or conversion is performed.
- Raw timestamps and an explicit caller IANA timezone assumption are retained. Ambiguous and nonexistent local times are refused.
- Missing availability remains unknown. Unknown rows can score ex-post actual matches, but never supply an issuance-time persistence baseline.
- Caller-declared availability requires retained row-bound evidence and remains unverified, not publisher-authenticated.
- No forecasts are generated. This observation preparation makes no claim of prospective forecast performance.
- Only returned rows are imported. Source coverage, missing samples and any gaps remain in retained envelopes and receipts.
