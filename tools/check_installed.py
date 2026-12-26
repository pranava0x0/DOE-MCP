#!/usr/bin/env python3
"""Run with a clean wheel environment's Python, outside the checkout."""
from __future__ import annotations

import asyncio
import os
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    with tempfile.TemporaryDirectory() as directory:
        os.chdir(directory)
        from doe_mcp.cli.workflows import asset_dir
        from doe_mcp.core.skills import read_skill
        from doe_mcp.replay import load_replay_context
        from doe_mcp.workflows import CASES, run_workflow
        from doe_mcp.applications.samples import APPLICATIONS, recorded_sample
        from doe_mcp.applications.bundle import export_bundle
        from doe_mcp.applications.compare import build as compare_bundles
        assert asset_dir('skills').name == '_skills', 'using checkout skills'
        assert asset_dir('fixtures').name == '_fixtures', 'using checkout fixtures'
        skills=list(asset_dir('skills').glob('*/SKILL.md'))
        assert skills and all((p.parent/'bench.yaml').is_file() for p in skills)
        assert all(read_skill(p).name==p.parent.name for p in skills), 'installed skill frontmatter'
        async def check():
            for case in CASES:
                ctx=load_replay_context(asset_dir('fixtures'),keyed=case=='eia')
                report=await run_workflow(ctx,case)
                assert report['steps']
            for name in APPLICATIONS:
                ctx = load_replay_context(asset_dir('fixtures'))
                report, files = await recorded_sample(ctx, name)
                destination = Path(directory) / name
                export_bundle(destination, report, files)
                compared, _ = compare_bundles(destination, destination)
                assert compared['status'] == 'unchanged', name
        asyncio.run(check())
        cli = [sys.executable, '-m', 'doe_mcp.cli']
        subprocess.run([*cli, 'demo', 'evidence', '--output', str(Path(directory) / 'first-evidence')],
                       check=True, capture_output=True, text=True)
        evidence = json.loads((Path(directory) / 'first-evidence/evidence.json').read_bytes())
        assert evidence['steps'][0]['envelope']['evidence'], 'first-run CLI lost its citations'
        client = subprocess.run([*cli, 'demo', 'client'], check=True, capture_output=True, text=True)
        result = json.loads(client.stdout)
        assert result['envelope']['data']['resolved']['id'] == 'nlr'
        assert result['typed_error'] == 'InvalidQuery'
        print('Installed skills, recorded workflows, application exports, bundle comparisons and SDK round trip passed')


if __name__ == '__main__':
    main()
