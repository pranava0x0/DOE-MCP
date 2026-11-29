"""Separate Daymet point packages under one validated plan and HTTP budget."""
from __future__ import annotations

import copy
from datetime import date, timedelta
import hashlib
import math
import re

from ..adapters.base import RequestBudget, RequestBudgetExceeded, request_budget
from ..core.errors import InvalidQuery
from .bundle import json_bytes
from .weather import package

NAME = "weather-points"
PRESET = {"format_version": "1", "start": "2024-12-26", "end": "2024-12-31",
          "variables": ["tmax"], "request_limit": 4,
          "points": [{"id": "oak-ridge", "label": "Oak Ridge", "latitude": 35.9313, "longitude": -84.3104},
                     {"id": "asheville", "label": "Asheville", "latitude": 35.5951, "longitude": -82.5515}]}


def validate_plan(plan: dict) -> dict:
    if (not isinstance(plan, dict) or set(plan) != set(PRESET) or plan.get("format_version") != "1"
            or type(plan.get("request_limit")) is not int or not 1 <= plan["request_limit"] <= 24
            or not isinstance(plan.get("points"), list) or not 1 <= len(plan["points"]) <= 8):
        raise InvalidQuery("weather plan needs version 1, dates, explicit variables, 1–8 points and request_limit 1–24")
    try:
        if not all(isinstance(plan[k], str) for k in ("start", "end")):
            raise ValueError
        first, last = date.fromisoformat(plan["start"]), date.fromisoformat(plan["end"])
        days = (last - first).days + 1
        if (plan["start"] != first.isoformat() or plan["end"] != last.isoformat()
                or not 1 <= days <= 3660 or days * len(plan["points"]) > 10000
                or (days == 1 and first.timetuple().tm_yday == 366)):
            raise ValueError
    except (ValueError, TypeError):
        raise InvalidQuery("weather dates must be ordered ISO dates, at most 3660 days per point and 10000 requested point-days") from None
    variables = plan["variables"]
    if (not isinstance(variables, list) or not variables or not all(isinstance(v, str) and v and v == v.strip() for v in variables)
            or len(variables) != len(set(variables))):
        raise InvalidQuery("weather variables must be an explicit list of distinct publisher names")
    ids, coordinates = set(), set()
    for point in plan["points"]:
        if (not isinstance(point, dict) or set(point) != {"id", "label", "latitude", "longitude"}
                or not isinstance(point["id"], str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,39}", point["id"])
                or not isinstance(point["label"], str) or not point["label"].strip() or len(point["label"]) > 120):
            raise InvalidQuery("each weather point needs a safe unique id, a label, latitude and longitude")
        for key, bound in (("latitude", 90), ("longitude", 180)):
            value = point[key]
            if type(value) not in (int, float) or not -bound <= value <= bound or not math.isfinite(value):
                raise InvalidQuery("weather coordinates must be finite and inside latitude/longitude bounds")
        coordinate = (round(point["latitude"], 4), round(point["longitude"], 4))
        if point["id"] in ids or coordinate in coordinates:
            raise InvalidQuery("weather point ids and coordinates rounded to publisher precision must be distinct")
        ids.add(point["id"])
        coordinates.add(coordinate)
    return copy.deepcopy(plan)


async def build(run, *, plan: dict | None = None):
    plan = validate_plan(PRESET if plan is None else plan)
    # Validate every selection before the first read, through the active source gate.
    manifest = run.ctx.sources.require_active("ornl-daac")
    params = run.ctx.daymet.params_for(manifest)
    run.ctx.daymet._checked_variables(plan["variables"], params)
    run.ctx.daymet._checked_range(plan["start"], plan["end"], params)
    budget = RequestBudget(plan["request_limit"])
    token = request_budget.set(budget)
    points, files, stopped = [], {}, False
    try:
        for point in plan["points"]:
            entry = {**point, "status": "not_read_budget", "row_count": None, "step": None,
                     "evidence": [], "files": [], "columns": None, "calendar": None,
                     "dates_absent": None, "returned_coordinates": None,
                     "requested_range": {"from": plan["start"], "to": plan["end"]},
                     "returned_range": None, "calendar_check": "not_read"}
            points.append(entry)
            if stopped:
                continue
            inputs = {k: point[k] for k in ("latitude", "longitude")}
            inputs.update(start=plan["start"], end=plan["end"], variables=",".join(plan["variables"]))
            try:
                env = await run.call("earth.get_daymet_point", **inputs)
            except RequestBudgetExceeded:
                stopped = True
                continue
            payload, metadata = package(env.data, **inputs)
            csv_name, metadata_name = point["id"] + "-weather.csv", point["id"] + "-croissant.json"
            metadata["name"] = point["id"] + "-weather"
            metadata["distribution"][0].update(name=csv_name, contentUrl=csv_name)
            files[csv_name], files[metadata_name] = payload, json_bytes(metadata)
            step = len(run.report["steps"]) - 1
            entry.update(status="complete", row_count=len(env.data["days"]), step=step,
                returned_coordinates={"latitude": env.data["latitude"], "longitude": env.data["longitude"]},
                columns=env.data["columns"], calendar=env.data["calendar"],
                returned_range=env.data["returned_range"], calendar_check="complete",
                dates_absent=env.data.get("dates_absent", []),
                publisher_citation=env.data["publisher_citation"],
                evidence=[{"evidence_ref": e.id, "pointer": f"/steps/{step}/envelope/evidence/{i}"}
                          for i, e in enumerate(env.evidence)],
                files=[{"file": name, "bytes": len(files[name]), "sha256": hashlib.sha256(files[name]).hexdigest()}
                       for name in (csv_name, metadata_name)])
    finally:
        request_budget.reset(token)
    first, last = date.fromisoformat(plan["start"]), date.fromisoformat(plan["end"])
    requested_dates = [first + timedelta(days=i) for i in range((last - first).days + 1)]
    calendar_absent = [d.isoformat() for d in requested_dates if d.timetuple().tm_yday == 366]
    index = {"format_version": "1", "status": "incomplete" if stopped else "complete",
             "stop_reason": "request_budget_exhausted" if stopped else "all_points_packaged",
             "request_limit": budget.limit, "requests_used": budget.used,
             "request_accounting": "HTTP attempts including retries and redirects; cache hits use zero; replay counts recorded fetches",
             "requested_points": len(points), "completed_points": sum(p["status"] == "complete" for p in points),
             "expected_rows_per_point": len(requested_dates) - len(calendar_absent),
             "calendar_dates_absent": calendar_absent,
             "selection": {k: plan[k] for k in ("start", "end", "variables")}, "evidence_document": "report.json", "points": points}
    run.report.update(label="Multi-point weather packages", parameters=plan, **index)
    run.report["limitations"] += [
        "Each point remains a separate modelled 1 km grid-cell extract, not a station observation. Distinct query coordinates do not prove distinct grid cells; the service gives no cell centre.",
        "Every completed point has a complete Daymet calendar and its own response-derived units, citation, CSV hash and Croissant field mapping. Leap day is retained and December 31 is omitted in leap years.",
        "No missing dates or measurements are imputed, and values are not averaged or joined across points. Coordinate echoes retain the publisher's four-decimal precision.",
        "A request-budget stop retains completed points and explicitly lists unread points with unknown row counts. A publisher failure or malformed extract refuses the bundle before publication.",
        "The top-level manifest hashes exported bytes; report envelopes preserve original fetch and cache metadata. Replay clocks describe execution, with fixture capture dates separate."]
    files.update({"plan.json": json_bytes(plan), "points.json": json_bytes(index)})
    return files
