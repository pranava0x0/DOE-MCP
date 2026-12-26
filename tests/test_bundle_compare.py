"""Local comparison boundaries over real recorded application exports."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import zipfile

import pytest

from doe_mcp.applications import compare
from doe_mcp.applications.bundle import Run, export_bundle
from doe_mcp.applications.weather import build as weather
from doe_mcp.core.errors import InvalidQuery

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
async def bundle(ctx, tmp_path):
    run = Run(ctx, "weather-package", "recorded")
    files = await weather(run, latitude=35.9313, longitude=-84.3104,
                          start="2024-12-26", end="2024-12-31", variables="tmax")
    export_bundle(tmp_path / "before", run.report, files)
    return run.report, files, tmp_path / "before"


async def test_identical_and_retrieval_only_changes(bundle, tmp_path):
    original, files, before = bundle
    report, _ = compare.build(before, before)
    assert report["status"] == "unchanged"
    changed = copy.deepcopy(original)
    env = changed["steps"][0]["envelope"]
    env["provenance"][0]["retrieved_at"] = "2026-12-25T00:00:00Z"
    env["_execution"]["request_id"] = "another-run"
    after = tmp_path / "after"
    export_bundle(after, changed, files)
    report, outputs = compare.build(before, after)
    assert report["status"] == "retrieval_only"
    assert report["change_counts"] == {"retrieval": 2}
    assert json.loads(outputs["before-report.json"]) == original
    assert json.loads(outputs["after-report.json"]) == changed


async def test_data_units_coverage_assumptions_and_missing_are_distinct(bundle, tmp_path):
    original, files, before = bundle
    changed = copy.deepcopy(original)
    step = changed["steps"][0]
    step["args"]["latitude"] = 40
    env = step["envelope"]
    env["data"]["days"][0]["values"]["tmax"] = None
    env["data"]["columns"][0]["units"] = "changed unit"
    env["coverage"]["pagination"] = "unknown"
    env["provenance"][0]["dataset_version"] = "another release"
    changed["new_nullable"] = None
    after = tmp_path / "after"
    export_bundle(after, changed, files)
    report, _ = compare.build(before, after)
    assert set(report["change_counts"]) == {"assumptions", "source_data", "units", "coverage", "provenance", "results"}
    addition = next(c for c in report["changes"] if c["pointer"] == "/new_nullable")
    assert addition["operation"] == "add" and "before" not in addition and addition["after"] is None


async def test_zip_and_cli_need_no_runtime(bundle, tmp_path, monkeypatch):
    _, _, before = bundle
    archive = tmp_path / "bundle.zip"
    with zipfile.ZipFile(archive, "w") as out:
        for path in before.iterdir():
            out.write(path, path.name)
    import doe_mcp.cli.applications as cli
    monkeypatch.setattr(cli, "load_context", lambda **kwargs: pytest.fail("runtime loaded"))
    from argparse import Namespace
    report, _ = await cli.execute(Namespace(application=compare.NAME, before=before, after=archive))
    assert report["status"] == "unchanged"
    command = [sys.executable, "-m", "doe_mcp.cli", "app", compare.NAME,
               "--before", str(before), "--after", str(archive), "--output", str(tmp_path / "result")]
    run = subprocess.run(command, capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    assert (tmp_path / "result" / "manifest.json").exists()


async def test_tampering_rejected_before_output(bundle, tmp_path):
    _, _, before = bundle
    (before / "report.json").write_bytes(b"{}")
    with pytest.raises(InvalidQuery, match="mismatch"):
        compare.build(before, before)


async def test_modes_and_auxiliary_files_are_not_hidden(bundle, tmp_path):
    original, files, before = bundle
    changed = copy.deepcopy(original)
    changed["mode"] = "live"
    after = tmp_path / "after"
    export_bundle(after, changed, {**files, "new.txt": b"new"})
    report, _ = compare.build(before, after)
    assert not report["same_mode"] and report["status"] == "changed"
    assert report["file_changes"] == [{"file": "new.txt", "operation": "add", "before_sha256": None,
                                        "after_sha256": compare.digest(b"new")}]


@pytest.mark.parametrize("name", ["../escape", "/absolute", "nested/file", "nested\\file", "manifest.json"])
async def test_manifest_member_rejected(bundle, name):
    _, _, before = bundle
    manifest_path = before / "manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    manifest["files"][0]["file"] = name
    manifest_path.write_text(json.dumps(manifest))
    with pytest.raises(InvalidQuery, match="unsafe|duplicate"):
        compare.read_bundle(before)


async def test_symlink_and_oversized_members_refused(bundle, tmp_path):
    _, _, before = bundle
    link = tmp_path / "link"
    link.symlink_to(before, target_is_directory=True)
    with pytest.raises(InvalidQuery, match="symbolic"):
        compare.read_bundle(link)
    member = before / "report.json"
    saved = tmp_path / "saved.json"
    member.rename(saved)
    member.symlink_to(saved)
    with pytest.raises(InvalidQuery, match="regular"):
        compare.read_bundle(before)


def test_json_and_change_bounds(monkeypatch):
    for body in [b'{"a": 1, "a": 2}', b'{"x": NaN}']:
        with pytest.raises(InvalidQuery):
            compare.parse(body)
    monkeypatch.setattr(compare, "MAX_CHANGES", 1)
    with pytest.raises(InvalidQuery, match="10000"):
        compare.differences({"a": 1, "b": 2}, {"a": 3, "b": 4})
    assert compare.differences({"x": True}, {"x": 1})


async def test_different_applications_refused(bundle, tmp_path):
    original, files, before = bundle
    after = tmp_path / "after"
    export_bundle(after, {**original, "application": "something-else"}, files)
    with pytest.raises(InvalidQuery, match="same application"):
        compare.build(before, after)


async def test_declared_oversize_and_missing_member_refused(bundle):
    _, _, before = bundle
    manifest_path = before / 'manifest.json'
    original = json.loads(manifest_path.read_bytes())
    changed = copy.deepcopy(original)
    changed['files'][0]['bytes'] = compare.MAX_FILE_BYTES + 1
    manifest_path.write_text(json.dumps(changed))
    with pytest.raises(InvalidQuery, match='bounded'):
        compare.read_bundle(before)
    manifest_path.write_text(json.dumps(original))
    (before / original['files'][0]['file']).unlink()
    with pytest.raises(InvalidQuery, match='regular'):
        compare.read_bundle(before)


def test_zip_duplicate_and_nested_members_refused(tmp_path):
    output = tmp_path / 'unsafe.zip'
    with zipfile.ZipFile(output, 'w') as archive:
        archive.writestr('../outside', b'')
    with pytest.raises(InvalidQuery, match='simple'):
        compare.read_bundle(output)
    with zipfile.ZipFile(output, 'w') as archive:
        archive.writestr('manifest.json', b'{}')
        with pytest.warns(UserWarning, match='Duplicate'):
            archive.writestr('manifest.json', b'{}')
    with pytest.raises(InvalidQuery, match='duplicate'):
        compare.read_bundle(output)
    with pytest.raises(InvalidQuery, match='finite'):
        compare.parse(b'{"value": 1e999}')


@pytest.mark.parametrize('name', ['C:report.json', 'report.json:stream', 'bad\nname'])
def test_member_names_are_portable(name):
    assert not compare._name(name)


def test_depth_limit_also_covers_new_subtrees():
    nested = None
    for _ in range(66):
        nested = {'new': nested}
    with pytest.raises(InvalidQuery, match='64 levels'):
        compare.parse(json.dumps(nested).encode())
