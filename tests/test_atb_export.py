"""Complete selection, budget stops and step-scoped evidence over pinned recordings."""
from __future__ import annotations

import csv
import io
import json

import pytest

from doe_mcp.adapters.base import RequestBudgetExceeded, request_budget
from doe_mcp.applications.bundle import Run
from doe_mcp.applications.energy_assumptions import build
from doe_mcp.atb_export import collect
from doe_mcp.core.errors import InvalidQuery, SourceSchemaChanged
from doe_mcp.workflows import run_workflow

FILTERS = {"technology": "OffShoreWind", "core_metric_parameter": "Fixed O&M",
           "scenario": "Moderate", "core_metric_variable": "2035"}


def pointer(document, path):
    for part in path.strip('/').split('/'):
        document = document[int(part)] if isinstance(document, list) else document[part]
    return document


async def test_complete_bundle_preserves_all_qualifiers_and_scoped_evidence(ctx):
    run = Run(ctx, 'energy-assumptions', 'recorded')
    files = await build(run, filters=FILTERS, complete=True, rows=50, row_budget=100, page_budget=2)
    report = run.report
    assert report['export']['status'] == 'complete'
    assert report['export']['requests_used'] == 1
    assert report['export']['returned'] == report['total_matches'] == 56
    assert len(report['steps']) == 2
    assert [s['args']['offset'] for s in report['steps']] == [0, 50]
    assert len({r['row_number'] for r in report['records']}) == 56
    for row in report['records']:
        assert pointer(report, row['record_pointer'])['values'] == row['values']
        evidence = pointer(report, row['evidence_pointer'])
        assert evidence['id'] == row['evidence_ref']
        assert f"data row {row['row_number']}" in evidence['record_id']
        assert row['values']['core_metric_variable'] == 2035
        assert row['values']['scenario'] == 'Moderate'
    assert len(list(csv.DictReader(io.StringIO(files['assumptions.csv'].decode())))) == 56
    output = json.loads(files['assumptions.json'])
    assert output['export'] == report['export']
    assert output['currency_basis_source'] == report['currency_basis_source']
    assert request_budget.get() is None


@pytest.mark.parametrize('budgets,reason,count', [
    ({'row_budget':10}, 'row_budget_exhausted', 10),
    ({'page_budget':1}, 'page_budget_exhausted', 50),
])
async def test_budget_stops_preserve_total_and_never_declare_complete(ctx, budgets, reason, count):
    run = Run(ctx, 'energy-assumptions', 'recorded')
    await build(run, filters=FILTERS, complete=True, rows=50, **budgets)
    assert run.report['export']['status'] == 'incomplete'
    assert run.report['export']['stop_reason'] == reason
    assert len(run.report['records']) == count
    assert run.report['total_matches'] == 56
    assert run.report['pagination']['coverage'] == 'truncated'


@pytest.mark.parametrize('mutation', ['repeated', 'total', 'release', 'filters', 'unknown'])
async def test_cross_page_schema_checks_and_unknown_extent(ctx, mutation):
    run = Run(ctx, 'test', 'recorded')
    first_row = None

    async def changed(tool, **args):
        nonlocal first_row
        env = await run.call(tool, **args)
        if args['offset'] == 0:
            first_row = env.data['records'][0]
            if mutation == 'unknown':
                env.data['total_matches'] = None
                from doe_mcp.core.envelope import PaginationCoverage
                env.coverage.pagination = PaginationCoverage.unknown
        else:
            if mutation == 'repeated':
                env.data['records'][0] = first_row
            if mutation == 'total':
                env.data['total_matches'] += 1
            if mutation == 'release':
                env.data['release'] = 'changed'
            if mutation == 'filters':
                env.data['filters'] = {}
        return env

    if mutation == 'unknown':
        summary, _ = await collect(changed, edition=2024, filters=FILTERS)
        assert summary['status'] == 'incomplete'
        assert summary['stop_reason'] == 'unknown_extent'
        assert summary['total_matches'] is None
    else:
        with pytest.raises(SourceSchemaChanged):
            await collect(changed, edition=2024, filters=FILTERS)
    assert request_budget.get() is None


async def test_request_ceiling_retains_already_read_pages(ctx):
    run = Run(ctx, 'test', 'recorded')

    async def limited(tool, **args):
        if args['offset']:
            raise RequestBudgetExceeded('bounded attempt refused')
        return await run.call(tool, **args)

    summary, pages = await collect(limited, edition=2024, filters=FILTERS)
    assert summary['status'] == 'incomplete'
    assert summary['stop_reason'] == 'request_budget_exhausted'
    assert summary['returned'] == 50 and len(pages) == 1
    assert request_budget.get() is None


async def test_empty_exact_selection_is_complete_and_not_a_technology_absence(ctx):
    run = Run(ctx, 'test', 'recorded')
    summary, pages = await collect(run.call, edition=2024, filters={'technology':'offshorewind'})
    assert summary['status'] == 'complete'
    assert summary['returned'] == summary['total_matches'] == 0
    assert len(pages) == 1


@pytest.mark.parametrize('args', [{'row_budget':0}, {'page_budget':True}, {'request_limit':25}, {'filters':{}}, {'rows':51}])
async def test_invalid_limits_refuse_before_read(ctx, args):
    run = Run(ctx, 'test', 'recorded')
    with pytest.raises(InvalidQuery):
        await collect(run.call, edition=2024, **({'filters':FILTERS} | args))
    assert run.report['steps'] == []


async def test_facility_and_relationship_worksheets_point_to_original_envelopes(ctx):
    facility = await run_workflow(ctx, 'facility-status')
    envelope = facility['steps'][0]['envelope']
    assert len(envelope['provenance']) == 2
    refs = {e['id']: e for e in envelope['evidence']}
    for _, rid, effective, evidence_id in facility['worksheet']['rows']:
        assert refs[evidence_id]['record_id'] == rid
        assert refs[evidence_id]['effective_at'] == effective
    relationship = await run_workflow(ctx, 'research-relationships')
    origin, follow = [s['envelope'] for s in relationship['steps']]
    assert follow['data']['status'] == 'ambiguous'
    assert len(relationship['worksheet']['rows']) == 2
    for row in relationship['worksheet']['rows']:
        assert row[1] == 'IsPartOf'
        assert any(e['id'] == row[3] and e['record_id'] == row[0] for e in origin['evidence'])
        sources = {s['id']:s['source_id'] for s in follow['provenance']}
        assert any(e['id'] == row[6] and e['record_id'] == row[5] and sources[e['source_ref']] == row[4]
                   for e in follow['evidence'])


async def test_binary_replay_counts_fetches_but_cached_atb_pages_use_no_requests(ctx):
    run = Run(ctx, 'test', 'recorded')
    first, _ = await collect(run.call, edition=2024, filters=FILTERS, request_limit=1)
    assert first['status'] == 'complete' and first['requests_used'] == 1
    cached, _ = await collect(run.call, edition=2024, filters=FILTERS, request_limit=1)
    assert cached['status'] == 'complete' and cached['requests_used'] == 0


async def test_binary_replay_refuses_before_reading_when_budget_is_spent(ctx):
    from doe_mcp.adapters.base import RequestBudget
    from doe_mcp.atb_releases import RELEASES
    fetcher = ctx.atb._fetcher
    before = len(fetcher.calls)
    token = request_budget.set(RequestBudget(0))
    try:
        with pytest.raises(RequestBudgetExceeded):
            await fetcher.fetch_bytes(RELEASES[2024].url, {})
    finally:
        request_budget.reset(token)
    assert len(fetcher.calls) == before
