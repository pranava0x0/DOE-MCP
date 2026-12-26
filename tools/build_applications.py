"""Application examples, regenerated offline with their declared data modes."""
from __future__ import annotations

import hashlib
import html
import io
from pathlib import Path
import zipfile

from doe_mcp.applications import bpa_observations, research_linkage
from doe_mcp.applications.bundle import Run, json_bytes
from doe_mcp.applications.samples import APPLICATIONS, recorded_sample
from doe_mcp.replay import fixture_manifest, load_replay_context
from doe_mcp.workflows import freeze

TITLES = {"geothermal-discovery": "Geothermal dataset discovery", "forecast-benchmark": "Grid forecast benchmark lab",
          "weather-package": "Weather package builder", "weather-points": "Multi-point weather packages", "docket-tracker": "DOE docket notice tracker",
          "gcam-comparison": "GCAM comparison receipts",
          "research-linkage": "Research artifact linkage explorer",
          "forecast-panel": "Forecast panel with common cohorts",
          "energy-assumptions": "ATB energy assumptions reader",
          "bpa-observations": "BPA observations for forecast panels"}


def cell(value) -> str:
    if isinstance(value, float):
        value = f"{value:.3f}"
    text = html.escape(str(value if value is not None else "Unknown")).replace("\n", " ")
    for char in ("\\", "[", "]", "`", "*", "_"):
        text = text.replace(char, "\\" + char)
    return text.replace("|", "&#124;")


async def write_applications(root: Path) -> None:
    docs, fixtures = root / "docs", root / "tests" / "fixtures"
    lines = ["# Applications built on DOE-MCP", "",
        "These local command-line applications use read-only tools or declared input files. "
        "Examples use recorded publisher responses or clearly labelled synthetic simulations. They are not live services. "
        "Download a complete sample bundle or run a command to create your own.", "",
        "A server hosts tools. A tool returns data and provenance. A skill describes "
        "a tested workflow. An application combines tools or declared inputs and writes a result bundle. "
        "[Installation and application options](apps.html) · [Servers](index.html#servers-list) "
        "· [Tool reference](reference.html) · [Scientific skills](guide.html#connect-a-client-and-provide-a-skill)", "",
        "Recorded site examples normalize replay retrieval clocks and request IDs for repeatable builds. "
        "The normalized clock is not a capture date. Source data and fixture hashes are preserved. "
        "CLI runs preserve their original tool envelopes.", ""]
    for name in (*APPLICATIONS, "bpa-observations"):
        ctx = load_replay_context(fixtures, root / "sources")
        if name == "research-linkage":
            run = Run(ctx, name, "recorded", fixture_manifest(fixtures))
            files = await research_linkage.build(run, dataset_query="EAGLE-I", resolve_relationships=True)
            report = run.report
        elif name == "bpa-observations":
            report, files = await bpa_observations.recorded_sample(ctx, fixture_manifest(fixtures), normalize=True)
        else:
            report, files = await recorded_sample(ctx, name, fixture_manifest(fixtures))
        if report["mode"] == "recorded":
            clock = f"{ctx.sources.revision}T00:00:00Z"
            report = freeze(report, clock)
            report["retrieval_note"] = "Site-only recorded example: retrieval clocks and request IDs are normalized; source data and fixture capture metadata remain separate. CLI exports retain original invocation envelopes."
            report["site_reference_clock"] = clock
        payloads = {**files, "report.json": json_bytes(report)}
        payloads["manifest.json"] = json_bytes({"application": name, "mode": report["mode"],
            "files": [{"file": n, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}
                      for n, b in sorted(payloads.items())]})
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as output:
            for filename, body in sorted(payloads.items()):
                info = zipfile.ZipInfo(filename, (1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                output.writestr(info, body)
        destination = docs / "data" / "apps" / name
        destination.mkdir(parents=True, exist_ok=True)
        for filename, body in payloads.items():
            (destination / filename).write_bytes(body)
        (destination / "bundle.zip").write_bytes(archive.getvalue())
        label = "Synthetic simulation. Fictitious regions. Runs locally." if report["mode"] == "simulation" else "Recorded example. Runs locally."
        command = "forecast-panel --prepare-bpa" if name == "bpa-observations" else name
        command_options = " --dataset-query EAGLE-I --resolve-relationships" if name == "research-linkage" else ""
        lines += [f"## {TITLES[name]}", "", f"**{label}**", "",
                  f"```bash\ndoe-mcp app {command}{command_options} --output ./{name}-run\n```", "",
                  f"[Download complete bundle](data/apps/{name}/bundle.zip) · "
                  f"[View report and source evidence](data/apps/{name}/report.json) · "
                  f"[File checksums](data/apps/{name}/manifest.json)", ""]
        if name == "geothermal-discovery":
            lines += ["Find GDR registrations through DOE Data Explorer. The recorded FORGE query retains "
                      "publisher metadata and checks the returned repository codes.", "",
                      f"Returned **{report['record_count']} records**. Repository coverage remains **unknown**; "
                      "the catalog total describes this query in DOE Data Explorer, not the whole GDR repository.", "",
                      f"[Inventory CSV](data/apps/{name}/inventory.csv) · [Normalized catalog records](data/apps/{name}/records.json)", "",
                      "Use `--live --query YOUR_TOPIC --rows 3 --page 1` for a bounded publisher query. "
                      "This application never downloads dataset files. A topic match does not verify a well or experiment association.", ""]
        elif name == "forecast-benchmark":
            lines += ["Compare uploaded forecasts with BPA timestamped load samples. "
                "The preset creates retrospective forecasts for illustration; it does not measure prospective skill.", "",
                f"Run status: **{report['status']}**. Matched {report['scoring']['matched']} of {report['scoring']['submitted']} forecasts.", "",
                "| Model | Lead seconds | Matched | MAE MW | RMSE MW | Bias MW |",
                "|---|---:|---:|---:|---:|---:|"]
            for row in report["metrics"]:
                lines.append("| " + " | ".join(cell(row[k]) for k in ["model_id", "lead_seconds", "matched", "mae_mw", "rmse_mw", "bias_mw"]) + " |")
            lines += ["", "Table metrics are rounded to three decimals; the report retains full precision.", "", f"[Forecast input CSV](data/apps/{name}/forecasts.csv) · [Scored rows](data/apps/{name}/scores.csv)", "",
                      "For your forecasts, pass `--forecasts path/to/forecasts.csv` and an explicit "
                      "`--actual-timezone` when the publisher timestamps lack offsets. "
                      "An unscored run retains exclusions and does not claim calculated metrics.", ""]
        elif name == "weather-package":
            lines += ["Build a point-weather CSV and Croissant metadata with a verified CSV checksum. "
                "Coordinates, date range and variables are CLI parameters.", "",
                f"This preset contains **{report['row_count']} days**. "
                "Daymet keeps February 29 and omits December 31 in leap years; it reports modelled grid-cell weather.", "",
                f"[Weather CSV](data/apps/{name}/weather.csv) · [Croissant metadata](data/apps/{name}/weather-croissant.json)", ""]
        elif name == "weather-points":
            lines += ["Package separate Daymet extracts for Oak Ridge and Asheville from one bounded plan. "
                "Each point keeps its own CSV, Croissant metadata, response units, calendar and original envelope evidence.", "",
                f"Plan status: **{report['status']}**. Completed **{report['completed_points']} of {report['requested_points']} points** "
                f"using {report['requests_used']} of {report['request_limit']} allowed HTTP attempts.", "",
                "[Complete walkthrough](demos.html#weather-points) · [One-request budget stop](demos.html#weather-points-budget) · "
                "[Custom plan options](apps.html#multi-point-weather-packages)", "",
                f"[Point plan JSON](data/apps/{name}/plan.json) · [Per-point manifest](data/apps/{name}/points.json)", "",
                "| Point | Coordinates | Daily rows | Calendar dates absent | Units |", "|---|---|---:|---|---|"]
            for point in report["points"]:
                lines.append("| " + " | ".join(cell(v) for v in [point["label"],
                    f"{point['latitude']}, {point['longitude']}", point["row_count"], ", ".join(point["dates_absent"] or []),
                    "; ".join(c["units"] for c in (point["columns"] or []))]) + " |")
            lines += ["", "Daymet values are modelled grid-cell estimates. Each point's calendar omits December 31, 2024; no missing values are filled.", ""]
            for point in report["points"]:
                lines += [f"{point['label']}: " + " · ".join(
                    f"[{('Weather CSV' if file['file'].endswith('.csv') else 'Croissant metadata')}](data/apps/{name}/{file['file']})"
                    for file in point["files"]), ""]
        elif name == "gcam-comparison":
            lines += [
                f"[Selection plan JSON](data/apps/{name}/plan.json) · [Receipt CSV](data/apps/{name}/receipts.csv) · "
                f"[Receipts with source notes](data/apps/{name}/receipts.json) · [Pair assessments](data/apps/{name}/comparisons.json)", "",
                "Select exact rows from released GCAM input tables and place their values side by side. "
                "Each value retains a file, row, column, source note and evidence reference. "
                "No arithmetic or unit conversion is performed.", "",
                "The preset follows the publisher's country mappings for Japan, Indonesia, Kenya and Canada. "
                "Indonesia maps to the legacy **Southeast Asia** region; that value is not an Indonesia observation. "
                "The soil table uses numeric region IDs and prints `Units: NA`; its source description explains recovery in years. "
                "The 2100 desalination energy and cost fields are different inputs with different units.", "",
                "| Selection | Column | Original value | Region convention and value | Publisher unit statement |",
                "|---|---|---|---|---|"]
            for receipt in report["receipts"]:
                mapping = receipt["region_mapping"]
                region = f"{mapping['region_key']}: {mapping['join_value']}" if mapping else "No country mapping requested"
                for column, value in receipt["selected_values"].items():
                    lines.append("| " + " | ".join(cell(v) for v in [receipt["id"], column, value, region,
                        "; ".join(receipt["units"]["publisher_statements"]) or "Unspecified"]) + " |")
            lines += ["", "| Left selection | Right selection | Receipt relationship | Arithmetic |",
                      "|---|---|---|---|"]
            for pair in report["comparisons"]:
                lines.append("| " + " | ".join(cell(pair[k]) for k in ["left", "right", "relationship", "arithmetic"]) + " |")
            lines += ["", "A relationship describes table and field identity, not scientific interchangeability. "
                "The report retains each full row and its original envelope. Blank publisher values stay null.", "",
                "Download the plan, edit its exact filters and selected columns, then run:", "",
                "```bash\ndoe-mcp app gcam-comparison --plan ./plan.json --output ./gcam-custom\n```", ""]
        elif name == "research-linkage":
            lines += ["Search literature, dataset and software catalogs, then inspect source-linked inventory, "
                "shared DOI identity and typed publisher relationship assertions separately. "
                "This recorded example follows one EAGLE-I IsPartOf assertion by DOI. The three discovery topics "
                "are independent; co-returned records do not establish relationships.", "",
                f"Returned **{len(report['records'])} records** and **{len(report['explicit_relationships'])} explicit publisher assertion**. "
                f"One-hop follow-up used **{report['relationship_resolution']['requests_used']} of "
                f"{report['relationship_resolution']['request_limit']} allowed requests**.", "",
                "| Publisher relationship | Target DOI | Resolution | Candidate source records |",
                "|---|---|---|---|"]
            for edge in report['explicit_relationships']:
                followup = edge['followup']
                candidates = "; ".join(candidate['node_id'] for candidate in followup['candidates']) or "None returned"
                lines.append("| " + " | ".join(cell(value) for value in
                    [edge['relationship'], edge['target_identifier'], followup['status'], candidates]) + " |")
            lines += ["", "**Ambiguous means two source records share the target DOI.** OSTI.GOV and DOE Data Explorer "
                "both returned a matching record; this does not establish two different artifacts. "
                "The receipt retains both candidates and the originating publisher assertion with evidence pointers.", "",
                "Only the original typed DOI assertions enter follow-up. Exact normalized DOI matching is required; "
                "titles, topics, grants and contracts never create edges. Unknown totals, failed sources and request limits "
                "cannot establish uniqueness or absence. No DOI landing page, repository or further relationship is fetched.", "",
                f'<a download href="data/apps/{name}/inventory.csv">Inventory CSV</a> · '
                f'<a download href="data/apps/{name}/linkage.json">Linkage receipt</a> · '
                f'<a download href="data/apps/{name}/report.json">Download original assertions and follow-up evidence</a>', "",
                "Use `--live --query YOUR_TOPIC` for one topic across the collections, or set separate "
                "`--literature-query`, `--dataset-query` and `--software-query` values. "
                "`--rows` and `--page-budget` bound discovery. Add `--resolve-relationships` for one hop and "
                "`--relationship-request-budget 4` to cap follow-up HTTP attempts, including retries and redirects. "
                "At most eight distinct original targets are searched. [Resolution rules and recorded evidence](research-relationships.html).", ""]

        elif name == "forecast-panel":
            lines += ["This example generates two fictitious regions, two illustrative forecast series and two lead times. "
                "It is a deterministic synthetic simulation, not publisher data or a real-world performance result. "
                "The measurement basis is five-minute instantaneous electric-power samples in MW.", "",
                "Each model and persistence uses exactly the same eligible targets. In this preset's cross-region intersection mode, "
                "both regions also use the same target timestamps per lead. Missing peer forecasts and missing actuals remain "
                "explicit exclusions; persistence only sees observations available by issuance.", "",
                f"Status: **{report['status']}**. Included **{report['coverage']['included_region_lead_targets']}** of "
                f"**{report['coverage']['expected_region_lead_targets']}** declared region/lead/target slots. No ranking is produced.", "",
                f"- [Input plan JSON](data/apps/{name}/plan.json)",
                f"- [Simulated actuals CSV](data/apps/{name}/actuals.csv)",
                f"- [Simulated forecasts CSV](data/apps/{name}/forecasts.csv)",
                f"- [Included targets CSV](data/apps/{name}/included-targets.csv)",
                f"- [Row exclusions CSV](data/apps/{name}/row-exclusions.csv)",
                f"- [Metrics CSV](data/apps/{name}/metrics.csv)",
                f"- [Cohorts JSON](data/apps/{name}/cohorts.json)", "",
                "| Region | Lead seconds | Series | Common targets | MAE MW | RMSE MW | Bias MW |",
                "|---|---:|---|---:|---:|---:|---:|"]
            for metric in report["metrics"]:
                lines.append("| " + " | ".join(cell(v) for v in [metric["region_id"], metric["lead_seconds"],
                    metric["model_id"] or "persistence", metric["count"], metric["mae"], metric["rmse"], metric["bias"]]) + " |")
            lines += ["", "Display metrics are rounded to three decimals. The report retains full precision and every scored or excluded slot.", "",
                "Import your own declared CSVs with `--plan`, `--actuals` and `--forecasts`. The import preserves raw input hashes "
                "and attribution but cannot establish that supplied observations, issuance times or availability times are historically true. "
                "A simulation declaration remains simulation on reimport. [Input format and measurement rules](apps.html#forecast-panel-with-common-cohorts).", ""]
        elif name == "bpa-observations":
            lines += ["Prepare real recorded BPA Load observations for the existing forecast panel. "
                "This example imports **24 five-minute instantaneous MW samples**; it generates **zero forecasts**. "
                "All **24 availability timestamps are unknown**, so there are **zero issuance-time baseline candidates**. "
                "Retrieval time and Last-Modified do not establish when a sample was available to a forecasting system.", "",
                "The raw local timestamps use the explicitly declared `America/Los_Angeles` timezone assumption. "
                "The original normalized replay envelope, SHA256 checksum and row-bound evidence receipts remain downloadable. "
                "This structural consistency check does not authenticate caller-supplied files as publisher originals.", "",
                f"- [Prepared actuals CSV](data/apps/{name}/actuals.csv)",
                f"- [Observation and evidence receipts](data/apps/{name}/observation-receipts.json)",
                f"- [Recorded BPA input envelope](data/apps/{name}/bpa-envelope-01.json)", "",
                "| Returned observations | Unknown availability | Baseline candidates | Generated forecasts |",
                "|---:|---:|---:|---:|", "|24|24|0|0|", "",
                "Unknown availability stays blank in the CSV. These outcomes can support separately labelled ex-post model-only "
                "scores when you supply actual forecast inputs; they cannot supply persistence by issuance. "
                "No prospective model skill is claimed. [Preparation options and evidence format](apps.html#bpa-observation-preparation).", ""]
        elif name == "energy-assumptions":
            lines += ["Read technology cost and performance assumptions from one pinned ATB edition. "
                "Every row retains its scenario, projection year, technology/resource detail, units and financial qualifiers.", "",
                f"This preset reads **ATB {report['edition']} {report['release']}** and returns "
                f"**{len(report['records'])} of {report['total_matches']} matching rows**. "
                f"Selection status: **{report['selection_status']}**. "
                "A page of qualified assumptions is not a project-specific estimate.", "",
                f"Currency basis: {cell(report['currency_basis'])}.", "",
                "| Technology detail | Scenario | Projection year | Financial case | Tax credit | CRP | Metric | Units | Value |",
                "|---|---|---:|---|---|---:|---|---|---:|"]
            for record in report["records"]:
                row = record["values"]
                lines.append("| " + " | ".join(cell(row.get(key)) for key in
                    ["techdetail", "scenario", "core_metric_variable", "core_metric_case", "tax_credit_case", "crpyears", "core_metric_parameter", "units", "value"]) + " |")
            lines += ["", "Displayed numbers are rounded to three decimals; JSON and CSV retain the parsed publisher values.", "",
                f"[Assumptions CSV](data/apps/{name}/assumptions.csv) · [Qualified rows and evidence pointers](data/apps/{name}/assumptions.json)", "",
                "Pass `--edition 2025` for the separately pinned 2025 release, and `--filters` for exact JSON qualifiers. "
                "No edition is treated as latest, and differing currency bases are not converted or blended. "
                "[ATB reader and PVWatts activation limits](energy-readers.html).", "",
                "PVWatts remains **proposed**: no user key, model call or real model recording is present. "
                "The report contains no fabricated photovoltaic production output.", ""]
        else:
            lines += ["Track Federal Register DOE notices, retain separate publication/effective/comment dates, "
                "group publisher-supplied docket IDs, and compare saved snapshots. "
                "Regulations.gov document metadata is a **gated integration**, awaiting a real recording after "
                "the public exploration key returned HTTP 429. No comment bodies or attachments are collected.", "",
                f"This bounded snapshot contains **{len(report['documents'])} notices**. "
                f"Complete pagination: **{str(report['pagination']['complete']).lower()}**. "
                "Absence in a snapshot never means deletion or withdrawal.", "",
                "| Notice | Title | Publication | Comment close |",
                "|---|---|---|---|"]
            for row in report["documents"]:
                lines.append("| " + " | ".join(cell(row.get(k)) for k in ["document_number", "title", "publication_date", "comments_close_on"]) + " |")
            lines += ["", f"[Notice CSV](data/apps/{name}/notices.csv)", ""]
        lines += ["### Scope and limits", ""] + ["- " + cell(note) for note in report["limitations"]] + [""]
    (docs / "applications.md").write_text("\n".join(lines))
