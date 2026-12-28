"""Availability diagnostics must not turn outages or code failures into passes."""
from __future__ import annotations

import json
import sys

import pytest

from doe_mcp.cli import __main__ as cli
from doe_mcp.core.errors import (RateLimited, SourceSchemaChanged,
                                 SourceUnavailable)


@pytest.mark.parametrize("error,status", [
    (RateLimited("publisher asks us to wait", 60), "rate_limited"),
    (SourceUnavailable("service unavailable", 503), "publisher_error"),
    (SourceUnavailable("connection timed out", transport_error="ConnectTimeout"),
     "network_error"),
    (SourceSchemaChanged("required field missing"), "check_failed"),
    (SourceUnavailable("egress cap exceeded"), "check_failed"),
    (SourceUnavailable("authentication required", 401), "check_failed"),
    (RuntimeError("do-not-print-private-debug-data"), "check_failed"),
])
@pytest.mark.parametrize("as_json", [False, True])
def test_probe_failures_remain_failures(ctx, monkeypatch, capsys, error, status, as_json):
    async def probe(context, source_id):
        raise error
    monkeypatch.setattr(cli, "_load_ctx", lambda: ctx)
    monkeypatch.setattr(cli, "_probe", probe)
    monkeypatch.setattr(sys, "argv", ["doe-mcp", "sources", "probe", "osti-gov"]
                        + (["--json"] if as_json else []))
    assert cli.main() == 1
    output = capsys.readouterr().out
    assert "do-not-print-private-debug-data" not in output
    assert status in output
    if as_json:
        report = json.loads(output)
        assert report["all_reachable"] is False
        result = report["results"][0]
        assert result["status"] == status
        assert result["checked_at"]
        if isinstance(error, RateLimited):
            assert result["retry_after_seconds"] == 60
            assert result["http_status"] == 429


def test_probe_continues_after_failure_and_reports_every_selected_source(ctx, monkeypatch, capsys):
    calls = []
    async def probe(context, source_id):
        calls.append(source_id)
        if len(calls) == 1:
            raise SourceUnavailable("service unavailable", 503)
        return 0
    monkeypatch.setattr(cli, "_load_ctx", lambda: ctx)
    monkeypatch.setattr(cli, "_probe", probe)
    monkeypatch.setattr(sys, "argv", ["doe-mcp", "sources", "probe", "--json"])
    assert cli.main() == 1
    expected = sorted(m.id for m in ctx.sources.manifests.values()
                      if m.is_active() and not m.access.credential_ref)
    assert calls == expected
    report = json.loads(capsys.readouterr().out)
    assert len(report["results"]) == len(expected)
    assert report["results"][1]["records"] == 0
    assert report["results"][1]["status"] == "reachable"


def test_successful_probe_returns_success(ctx, monkeypatch, capsys):
    async def probe(context, source_id):
        return None
    monkeypatch.setattr(cli, "_load_ctx", lambda: ctx)
    monkeypatch.setattr(cli, "_probe", probe)
    monkeypatch.setattr(sys, "argv", ["doe-mcp", "sources", "probe", "osti-gov", "--json"])
    assert cli.main() == 0
    report = json.loads(capsys.readouterr().out)
    assert report["all_reachable"] is True
    assert report["results"][0]["records"] is None


async def test_probe_checks_activation_before_calling_an_adapter(ctx, monkeypatch):
    class GateRefused(Exception):
        pass
    def refuse(source_id):
        raise GateRefused
    monkeypatch.setattr(type(ctx.sources), "require_active", lambda self, source_id: refuse(source_id))
    with pytest.raises(GateRefused):
        await cli._probe(ctx, "osti-gov")
