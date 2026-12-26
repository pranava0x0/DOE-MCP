"""CLI for parameterized applications and their recorded presets."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
import sys

from ..adapters.base import close_shared_client
from ..applications import geothermal, compare, bpa_observations, dockets, energy_assumptions, forecast, forecast_panel, gcam, research_linkage, weather, weather_points
from ..applications.samples import APPLICATIONS
from ..applications.bundle import Run, export_bundle
from ..core.credentials import Credentials
from ..core.errors import DoeMcpError, InvalidQuery
from ..replay import fixture_manifest, load_replay_context
from ..runtime import load_context
from .workflows import asset_dir


async def execute(args):
    if args.application == compare.NAME:
        return compare.build(args.before, args.after)
    if args.application == forecast_panel.NAME:
        preparing = args.prepare_bpa or args.bpa_envelope or args.availability_evidence or args.actual_timezone
        if preparing:
            if args.live or args.fixtures or any([args.plan, args.actuals, args.forecasts]):
                raise InvalidQuery("BPA preparation uses local envelopes or the recorded preset, separate from panel CSV scoring")
            if args.prepare_bpa and args.bpa_envelope:
                raise InvalidQuery("choose --prepare-bpa or --bpa-envelope")
            if args.bpa_envelope:
                if len(args.bpa_envelope) > bpa_observations.MAX_ENVELOPES:
                    raise InvalidQuery("BPA preparation allows at most 8 envelopes")
                return bpa_observations.prepare([bpa_observations.read_input(path) for path in args.bpa_envelope],
                    timezone_name=args.actual_timezone, region_id=args.region_id,
                    availability_payload=bpa_observations.read_input(args.availability_evidence) if args.availability_evidence else None)
            if not args.prepare_bpa or args.availability_evidence or args.actual_timezone or args.region_id != "bpat":
                raise InvalidQuery("custom BPA preparation requires --bpa-envelope and --actual-timezone; --prepare-bpa is the fixed recorded preset")
            directory = asset_dir("fixtures")
            try:
                return await bpa_observations.recorded_sample(load_replay_context(directory), fixture_manifest(directory))
            finally:
                await close_shared_client()
        if args.region_id != "bpat":
            raise InvalidQuery("--region-id is only used with --bpa-envelope")
        if args.live or args.fixtures:
            raise InvalidQuery("forecast-panel imports CSVs or runs a simulation; it does not fetch live publishers or replay publisher fixtures")
        supplied = [args.plan, args.actuals, args.forecasts]
        if not any(supplied):
            return forecast_panel.simulation_sample()
        if not all(supplied):
            raise InvalidQuery("forecast-panel imports require --plan, --actuals and --forecasts together")
        return forecast_panel.build(args.plan.read_bytes(), args.actuals.read_bytes(), args.forecasts.read_bytes())
    if args.live:
        source = getattr(args, "source", "")
        server = {"forecast-benchmark": "doe-energy-data", "weather-package": "doe-earth", weather_points.NAME: "doe-earth",
                  "docket-tracker": "doe-research", gcam.NAME: "doe-mcp", "research-linkage": "doe-research", "energy-assumptions": "doe-energy-tech", geothermal.NAME: "doe-research"}[args.application]
        creds = Credentials(values={}, path=Path("/nonexistent"), file_exists=False)
        if args.application == "docket-tracker" and source == "regulations":
            # The source gate precedes any read of the user's key store.
            ctx = load_context(credentials=creds)
            ctx.sources.require_active("regulations-gov-doe")
            creds = Credentials.load().scoped_to(["API_DATA_GOV_KEY"])
            server = "doe-docs"
        ctx = load_context(credentials=creds, server_name=server)
        fixtures = []
    else:
        directory = args.fixtures or asset_dir("fixtures")
        names = (("API_DATA_GOV_KEY",) if args.application == "docket-tracker"
                 and args.source == "regulations" else ())
        ctx, fixtures = load_replay_context(directory, credential_names=names), fixture_manifest(directory)
    run = Run(ctx, args.application, "live" if args.live else "recorded", fixtures)
    try:
        if args.application == geothermal.NAME:
            files = await geothermal.build(run, query=args.query, rows=args.rows, page=args.page)
        elif args.application == "forecast-benchmark":
            files = await forecast.build(run, payload=args.forecasts.read_bytes() if args.forecasts else None,
                                         timezone_name=args.actual_timezone, intervals=args.intervals)
        elif args.application == "weather-package":
            files = await weather.build(run, latitude=args.latitude, longitude=args.longitude, start=args.start, end=args.end, variables=args.variables)
        elif args.application == weather_points.NAME:
            plan = json.loads(args.plan.read_bytes()) if args.plan else None
            files = await weather_points.build(run, plan=plan)
        elif args.application == "energy-assumptions":
            filters = json.loads(args.filters) if args.filters is not None else None
            files = await energy_assumptions.build(run, edition=args.edition, filters=filters, rows=args.rows, offset=args.offset,
                complete=args.complete, row_budget=args.row_budget, page_budget=args.page_budget, request_limit=args.request_limit)
        elif args.application == gcam.NAME:
            plan = gcam.validate_plan(json.loads(args.plan.read_bytes())) if args.plan else None
            files = await gcam.build(run, plan=plan)
        elif args.application == "research-linkage":
            files = await research_linkage.build(run, query=args.query, literature_query=args.literature_query,
                dataset_query=args.dataset_query, software_query=args.software_query, rows=args.rows, page_budget=args.page_budget,
                resolve_relationships=args.resolve_relationships, relationship_request_budget=args.relationship_request_budget)
        else:
            previous = json.loads(args.previous.read_bytes()) if args.previous else None
            if args.source == "regulations":
                files = await dockets.build_regulations(run, docket=args.docket or dockets.DEFAULT_DOCKET,
                    agency_id=args.agency_id, query=args.query, since=args.since, until=args.until,
                    rows=args.rows, page_budget=1 if args.page_budget is None else args.page_budget, previous=previous)
            else:
                files = await dockets.build(run, query=args.query, docket=args.docket, since=args.since, until=args.until,
                                            document_type=args.document_type, rows=args.rows, page_budget=2 if args.page_budget is None else args.page_budget, previous=previous)
        return run.report, files
    finally:
        await close_shared_client()


def cmd_app(args):
    try:
        report, files = asyncio.run(execute(args))
        if args.output:
            print(export_bundle(args.output, report, files))
        else:
            print(json.dumps(report, indent=2, allow_nan=False))
        if report["application"] == "forecast-benchmark":
            counts = report["scoring"]
            print(f"Forecast benchmark status: {report['status']} "
                  f"({counts['matched']} of {counts['submitted']} forecasts matched).", file=sys.stderr)
            if report["status"] == "unscored":
                print("Warning: no forecasts matched usable actuals; no forecast metrics were calculated. "
                      "Evidence and exclusion reasons are available in the report.", file=sys.stderr)
        elif report["application"] == forecast_panel.NAME:
            if report["status"] == "prepared":
                availability = report["availability"]
                print(f"BPA observations prepared: {report['observation_rows']}; unknown availability: {availability['unknown']}; "
                      f"caller-declared baseline candidates: {availability['issuance_time_baseline_candidates']}. No forecasts generated.", file=sys.stderr)
                return 0
            coverage = report["coverage"]
            print(f"Forecast panel mode: {report['mode']}; status: {report['status']}; "
                  f"included {coverage['included_region_lead_targets']} of {coverage['expected_region_lead_targets']} "
                  "declared region/lead/target slots. Inputs are not publisher verified.", file=sys.stderr)
            if report["status"] == "unscored":
                print("Warning: no common eligible targets; model+persistence metrics are null and no ranking is produced. Separate ex-post model-only scores may still be available.", file=sys.stderr)
    except (DoeMcpError, ValueError, OSError) as err:
        raise SystemExit(f"application failed: {err}") from None
    return 0


def register(sub):
    root = sub.add_parser("app", help="run a parameterized DOE data application")
    apps = root.add_subparsers(dest="application", required=True)
    for name in APPLICATIONS:
        parser = apps.add_parser(name)
        parser.add_argument("--live", action="store_true", help="query publishers; default replays recordings")
        parser.add_argument("--fixtures", type=Path)
        parser.add_argument("--output", type=Path, help="write a new complete bundle directory")
        parser.set_defaults(func=cmd_app)
        if name == geothermal.NAME:
            parser.add_argument("--query", default="FORGE")
            parser.add_argument("--rows", type=int, default=3)
            parser.add_argument("--page", type=int, default=1)
        elif name == "forecast-benchmark":
            parser.add_argument("--forecasts", type=Path, help="forecast CSV; default is a retrospective recorded sample")
            parser.add_argument("--actual-timezone", help="explicit IANA timezone for unlabelled BPA times")
            parser.add_argument("--intervals", type=int, default=24)
        elif name == "weather-package":
            parser.add_argument("--latitude", type=float, default=35.9313)
            parser.add_argument("--longitude", type=float, default=-84.3104)
            parser.add_argument("--start", default="2024-12-26")
            parser.add_argument("--end", default="2024-12-31")
            parser.add_argument("--variables", default="tmax")
        elif name == weather_points.NAME:
            parser.add_argument("--plan", type=Path, help="JSON point plan; default packages the two recorded points")
        elif name == "energy-assumptions":
            parser.add_argument("--edition", type=int, default=2024, help="explicit supported edition; recorded preset is ATB 2024 v4.0.0")
            parser.add_argument("--filters", help="JSON object of exact publisher dimension text or null")
            parser.add_argument("--rows", type=int, default=10)
            parser.add_argument("--offset", type=int, default=0)
            parser.add_argument("--complete", action="store_true", help="collect from offset zero until complete or a budget ends")
            parser.add_argument("--row-budget", type=int, default=500)
            parser.add_argument("--page-budget", type=int, default=10)
            parser.add_argument("--request-limit", type=int, default=4, help="HTTP attempts including retries/redirects; cache hits cost zero")
        elif name == gcam.NAME:
            parser.add_argument("--plan", type=Path, help="JSON selections and side-by-side pairs; default is the recorded GCAM preset")
        elif name == "research-linkage":
            parser.add_argument("--query", default="", help="search all three collections with this topic")
            parser.add_argument("--literature-query", default="", help="override literature topic")
            parser.add_argument("--dataset-query", default="", help="override dataset topic")
            parser.add_argument("--software-query", default="", help="override software topic")
            parser.add_argument("--resolve-relationships", action="store_true", help="resolve one hop of original typed DOI assertions")
            parser.add_argument("--relationship-request-budget", type=int, default=4, help="shared HTTP attempt limit for relationship follow-ups (1–24)")
            parser.add_argument("--rows", type=int, help="per-source page size; preset uses recorded sizes")
            parser.add_argument("--page-budget", type=int, default=1)

        elif name == forecast_panel.NAME:
            parser.add_argument("--prepare-bpa", action="store_true", help="prepare a fixed recorded BPA observation example; no forecasts generated")
            parser.add_argument("--bpa-envelope", type=Path, action="append", help="original BPA tool envelope JSON; repeat up to 8 times")
            parser.add_argument("--actual-timezone", help="required caller IANA timezone assumption for local envelope preparation")
            parser.add_argument("--region-id", default="bpat", help="region identifier for prepared BPA actuals")
            parser.add_argument("--availability-evidence", type=Path, help="optional row-bound caller availability assertions; retained unchanged")
            parser.add_argument("--plan", type=Path, help="JSON model/region/lead/window/measurement declaration")
            parser.add_argument("--actuals", type=Path, help="actual CSV with availability timestamps and measurement labels")
            parser.add_argument("--forecasts", type=Path, help="forecast CSV; provide all three inputs or run the labelled simulation")
        else:
            parser.add_argument("--source", choices=["federal-register", "regulations"],
                                default="federal-register",
                                help="default tracks Federal Register notices; Regulations.gov is gated")
            parser.add_argument("--agency-id", default="EERE")
            parser.add_argument("--query", default="")
            parser.add_argument("--docket", default="")
            parser.add_argument("--since", default="")
            parser.add_argument("--until", default="")
            parser.add_argument("--document-type", default="NOTICE")
            parser.add_argument("--rows", type=int, default=5)
            parser.add_argument("--page-budget", type=int)
            parser.add_argument("--previous", type=Path, help="prior report.json with the same search parameters and mode")

    comparison = apps.add_parser(compare.NAME, help="compare two checksum-verified local bundles")
    comparison.add_argument("--before", type=Path, required=True, help="bundle directory or ZIP")
    comparison.add_argument("--after", type=Path, required=True, help="bundle directory or ZIP")
    comparison.add_argument("--output", type=Path, help="write a new comparison bundle")
    comparison.set_defaults(func=cmd_app)
