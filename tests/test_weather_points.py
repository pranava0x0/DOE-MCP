"""Recorded multi-point packages, independent file checks and adverse mutations."""
from __future__ import annotations

import copy
import csv
import hashlib
import io
import json
from pathlib import Path

import pytest

from doe_mcp.adapters.base import RequestBudget, RequestBudgetExceeded, request_budget
from doe_mcp.applications.bundle import Run, export_bundle
from doe_mcp.applications.weather_points import PRESET, build, validate_plan
from doe_mcp.core.errors import InvalidQuery, SourceSchemaChanged, SourceUnavailable, SourceNotActivated
from doe_mcp.replay import fixture_manifest
from doe_mcp.workflows import run_workflow

ROOT = Path(__file__).resolve().parents[1]


def pointer(document, path):
    for part in path.strip('/').split('/'):
        document = document[int(part)] if isinstance(document, list) else document[part]
    return document


async def test_two_points_keep_separate_files_units_calendar_and_source_receipts(ctx, tmp_path):
    run = Run(ctx, 'weather-points', 'recorded')
    files = await build(run)
    assert run.report['status'] == 'complete'
    assert run.report['completed_points'] == run.report['requested_points'] == 2
    assert run.report['requests_used'] == 2
    assert len(run.report['steps']) == 2
    assert json.loads(files['plan.json']) == PRESET
    assert json.loads(files['points.json'])['calendar_dates_absent'] == ['2024-12-31']
    values = {}
    for point in run.report['points']:
        metadata = json.loads(files[point['id'] + '-croissant.json'])
        resource, = metadata['distribution']
        csv_bytes = files[resource['contentUrl']]
        assert resource['name'] == point['id'] + '-weather.csv'
        assert hashlib.sha256(csv_bytes).hexdigest() == resource['sha256']
        assert int(resource['contentSize']) == len(csv_bytes)
        records = list(csv.DictReader(io.StringIO(csv_bytes.decode())))
        fields = metadata['recordSet'][0]['field']
        assert {f['source']['extract']['column'] for f in fields} == set(records[0])
        assert len(records) == point['row_count'] == 5
        assert records[0]['date'] == '2024-12-26' and records[-1]['date'] == '2024-12-30'
        values[point['id']] = float(records[0]['tmax (deg c)'])
        assert point['columns'][0]['units'] == 'deg c'
        assert point['dates_absent'] == ['2024-12-31']
        assert point['publisher_citation'] == metadata['citation']
        for receipt in point['evidence']:
            evidence = pointer(run.report, receipt['pointer'])
            assert evidence['id'] == receipt['evidence_ref']
            env = run.report['steps'][point['step']]['envelope']
            assert evidence['source_ref'] in {s['id'] for s in env['provenance']}
        for artifact in point['files']:
            content = files[artifact['file']]
            assert len(content) == artifact['bytes']
            assert hashlib.sha256(content).hexdigest() == artifact['sha256']
    assert values == {'oak-ridge':14.51, 'asheville':11.67}
    export_bundle(tmp_path/'bundle', run.report, files)
    manifest = json.loads((tmp_path/'bundle/manifest.json').read_bytes())
    assert len(manifest['files']) == 7
    assert request_budget.get() is None


async def test_budget_stop_preserves_unread_point_as_unknown(ctx):
    run = Run(ctx, 'weather-points', 'recorded')
    plan = copy.deepcopy(PRESET)
    plan['request_limit'] = 1
    files = await build(run, plan=plan)
    assert run.report['status'] == 'incomplete'
    assert run.report['stop_reason'] == 'request_budget_exhausted'
    assert run.report['requests_used'] == 1
    first, unread = run.report['points']
    assert first['status'] == 'complete' and first['row_count'] == 5
    assert unread['status'] == 'not_read_budget' and unread['row_count'] is None
    assert unread['evidence'] == unread['files'] == []
    assert unread['calendar'] is unread['columns'] is unread['step'] is None
    assert not any(name.startswith('asheville') for name in files)
    assert len(run.report['steps']) == 1
    assert request_budget.get() is None


async def test_cached_point_reads_use_zero_new_attempts_and_keep_fetch_metadata(ctx):
    initial = Run(ctx, 'weather-points', 'recorded')
    await build(initial)
    run = Run(ctx, 'weather-points', 'recorded')
    await build(run, plan={**PRESET, 'request_limit':1})
    assert run.report['status'] == 'complete' and run.report['requests_used'] == 0
    for old, new in zip(initial.report['steps'], run.report['steps'], strict=True):
        before, after = old['envelope']['provenance'][0], new['envelope']['provenance'][0]
        assert after['access_path'] == 'cache' and after['retrieved_at'] == before['retrieved_at']


@pytest.mark.parametrize('mutation', ['id', 'duplicate', 'rounded-duplicate', 'latitude', 'longitude',
    'nan', 'giant-integer', 'signed-zero', 'boolean', 'date', 'range', 'huge', 'empty', 'vars', 'unknown-var', 'budget', 'extra', 'late-invalid'])
async def test_entire_plan_is_validated_before_any_point_read(ctx, mutation):
    plan = copy.deepcopy(PRESET)
    if mutation == 'id':
        plan['points'][0]['id'] = '../unsafe'
    if mutation == 'duplicate':
        plan['points'][1]['id'] = 'oak-ridge'
    if mutation == 'rounded-duplicate':
        plan['points'][1].update(latitude=35.931301, longitude=-84.310401)
    if mutation == 'latitude':
        plan['points'][0]['latitude'] = 91
    if mutation == 'longitude':
        plan['points'][0]['longitude'] = -181
    if mutation == 'nan':
        plan['points'][0]['latitude'] = float('nan')
    if mutation == 'giant-integer':
        plan['points'][0]['latitude'] = 10**1000
    if mutation == 'signed-zero':
        plan['points'][0].update(latitude=0.0, longitude=0.0)
        plan['points'][1].update(latitude=-0.0, longitude=0.0)
    if mutation == 'boolean':
        plan['points'][0]['latitude'] = True
    if mutation == 'date':
        plan['start'] = '2024-02-30'
    if mutation == 'range':
        plan['end'] = '2024-01-01'
    if mutation == 'huge':
        plan['start'], plan['end'] = '1980-01-01', '2024-01-01'
    if mutation == 'empty':
        plan['points'] = []
    if mutation == 'vars':
        plan['variables'] = []
    if mutation == 'unknown-var':
        plan['variables'] = ['not-a-variable']
    if mutation == 'budget':
        plan['request_limit'] = True
    if mutation == 'extra':
        plan['url'] = 'https://example.invalid/'
    if mutation == 'late-invalid':
        plan['points'][1]['latitude'] = 100
    run = Run(ctx, 'weather-points', 'recorded')
    with pytest.raises(InvalidQuery):
        await build(run, plan=plan)
    assert run.report['steps'] == []
    assert not ctx.daymet._fetcher.calls


@pytest.mark.parametrize('defect', ['missing-date', 'units', 'coordinate', 'missing-value', 'failure'])
async def test_bad_second_point_refuses_bundle_and_resets_budget(ctx, monkeypatch, defect):
    run = Run(ctx, 'weather-points', 'recorded')
    original = run.call

    async def changed(tool, **args):
        if args['latitude'] == PRESET['points'][1]['latitude'] and defect == 'failure':
            raise SourceUnavailable('isolated publisher failure')
        env = await original(tool, **args)
        if args['latitude'] == PRESET['points'][1]['latitude']:
            if defect == 'missing-date':
                env.data['days'].pop()
            if defect == 'units':
                env.data['columns'][0]['units'] = None
            if defect == 'coordinate':
                env.data['latitude'] += 1
            if defect == 'missing-value':
                env.data['days'][0]['values']['tmax'] = None
        return env

    monkeypatch.setattr(run, 'call', changed)
    with pytest.raises(SourceUnavailable if defect == 'failure' else SourceSchemaChanged):
        await build(run)
    assert request_budget.get() is None
    # Export is called only after build returns; no partial directory is published.


async def test_source_gate_blocks_whole_plan_before_fetch(ctx):
    from doe_mcp.core.registry import DeclaredState
    ctx.sources.get('ornl-daac').lifecycle.declared_state = DeclaredState.proposed
    with pytest.raises(SourceNotActivated) as err:
        await build(Run(ctx, 'weather-points', 'recorded'))
    assert 'source' in str(err.value).lower()
    assert not ctx.daymet._fetcher.calls


async def test_text_replay_budget_is_enforced_before_recorded_file_read(ctx):
    fetcher = ctx.daymet._fetcher
    token = request_budget.set(RequestBudget(0))
    try:
        with pytest.raises(RequestBudgetExceeded):
            await fetcher.fetch_text('https://daymet.ornl.gov/single-pixel/api/data', {})
    finally:
        request_budget.reset(token)
    assert not fetcher.calls


async def test_demo_captures_include_supplemental_fixture_by_request_identity(ctx):
    report = await run_workflow(ctx, 'weather-points', fixtures=fixture_manifest(ROOT/'tests/fixtures'))
    assert {f['file'] for f in report['fixtures']} == {'ornl-daac.json', 'daymet-points.json'}
    assert report['weather_package']['status'] == 'complete'
    assert report['weather_package']['requests_used'] == 2
    assert len(report['worksheet']['rows']) == 2
    limited = await run_workflow(ctx, 'weather-points-budget')
    # Both points are already cached in this context; budgets count fetches, not calls.
    assert limited['weather_package']['status'] == 'complete'
    assert limited['weather_package']['requests_used'] == 0


def test_plan_copy_does_not_mutate_callers():
    copy_plan = validate_plan(PRESET)
    copy_plan['points'][0]['label'] = 'Changed'
    assert PRESET['points'][0]['label'] == 'Oak Ridge'
