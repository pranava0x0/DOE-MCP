"""Collect bounded ATB pages without confusing a page with a complete selection."""
from __future__ import annotations

from .adapters.atb import validate_query
from .adapters.base import RequestBudget, RequestBudgetExceeded, request_budget
from .core.errors import InvalidQuery, SourceSchemaChanged


async def collect(call, *, edition: int, filters: dict, rows: int = 50,
                  row_budget: int = 500, page_budget: int = 10,
                  request_limit: int = 4) -> tuple[dict, list]:
    validate_query(filters, rows, 0)
    if not filters or any(type(v) is not int or not 1 <= v <= ceiling for v, ceiling in
                          ((row_budget, 5000), (page_budget, 100), (request_limit, 24))):
        raise InvalidQuery("complete exports require exact filters, row budget 1–5000, page budget 1–100 and request limit 1–24")
    pages, seen, offset, total, identity = [], set(), 0, None, None
    budget = RequestBudget(request_limit)
    token = request_budget.set(budget)
    reason = "page_budget_exhausted"
    try:
        for _ in range(page_budget):
            size = min(rows, row_budget - offset)
            if size == 0:
                reason = "row_budget_exhausted"
                break
            try:
                env = await call("tech.read_atb", edition=edition, filters=filters, rows=size, offset=offset)
            except RequestBudgetExceeded:
                reason = "request_budget_exhausted"
                break
            data = env.data
            current = (data["edition"], data["release"], data["asset_sha256"], data["columns"],
                       data["currency_basis"], data["currency_basis_source"])
            count = data["total_matches"]
            records = data["records"]
            if (data["filters"] != filters or data["offset"] != offset or
                    data["returned"] != len(records) or len(records) > size or
                    (count is not None and (type(count) is not int or count < offset + len(records)))):
                raise SourceSchemaChanged("ATB export page disagrees with its selection or count")
            if pages and (current != identity or count != total):
                raise SourceSchemaChanged("ATB release or total changed during export")
            identity, total = current, count
            identifiers = [r["row_number"] for r in records]
            if len(set(identifiers)) != len(identifiers) or seen.intersection(identifiers):
                raise SourceSchemaChanged("ATB export repeated source rows across pages")
            seen.update(identifiers)
            pages.append(env)
            offset += len(records)
            if total is not None and offset == total:
                reason = "all_matching_rows"
                break
            if not records or env.coverage.pagination.value == "unknown":
                reason = "unknown_extent"
                break
        else:
            if offset == row_budget:
                reason = "row_budget_exhausted"
    finally:
        request_budget.reset(token)
    return {"status": "complete" if reason == "all_matching_rows" else "incomplete",
            "stop_reason": reason, "total_matches": total, "returned": offset,
            "rows_per_page": rows, "row_budget": row_budget, "page_budget": page_budget,
            "request_limit": request_limit, "requests_used": budget.used,
            "request_accounting": "HTTP attempts including retries and redirects; cache hits use zero; replay counts recorded fetches",
            "pages": [{"page": i + 1, "offset": p.data["offset"], "returned": p.data["returned"],
                       "pagination": p.coverage.pagination.value} for i, p in enumerate(pages)]}, pages
