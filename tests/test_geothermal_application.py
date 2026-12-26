"""Geothermal discovery uses actual recorded GDR metadata and existing gates."""
import pytest
from doe_mcp.applications.bundle import Run
from doe_mcp.applications import geothermal
from doe_mcp.core.errors import DoeMcpError


async def test_gdr_page_keeps_coverage_and_evidence(ctx):
    run = Run(ctx, geothermal.NAME, "recorded")
    files = await geothermal.build(run)
    assert run.report["record_count"] == 3
    assert run.report["repository_coverage"] == "unknown"
    assert run.report["coverage"]["pagination"] == "truncated"
    envelope = run.report["steps"][0]["envelope"]
    assert envelope["data"]["repository_scope"]["returned_codes_checked"]
    assert len(envelope["evidence"]) >= 3
    assert b"/steps/0/envelope/data/datasets/0" in files["inventory.csv"]
    assert len(ctx.osti._fetcher.calls) == 1


async def test_gdr_source_gate_precedes_fetch(ctx):
    ctx.sources.manifests["osti-data-explorer"].lifecycle.declared_state = type(ctx.sources.manifests["osti-data-explorer"].lifecycle.declared_state)("proposed")
    with pytest.raises(DoeMcpError):
        await geothermal.build(Run(ctx, geothermal.NAME, "recorded"))
    assert not ctx.osti._fetcher.calls
