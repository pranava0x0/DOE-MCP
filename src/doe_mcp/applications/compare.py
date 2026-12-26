"""Compare verified local application bundles without querying a publisher."""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import stat
from typing import TypeGuard
import zipfile

from ..core.errors import InvalidQuery
from .bundle import json_bytes

NAME = "compare-bundles"
MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_BUNDLE_BYTES = 64 * 1024 * 1024
MAX_FILES = 128
MAX_CHANGES = 10000


def digest(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InvalidQuery("bundle JSON contains a duplicate key")
        result[key] = value
    return result


def _invalid_constant(value):
    raise InvalidQuery("bundle JSON must contain finite numbers")


def _finite(value):
    number = float(value)
    if not math.isfinite(number):
        raise InvalidQuery("bundle JSON must contain finite numbers")
    return number


def parse(body: bytes):
    try:
        value = json.loads(body, object_pairs_hook=_object, parse_constant=_invalid_constant, parse_float=_finite)
        pending = [(value, 0)]
        while pending:
            item, depth = pending.pop()
            if depth > 64:
                raise InvalidQuery("bundle JSON exceeds 64 levels")
            if isinstance(item, dict):
                pending.extend((child, depth + 1) for child in item.values())
            elif isinstance(item, list):
                pending.extend((child, depth + 1) for child in item)
        return value
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise InvalidQuery("bundle contains invalid or excessively nested JSON") from exc


def _name(name: object) -> TypeGuard[str]:
    return (isinstance(name, str) and name not in {"", ".", ".."}
            and "/" not in name and "\\" not in name and ":" not in name
            and not any(ord(char) < 32 for char in name))


def read_bundle(path: Path) -> tuple[dict, dict, dict[str, bytes]]:
    """Read only manifest-listed files; ZIP contents are never extracted."""
    archive = None
    if path.is_symlink():
        raise InvalidQuery("bundle input cannot be a symbolic link")
    try:
        if path.is_dir():
            def read(name):
                target = path / name
                if target.is_symlink() or not target.is_file():
                    raise InvalidQuery("bundle member must be a regular file")
                if target.stat().st_size > MAX_FILE_BYTES:
                    raise InvalidQuery("bundle file exceeds 16 MiB")
                with target.open("rb") as stream:
                    return stream.read(MAX_FILE_BYTES + 1)
        else:
            archive = zipfile.ZipFile(path)
            entries = archive.infolist()
            if len(entries) > MAX_FILES + 1 or len({e.filename for e in entries}) != len(entries):
                raise InvalidQuery("ZIP contains too many or duplicate members")
            if any(not _name(e.filename) or stat.S_ISLNK(e.external_attr >> 16) for e in entries):
                raise InvalidQuery("ZIP must contain simple file names without symbolic links")
            if sum(e.file_size for e in entries) > MAX_BUNDLE_BYTES:
                raise InvalidQuery("bundle exceeds 64 MiB")
            def read(name):
                member = archive.getinfo(name)
                if member.file_size > MAX_FILE_BYTES:
                    raise InvalidQuery("bundle file exceeds 16 MiB")
                with archive.open(member) as stream:
                    return stream.read(MAX_FILE_BYTES + 1)
        manifest_bytes = read("manifest.json")
        manifest = parse(manifest_bytes)
        if not isinstance(manifest, dict) or not isinstance(manifest.get("files"), list):
            raise InvalidQuery("bundle needs a manifest with a files list")
        entries = manifest["files"]
        if not 1 <= len(entries) <= MAX_FILES:
            raise InvalidQuery("bundle manifest must list 1 to 128 files")
        payloads = {"manifest.json": manifest_bytes}
        total = len(manifest_bytes)
        for entry in entries:
            if not isinstance(entry, dict):
                raise InvalidQuery("invalid bundle file entry")
            name, size, sha = entry.get("file"), entry.get("bytes"), entry.get("sha256")
            if not _name(name) or name in payloads:
                raise InvalidQuery("manifest has an unsafe or duplicate file name")
            if (type(size) is not int or not 0 <= size <= MAX_FILE_BYTES
                    or not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha)):
                raise InvalidQuery("manifest needs bounded file sizes and SHA256 checksums")
            total += size
            if total > MAX_BUNDLE_BYTES:
                raise InvalidQuery("bundle exceeds 64 MiB")
            body = read(name)
            if len(body) != size or digest(body) != sha:
                raise InvalidQuery(f"bundle checksum or size mismatch: {name}")
            payloads[name] = body
        if "report.json" not in payloads:
            raise InvalidQuery("manifest must include report.json")
        report = parse(payloads["report.json"])
        if not isinstance(report, dict):
            raise InvalidQuery("bundle report must be an object")
        for key in ("application", "mode"):
            if not isinstance(report.get(key), str) or not report[key] or report[key] != manifest.get(key):
                raise InvalidQuery("manifest and report application/mode must agree")
        return report, manifest, payloads
    except (zipfile.BadZipFile, KeyError, RuntimeError, NotImplementedError) as exc:
        raise InvalidQuery("bundle archive is invalid, encrypted or missing a declared member") from exc
    finally:
        if archive is not None:
            archive.close()


def category(parts: tuple[str, ...]) -> str:
    # Context matters: a publisher's data field named retrieved_at is still data.
    if parts and parts[0] in {"retrieval_note", "site_reference_clock"}:
        return "retrieval"
    if "envelope" in parts:
        tail = parts[parts.index("envelope") + 1:]
        if tail and tail[0] == "_execution":
            return "retrieval" if tail[-1] == "request_id" else "provenance"
        if tail and tail[0] in {"provenance", "evidence"}:
            if tail[-1] in {"retrieved_at", "cache_age_seconds", "access_path", "from_cache"}:
                return "retrieval"
            return "provenance"
    if any("unit" in p.lower() or "currency_basis" == p for p in parts):
        return "units"
    if any(p in {"coverage", "limitations", "warnings", "status", "total_matches", "dates_absent"} for p in parts):
        return "coverage"
    if any(p in {"args", "parameters", "plan", "assumptions", "filters"} for p in parts):
        return "assumptions"
    if "envelope" in parts and "data" in parts:
        return "source_data"
    if parts and parts[0] == "fixtures":
        return "provenance"
    return "results"


def differences(left, right) -> list[dict]:
    changes: list[dict] = []

    def add(operation, parts, before=None, after=None):
        if len(changes) >= MAX_CHANGES:
            raise InvalidQuery("comparison exceeds 10000 changes; compare smaller bundles")
        item = {"operation": operation, "pointer": "/" + "/".join(p.replace("~", "~0").replace("/", "~1") for p in parts),
                "category": category(parts)}
        if operation != "add":
            item["before"] = before
        if operation != "remove":
            item["after"] = after
        changes.append(item)

    def walk(a, b, parts=(), depth=0):
        if depth > 64:
            raise InvalidQuery("comparison JSON exceeds 64 levels")
        if not isinstance(a, (dict, list)) and type(a) is type(b) and a == b:
            return
        if isinstance(a, dict) and isinstance(b, dict):
            for key in sorted(a.keys() | b.keys()):
                if key not in a:
                    add("add", (*parts, key), after=b[key])
                elif key not in b:
                    add("remove", (*parts, key), before=a[key])
                else:
                    walk(a[key], b[key], (*parts, key), depth + 1)
        elif isinstance(a, list) and isinstance(b, list):
            for index in range(max(len(a), len(b))):
                key = (*parts, str(index))
                if index >= len(a):
                    add("add", key, after=b[index])
                elif index >= len(b):
                    add("remove", key, before=a[index])
                else:
                    walk(a[index], b[index], key, depth + 1)
        else:
            add("replace", parts, a, b)
    try:
        walk(left, right)
    except RecursionError as exc:
        raise InvalidQuery("comparison JSON is excessively nested") from exc
    return changes


def build(before: Path, after: Path) -> tuple[dict, dict[str, bytes]]:
    left, lm, lp = read_bundle(before)
    right, rm, rp = read_bundle(after)
    if left["application"] != right["application"]:
        raise InvalidQuery("compare bundles from the same application")
    changes = differences(left, right)
    file_changes = []
    for name in sorted((lp.keys() | rp.keys()) - {"manifest.json", "report.json"}):
        a, b = lp.get(name), rp.get(name)
        if a != b:
            file_changes.append({"file": name, "operation": "add" if a is None else "remove" if b is None else "replace",
                                 "before_sha256": digest(a) if a is not None else None,
                                 "after_sha256": digest(b) if b is not None else None})
    counts = dict(sorted(Counter(c["category"] for c in changes).items()))
    status = "unchanged" if not changes and not file_changes else "changed"
    if changes and all(c["category"] == "retrieval" for c in changes) and not file_changes:
        status = "retrieval_only"
    report = {"application": NAME, "mode": "local_comparison", "contract_version": "1",
              "compared_application": left["application"], "status": status,
              "same_mode": left["mode"] == right["mode"],
              "inputs": {side: {"mode": r["mode"], "manifest_sha256": digest(p["manifest.json"]),
                                 "report_sha256": digest(p["report.json"]), "verified_files": len(m["files"])}
                         for side, r, m, p in [("before", left, lm, lp), ("after", right, rm, rp)]},
              "change_counts": counts, "changes": changes, "file_changes": file_changes,
              "limitations": ["Checksums verify consistency with the supplied manifest, not publisher authenticity.",
                  "Lists and steps are compared by position. Reordering can create changes; no record matching is inferred.",
                  "Added or removed means present in one saved report only, not publisher creation or deletion.",
                  "Modes, coverage and assumptions must be read before interpreting changed values. No unit conversion or scientific equivalence is inferred.",
                  "Only manifest-listed files are read. Auxiliary file changes are byte comparisons; unchanged reports do not establish unchanged auxiliary data."]}
    summary = [f"# Bundle comparison: {left['application']}", "", f"Status: {status}", "",
               f"Before mode: {left['mode']}. After mode: {right['mode']}.", "",
               f"Report changes: {len(changes)}. Auxiliary file changes: {len(file_changes)}.", ""]
    summary += [f"- {name}: {count}" for name, count in counts.items()]
    summary += ["", "See report.json for exact JSON pointers and before/after values.", "", *report["limitations"], ""]
    return report, {"summary.md": "\n".join(summary).encode(),
                    "before-report.json": lp["report.json"], "after-report.json": rp["report.json"],
                    "before-manifest.json": lp["manifest.json"], "after-manifest.json": rp["manifest.json"],
                    "changes.json": json_bytes(changes)}
