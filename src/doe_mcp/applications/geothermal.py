"""GDR registrations discovered through DOE Data Explorer, with bounded coverage."""
from __future__ import annotations

import csv
import io

from .bundle import json_bytes

NAME = "geothermal-discovery"


async def build(run, *, query: str = "FORGE", rows: int = 3, page: int = 1):
    env = await run.call("research.search_datasets", query=query, site_code="DOE-GDR",
                         rows=rows, page=page, detailed=True)
    records = env.data["datasets"]
    run.report.update({"parameters": {"query": query, "site_code": "DOE-GDR", "rows": rows, "page": page},
        "record_count": len(records), "catalog_matches": env.data["total_matches"],
        "coverage": env.coverage.model_dump(mode="json"),
        "repository_coverage": "unknown",
        "limitations": ["This is a bounded page of GDR registrations in DOE Data Explorer, not the complete GDR repository.",
            "The publisher's returned repository codes are checked. Topic matching uses the publisher's search semantics.",
            "Records provide catalog metadata and publisher links. No files, landing pages or scientific measurements are downloaded.",
            "A FORGE topic match does not establish a verified well, experiment or project association."]})
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["source_id", "record_id", "title", "doi", "report_pointer"])
    for index, row in enumerate(records):
        values = [row["source_id"], row["id"], row["title"], row.get("doi", ""),
                  f"/steps/0/envelope/data/datasets/{index}"]
        writer.writerow(["'" + str(v) if str(v).lstrip().startswith(("=", "+", "-", "@")) else v for v in values])
    return {"inventory.csv": output.getvalue().encode(), "records.json": json_bytes(records)}
