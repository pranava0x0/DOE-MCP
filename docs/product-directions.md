# Applications beyond demonstrations

These are product proposals based on the current applications and recorded
workflows, reviewed on 2026-12-25. They describe work to build and validate, not
measured customer demand, model performance or production service readiness.

The strongest first product is a **weather-data preparation workbench**. It has
an existing path from a user-supplied plan to checked files, citations and an
export. A researcher could repeat that job across study sites. The second is an
**energy-assumptions workspace**, where preserving exact selections and releases
could reduce repeated spreadsheet preparation. Validate both with actual users
before building accounts, billing or a hosted service.

## A direction for every application

| Current application | Recurring user and job | Product depth to add | Evidence needed before calling it ready |
|---|---|---|---|
| Weather package builder | Researcher preparing one study site's daily weather | Saved study configuration, variable selection, calendar diagnostics, export validation and rerun comparison | A researcher imports the package into an independent analysis and can explain excluded dates and units. |
| Multi-point weather packages | Environmental analyst managing a study-site panel | Site-file import, plan preview, durable jobs, per-point retries, resume, quality reports and project history | Interrupted jobs resume without duplicate requests or lost evidence; real study sites produce usable packages. |
| Grid forecast benchmark | Analyst evaluating a submitted short-horizon forecast | Immutable forecast submissions, issuance checks, planned scoring windows, rolling metrics and error diagnosis | Genuine forecasts are stored before targets occur; outcome availability and missingness are independently documented. |
| Forecast panel with common cohorts | Team comparing several models and regions | Model registry, cohort explorer, lead-time views, exclusion drill-down, uncertainty estimates and repeatable evaluation reports | Models and baselines use the same eligible targets; conclusions survive a predeclared evaluation on real submissions. |
| BPA observation preparation | Data engineer building an evaluation dataset | Append-only observation imports, duplicate/revision handling, availability receipts and explicit timezone decisions | Historical availability remains unknown unless supported; revisions can be traced to their original bytes. |
| DOE docket notice tracker | Research or policy team maintaining a docket reading list | Saved searches, review queues, snapshot comparison, explicit date fields, annotations and exportable briefings | Users distinguish new-to-query records from new notices, and catalog absence from withdrawal. Legal interpretation stays with the reviewer. |
| GCAM comparison receipts | Modeler reviewing configuration assumptions | Named selection sets, region-mapping review, schema-aware release comparison, explicit conversion recipes and approval notes | Domain reviewers can reproduce every selected cell and confirm valid units and region conventions. No scenario result is implied by an input. |
| Research artifact linkage explorer | Research librarian or project analyst tracing research outputs | Persistent evidence graph, versioned searches, curated assertions, unresolved-link queues and citation exports | Every asserted edge has publisher or reviewer evidence; ambiguous DOI matches remain visible. |
| ATB energy assumptions reader | Energy analyst preparing a study's assumption book | Saved scenario selections, edition comparisons, unit/currency controls, sensitivity inputs and spreadsheet exports | Each exported assumption can be traced to a pinned release and exact qualifiers; no blended currency basis enters silently. |
| Geothermal dataset discovery | Geothermal researcher assembling a data inventory | Project and well curation, dataset cards, owner-supplied file manifests, license review and study-specific collections | Catalog topic matches are reviewed before being labelled as experiment associations; repository coverage stays explicit. |
| Evaluation matrix example | Maintainer deciding whether a skill improves answers | Human review import, blinded grading, adjudication, rubric versions and separate quality/cost reports | Reviews bind to exact answers and rubrics; missing grades stay unknown; real provider usage is distinguished from simulations. |
| Bundle comparison | Any team reviewing a rerun | Stable record identities per application, reviewable change groups, saved dispositions and links back to source evidence | Row reordering is distinguished from changes; changed selections and incomplete coverage cannot be mistaken for publisher revisions. |

The single-point and multi-point weather applications should become modes of one
product. The forecast benchmark, forecast panel and BPA importer should likewise
form one evaluation workflow. They do not need separate user accounts or sites.

## Take weather preparation deep

Build a local workspace first. The user creates a study, imports a site CSV,
chooses dates and variables, reviews the request plan, then starts a job. Each
point moves through planned, running, complete, failed or stopped. Completed
artifacts remain immutable. A resumed job keeps its original plan and records
new retrievals separately.

The first release should include:

1. A versioned study plan with stable point IDs, coordinate validation and
   explicit variable/unit declarations. Detect duplicate locations before reads.
2. A durable local job journal. Resume only unfinished work, enforce a shared
   request budget and preserve the reason each point stopped.
3. A review screen for missing dates, calendar conventions, nulls, source changes
   and unit statements. Do not silently impute or relabel modelled weather as
   station observations.
4. A run history with comparisons and user annotations. A changed retrieval time
   should not look like a changed temperature.
5. CSV, Croissant and evidence exports plus a reproducible Python import example.
   Add formats such as NetCDF only after agreeing on their dimension conventions.

A local browser interface can sit over the existing application layer. Store
plans, job state and annotations locally; keep publisher access in the existing
GET-only adapters. The UI should never need direct publisher credentials.
A hosted worker, multi-user access and scheduled collection would be later
operating decisions with their own data-retention and authorization design.

Proposed pilot: two researchers each bring an actual site list and downstream
analysis. Record time to first usable package, manual cleanup steps, failed
points, resumed work and evidence questions. A useful exit criterion is that
both can rerun their study and import the result without editing generated
files. That target is a proposed acceptance criterion, not an achieved result.

## Take energy assumptions deep

Combine ATB selections and GCAM receipts in a study workspace while retaining
their different scientific meanings. A study has a question, named selections,
release pins, reviewers and exports. Each assumption keeps its qualifiers,
region convention, unit statement, currency year and source row.

The first substantive feature is a reviewed assumption book: the user selects
rows, resolves ambiguity, accepts or rejects each selection and exports a table
with evidence. Then add edition comparison with explicit joins and unmatched
rows. A changed category vocabulary requires a reviewed mapping, not fuzzy
matching. Currency conversion requires a separately selected source and recipe.

A later sensitivity workspace could let users supply their own calculation and
vary declared inputs. Keep scenario assumptions, calculations and observed data
separate in the report. PVWatts and Cambium can join only after their existing
credential, policy and recording requirements are met.

Proposed pilot: an analyst rebuilds an existing assumption spreadsheet from
pinned selections, then changes one edition. Success means they can account for
every changed cell, missing match and currency convention. No investment or
engineering accuracy claim follows from reproducing a spreadsheet.

## Take forecast evaluation deep

This is potentially the most demanding application. Its central asset would be
an auditable record of what was submitted and available at each issuance time.
Start with file imports and an immutable local submission log. An imported
historical forecast still carries a caller assertion about its issuance time;
recording it today cannot prove that it existed before the target occurred.

Separate ingestion, validation, cohort construction, scoring and review. Preserve
revised observations and score releases explicitly. Add rolling windows and
paired uncertainty estimates only after specifying how dependence between
nearby time steps is handled. An exclusion explorer should explain every absent
model/region/lead/target combination before showing aggregate metrics.

The production milestone is a prospective pilot with real submissions, frozen
rules and predeclared baselines. Simulation presets remain useful for testing
and onboarding, but cannot supply that result. This path needs a participating
forecast owner more than another chart.

## More tools and servers

These candidates come from the local registry and existing capability boundaries.
Access and publisher behavior must be rechecked before activation. Proposed tool
names below are suggestions, not callable tools.

| Candidate | Suggested tools or application | Existing boundary or new server | Next evidence or implementation step |
|---|---|---|---|
| Renewable project and queue analysis | Edition discovery, exact project selection, queue-entry comparison | Extend energy-data using LBNL dataset candidates | Review each edition's schema, rights, identifiers and supported downloads; record real bytes. |
| Hourly grid scenarios | Cambium edition/table discovery and bounded scenario slices | Extend energy-tech | Verify a supported download and define scenario, region, year, hour and timezone semantics. |
| Utility tariff comparison | Rate lookup and a bill-input worksheet | Extend energy-tech through the proposed URDB source | Verify publisher policy, credentials and tariff structures before attempting a bill calculation. |
| Storage degradation study | Cycle-file inspection, test-condition comparison and capacity-retention worksheet | Extend energy-tech through BatteryArchive | Confirm per-dataset rights and stable downloadable files; preserve protocol differences. |
| Environmental monitoring review | Station discovery and bounded analyte/time-series reads | Extend earth through GEMS or PHOENIX candidates | Verify the documented machine route; define detection limits, qualifiers and sampling locations. |
| Microbiome cohort builder | Missingness report, metadata predicates and an evidence-preserving sample export | Extend bio over current NMDC reads | Define supported metadata fields and bounded pagination; do not imply biological comparability from matching labels. |
| Climate archive manifest | Dataset/file selection and a downloadable analysis manifest | Extend earth over existing ESGF discovery | Preserve model, experiment, member, grid and version; define duplicate handling before downloading any arrays. |
| Materials screening notebook | Exact property filters and structure/basis evidence exports | Extend materials | Establish comparable calculation methods and units; a structure match alone is not a validated property comparison. |
| Public awards and projects | Award search, project snapshots and funding-period summaries | Candidate doe-projects server | Verify reusable identifiers, access and retention terms for selected proposed sources. Do not join by project title alone. |
| Public evaluated nuclear data | Nuclide lookup and versioned decay-data tables | Candidate doe-nuclear server | Resolve the registry's bulk-file versus API choice, snapshot version, units and uncertainty semantics. |
| Docket evidence workspace | Docket metadata, document inventories and review history | Candidate doe-docs when its credential boundary is justified | Retain the Regulations.gov activation gate and complete real recordings within quota. |
| Building-model input review | Weather-file checks and model-input inspection | Future domain only if demand supports it | Validate supplied files first. Model execution is a separate scope from the current read-only publisher adapters. |

Avoid adding a new server merely to give one application a name. A new domain,
credential boundary or dependency burden should justify it. Existing tool-count
ceilings still apply; prefer parameters and coherent operations over convenience
wrappers that duplicate a tool.

## Other recorded workflows worth developing

The individual worksheets also suggest useful modules:

- Literature evidence, bibliography and dataset-card walks can supply the
  research workspace's citation export and dataset-owner review queue.
- Outage-history and facility-inventory walks can supply an outage-study planner
  that checks release scope, geography and the denominator needed for a rate.
  Do not calculate a rate from catalog metadata alone.
- Soil metadata and microbiome walks can supply a cohort quality report, keeping
  missing coordinates, dates and depths explicit.
- GCAM cooling, geothermal, land, water, emissions and economy worksheets can
  become reviewed checks within the assumption book. Their interpretations
  should stay attached to the table and release they were written for.
- Facility-status clocks can support a reading dashboard with separate current
  status and maintenance evidence. Job submission remains outside this project.
- Partial-source, blocked-source and budget-stop examples should become product
  acceptance cases, so failures and incomplete results remain understandable.

## Suggested sequence

First finish the local comparison and installation foundations. Then pilot the
weather workbench, beginning with durable plans and resume. In parallel planning,
validate demand for the assumption book using an existing analyst spreadsheet.
Keep forecast evaluation as a distinct prospective pilot. Add a new publisher
only when it closes a specific user workflow and its evidence requirements are met.
