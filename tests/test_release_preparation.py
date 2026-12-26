"""Artifact inspection prevents private workspace files entering a release."""
import io
import tarfile
import zipfile

import pytest
from tools.prepare_release import check_sdist, check_wheel


@pytest.mark.parametrize('path', ['research/notes.md', 'design/architecture.md', '.env', 'tests/conftest.py'])
def test_source_distribution_rejects_private_or_unneeded_paths(tmp_path, path):
    output = tmp_path / 'package.tar.gz'
    with tarfile.open(output, 'w:gz') as archive:
        body = b'example'
        entry = tarfile.TarInfo('doe_mcp-0.1/' + path)
        entry.size = len(body)
        archive.addfile(entry, io.BytesIO(body))
    with pytest.raises(ValueError):
        check_sdist(output)


def test_wheel_assets_required_and_private_root_refused(tmp_path):
    output = tmp_path / 'package.whl'
    with zipfile.ZipFile(output, 'w') as archive:
        archive.writestr('doe_mcp/__init__.py', '')
    with pytest.raises(ValueError, match='missing'):
        check_wheel(output)
    with zipfile.ZipFile(output, 'w') as archive:
        for name in ['_sources/a.yaml', '_skills/a/SKILL.md', '_fixtures/a.json', '_schemas/envelope.json', 'research/private.md']:
            archive.writestr('doe_mcp/' + name, '')
    with pytest.raises(ValueError, match='private'):
        check_wheel(output)
