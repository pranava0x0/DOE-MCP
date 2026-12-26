"""Publish a comparison of two recorded ATB selections, with both inputs."""
from pathlib import Path
import tempfile

from doe_mcp.applications.bundle import Run, export_bundle
from doe_mcp.applications import compare, energy_assumptions
from doe_mcp.replay import fixture_manifest, load_replay_context
from doe_mcp.workflows import freeze


async def write_comparison(root: Path) -> None:
    destination = root / 'docs/data/bundle-comparison'
    fixtures = root / 'tests/fixtures'
    with tempfile.TemporaryDirectory() as directory:
        temporary = Path(directory)
        for label, rows in [('before', 10), ('after', 5)]:
            ctx = load_replay_context(fixtures, root / 'sources')
            run = Run(ctx, 'energy-assumptions', 'recorded', fixture_manifest(fixtures))
            files = await energy_assumptions.build(run, rows=rows)
            report = freeze(run.report, f'{ctx.sources.revision}T00:00:00Z')
            report['retrieval_note'] = 'Site example with normalized replay clocks; these are two selections of the same recorded release.'
            export_bundle(temporary / label, report, files)
        report, files = compare.build(temporary / 'before', temporary / 'after')
        export_bundle(temporary / 'comparison', report, files)
        for label in ('before', 'after', 'comparison'):
            target = destination / label
            target.mkdir(parents=True, exist_ok=True)
            for file in (temporary / label).iterdir():
                (target / file.name).write_bytes(file.read_bytes())
