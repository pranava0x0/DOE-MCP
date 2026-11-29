"""Replay fetcher: tests run against recorded publisher responses.

The seam exists so contract tests read what OSTI actually returned rather
than what a contributor imagined it returns. A hand-written fixture agrees
with the code that consumes it by construction, which makes it useless as a
check on either.

A fixture is recorded with `doe-mcp sources sample --record` or
`tools/record_fixtures.py`; the drift alarm is a test that replays it and
fails on SourceSchemaChanged.
"""
from __future__ import annotations

import dataclasses
from datetime import datetime, timezone
import json
import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import quote, quote_plus

from ..core.errors import SourceUnavailable
from .base import BytesResponse, JsonResponse, TextResponse, _request_secrets
from ..core.egress import MAX_RESPONSE_BYTES

# Government APIs return people's contact details, and this project commits
# recorded responses to a public repository. Those are two different acts:
# DOE publishing a lab contact behind its own API is not the same as this
# project republishing it in a git history that outlives the record.
#
# The first recording pass captured 25 addresses across four fixtures,
# including a named developer's PERSONAL gmail account. The fixtures exist to
# pin response SHAPE, and a shape needs a string of the right kind in the
# right place, not a real person's address. So they are redacted at record
# time, before anything reaches disk.
_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
REDACTED_EMAIL = "redacted@example.invalid"

# Query-parameter names that carry a credential on the APIs this project
# wraps or plans to wrap: EIA and api.data.gov both take `api_key`; token
# APIs vary. Matched case-insensitively. A parameter with one of these names
# is written to a fixture as REDACTED_SECRET and is never part of a fixture's
# identity, so a recording made with one key replays under any other key or
# under none.
CREDENTIAL_PARAMS = frozenset({"api_key", "apikey", "api-key", "token",
                               "access_token", "auth_token"})
REDACTED_SECRET = "redacted"


def is_credential_param(name: str) -> bool:
    return name.lower() in CREDENTIAL_PARAMS


def redact_pii(node: Any) -> Any:
    """Replace email addresses anywhere in a recorded payload.

    Walks the whole structure rather than a list of known field names,
    because the fields carrying addresses differ per publisher — DOE CODE
    puts them in `developers[].email` and `last_editor`, Project Open Data in
    `contactPoint.hasEmail` as a mailto: URI, and one OSTI record had one
    sitting inside a free-text `availability` sentence. A field allowlist
    would have missed that last one.
    """
    if isinstance(node, dict):
        return {k: redact_pii(v) for k, v in node.items()}
    if isinstance(node, list):
        return [redact_pii(v) for v in node]
    if isinstance(node, str):
        return _EMAIL.sub(REDACTED_EMAIL, node)
    return node


def _named_credential_values(node: Any) -> set[str]:
    values: set[str] = set()
    if isinstance(node, dict):
        for name, value in node.items():
            if (is_credential_param(str(name)) and isinstance(value, str)
                    and value and value != REDACTED_SECRET):
                values.add(value)
            values.update(_named_credential_values(value))
    elif isinstance(node, list):
        for value in node:
            values.update(_named_credential_values(value))
    return values


def redact_secrets(node: Any, secrets: frozenset[str]) -> Any:
    """Replace credential values, including keys reflected by a publisher.

    A publisher may return a cached request block carrying a different key
    from the one we sent. Collect named credential fields throughout the
    response before replacing their values anywhere, including free text.
    """
    known = set(secrets) | _named_credential_values(node)
    variants = {variant for value in known if value for variant in
                (value, quote(value, safe=""), quote_plus(value), json.dumps(value)[1:-1])}

    def replace(value: Any) -> Any:
        if isinstance(value, dict):
            return {key: replace(item) for key, item in value.items()}
        if isinstance(value, list):
            return [replace(item) for item in value]
        if isinstance(value, str):
            for secret in sorted(variants, key=len, reverse=True):
                value = value.replace(secret, REDACTED_SECRET)
        return value

    return replace(node)


def _key(url: str, params: dict[str, Any]) -> str:
    return json.dumps([url, sorted((k, str(v)) for k, v in params.items()
                                   if not is_credential_param(k))],
                      separators=(",", ":"))


@dataclass
class ReplayFetcher:
    """Serves recorded (url, params) -> body pairs. Unknown requests raise
    rather than falling through to the network: a test that silently reached
    the internet would pass or fail on someone else's uptime."""

    interactions: dict[str, dict[str, Any]] = field(default_factory=dict)
    calls: list[tuple[str, dict[str, Any]]] = field(default_factory=list)

    @classmethod
    def from_file(cls, path: Path) -> "ReplayFetcher":
        doc = json.loads(path.read_text())
        return cls(interactions={
            _key(i["url"], i.get("params", {})): {**i, "_fixture_root": path.parent}
            for i in doc["interactions"]})

    async def fetch_bytes(self, url: str, params: dict[str, Any]) -> BytesResponse:
        from .base import consume_request_budget
        consume_request_budget()
        self.calls.append((url, dict(params)))
        hit = self.interactions.get(_key(url, params))
        if hit is None:
            raise SourceUnavailable("no recorded binary interaction for requested release")
        _reraise_recorded(hit)
        spec = hit.get("body_ref", {})
        if not isinstance(spec, dict):
            raise SourceUnavailable("invalid recorded binary content reference")
        digest = spec.get("sha256", "")
        if (not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest)
                or spec.get("file") != f"blobs/{digest}.bin"
                or type(spec.get("bytes")) is not int or not 0 < spec["bytes"] <= MAX_RESPONSE_BYTES):
            raise SourceUnavailable("invalid recorded binary content reference")
        root = hit.get("_fixture_root")
        if not isinstance(root, Path):
            raise SourceUnavailable("recorded binary content has no fixture directory")
        path = root / spec["file"]
        if path.is_symlink() or path.parent.is_symlink():
            raise SourceUnavailable("recorded binary content must not follow symlinks")
        try:
            with path.open("rb") as stream:
                content = stream.read(MAX_RESPONSE_BYTES + 1)
        except OSError as err:
            raise SourceUnavailable("recorded binary content is unavailable") from err
        if len(content) != spec["bytes"] or hashlib.sha256(content).hexdigest() != digest:
            raise SourceUnavailable("recorded binary content failed size or SHA256 verification")
        return BytesResponse(content, hit.get("headers", {}), url)

    async def fetch_json(self, url: str,
                         params: dict[str, Any]) -> JsonResponse:
        from .base import consume_request_budget
        consume_request_budget()
        self.calls.append((url, dict(params)))
        hit = self.interactions.get(_key(url, params))
        if hit is None:
            raise SourceUnavailable(
                f"no recorded interaction for {url} with params "
                f"{sorted(params)}. Record one with `doe-mcp sources sample "
                "--record` rather than hand-writing the response.")
        _reraise_recorded(hit)
        if "body" not in hit:
            raise SourceUnavailable("recorded binary content was requested as JSON")
        return JsonResponse(payload=hit["body"],
                            headers={k.lower(): str(v) for k, v
                                     in (hit.get("headers") or {}).items()},
                            url=url)

    async def fetch_text(self, url: str,
                         params: dict[str, Any]) -> TextResponse:
        """Text interactions are recorded in the same file and keyed the same
        way; only the body's type differs. A recorded JSON body served here
        would be a fixture/adapter mismatch rather than a publisher change,
        so it is refused by name rather than coerced with str()."""
        from .base import consume_request_budget
        consume_request_budget()
        self.calls.append((url, dict(params)))
        hit = self.interactions.get(_key(url, params))
        if hit is None:
            raise SourceUnavailable(
                f"no recorded interaction for {url} with params "
                f"{sorted(params)}. Record one with `doe-mcp sources sample "
                "--record` rather than hand-writing the response.")
        _reraise_recorded(hit)
        body = hit.get("body")
        if not isinstance(body, str):
            raise SourceUnavailable(
                f"the recorded interaction for {url} holds a "
                f"{type(body).__name__} body, but a text feed was read. The "
                "fixture was recorded through the JSON path.")
        return TextResponse(text=body,
                            headers={k.lower(): str(v) for k, v
                                     in (hit.get("headers") or {}).items()},
                            url=url)


def _reraise_recorded(hit: dict[str, Any]) -> None:
    """Replay a recorded refusal as the error it was.

    An error is part of a publisher's contract, not an absence of one.
    ESS-DIVE reports an empty result set as HTTP 404 carrying "No datasets
    were found", and the adapter that reads it turns that back into an empty
    page — behaviour that could not be tested at all if the fixture could
    only hold successes. So the recorder keeps refusals and this raises them
    again with the same status.
    """
    recorded = hit.get("error")
    if recorded:
        raise SourceUnavailable(recorded.get("message", "recorded refusal"),
                                recorded.get("status"))


@dataclass
class RecordingFetcher:
    """Wraps a real fetcher and keeps what came back, for `--record`."""

    inner: Any
    interactions: list[dict[str, Any]] = field(default_factory=list)
    secrets: frozenset[str] = frozenset()
    _binary_blobs: dict[str, bytes] = field(default_factory=dict)
    """Every credential value the runtime holds. The name-based rule catches
    the request parameter; these catch anything the publisher echoed."""

    async def fetch_json(self, url: str,
                         params: dict[str, Any]) -> JsonResponse:
        try:
            response = await self.inner.fetch_json(url, params)
        except SourceUnavailable as refusal:
            self._record_refusal(url, params, refusal)
            raise
        # Only the headers that carry meaning. Cookies and session ids are
        # not recorded: a fixture is committed to a public repository.
        kept = {k: v for k, v in response.headers.items()
                if k in ("x-total-count", "content-type", "link")}
        recorded_params = {
            k: (REDACTED_SECRET if is_credential_param(k) else str(v))
            for k, v in params.items()}
        self.interactions.append(redact_secrets(
            {"url": url, "params": recorded_params, "headers": kept,
             "body": redact_pii(response.payload)}, self.secrets))
        # The LIVE response is returned unredacted. Redaction is about what
        # this repository republishes, not about what a caller may see from
        # the publisher's own API.
        return response

    async def fetch_text(self, url: str,
                         params: dict[str, Any]) -> TextResponse:
        """Same recording contract for a text body.

        `redact_pii` walks strings wherever it finds them, so a whole text
        body is one such string and the addresses inside it are replaced the
        same way. That is not incidental: BPA's feed header carries an
        operations mailbox on every line-one read, and it would otherwise be
        committed to this repository verbatim.
        """
        response = await self.inner.fetch_text(url, params)
        kept = {k: v for k, v in response.headers.items()
                if k in ("last-modified", "content-type", "etag")}
        recorded_params = {
            k: (REDACTED_SECRET if is_credential_param(k) else str(v))
            for k, v in params.items()}
        self.interactions.append(redact_secrets(
            {"url": url, "params": recorded_params, "headers": kept,
             "body": redact_pii(response.text)}, self.secrets))
        return response

    async def fetch_bytes(self, url: str, params: dict[str, Any]) -> BytesResponse:
        # Compressed binary content cannot be safely redacted. Refuse the
        # entire recording when credentials could enter it, before fetching.
        headers = getattr(self.inner, "extra_headers", None) or {}
        if (self.secrets or _request_secrets(url, params, headers) or any(is_credential_param(name) for name in params)
                or any(name.lower().replace("-", "_") in
                       {"authorization", "x_api_key", "api_key", "token"} for name in headers)):
            raise ValueError("binary recording requires a credential-free fetcher and context")
        response = await self.inner.fetch_bytes(url, params)
        if not 0 < len(response.content) <= MAX_RESPONSE_BYTES:
            raise ValueError("binary recording is empty or exceeds the response cap")
        digest = hashlib.sha256(response.content).hexdigest()
        self._binary_blobs[digest] = response.content
        self.interactions.append({"url": url, "params": {k: str(v) for k, v in params.items()},
            "headers": {k: v for k, v in response.headers.items() if k in {"content-type", "etag", "last-modified"}},
            "body_ref": {"file": f"blobs/{digest}.bin", "bytes": len(response.content), "sha256": digest}})
        return response

    def _record_refusal(self, url: str, params: dict[str, Any],
                        refusal: SourceUnavailable) -> None:
        """Keep a publisher's refusal as an interaction of its own.

        Only refusals carrying a status are kept: those came from the
        publisher. A transport failure has no status, is a property of the
        network on the day of recording rather than of the service, and
        would replay as a permanent outage.
        """
        if refusal.status is None:
            return
        self.interactions.append(redact_secrets({
            "url": url,
            "params": {k: (REDACTED_SECRET if is_credential_param(k)
                           else str(v)) for k, v in params.items()},
            "headers": {},
            "error": {"code": refusal.code, "status": refusal.status,
                      "message": str(refusal)}}, self.secrets))

    def write(self, path: Path, note: str) -> None:
        # A fixture with nothing in it is not a fixture, and writing one
        # over a good file destroys recorded publisher bytes that cannot be
        # got back. On 2026-09-09 a full recording sweep hit a transient
        # refusal from all four OSTI APIs and wrote four empty files over
        # 90 KB of recordings, taking 25 tests with them. The recorder is
        # the one tool here that can lose data, so it refuses rather than
        # truncates.
        if not self.interactions:
            raise ValueError(
                f"refusing to write {path}: no interactions were recorded. "
                "The previous fixture is left alone; a publisher that "
                "refused every request is an outage to wait out, not a "
                "reason to overwrite what was recorded when it was up.")
        if _named_credential_values(self.interactions):
            raise ValueError(
                f"refusing to write {path}: a named credential field survived "
                "redaction. Nothing was written.")
        if self._binary_blobs and self.secrets:
            raise ValueError("binary recording requires a credential-free context at publication")
        text = json.dumps(
            {"note": note,
             "recorded_at": datetime.now(timezone.utc).isoformat(),
             "redaction": ("Binary sidecars preserve original bytes. Binary recording refuses credential-bearing contexts and requests. Text/JSON redaction: " if self._binary_blobs else "") + f"Email addresses replaced with "
                          f"{REDACTED_EMAIL} and credential values with "
                          f"{REDACTED_SECRET!r} at record time. Field shapes "
                          "and lengths are otherwise the publisher's.",
             "interactions": self.interactions},
            indent=2, sort_keys=False) + "\n"
        # The tripwire behind the two redaction passes. If a key reached the
        # serialized text anyway, nothing is written and the run fails loudly.
        if any(secret and secret in text for secret in self.secrets):
            raise ValueError(
                f"refusing to write {path}: a credential value survived "
                "redaction. Nothing was written.")
        path.parent.mkdir(parents=True, exist_ok=True)
        if self._binary_blobs:
            directory = path.parent / "blobs"
            if directory.is_symlink():
                raise ValueError("binary fixture directory must not be a symlink")
            directory.mkdir(exist_ok=True)
            # The JSON file is the publication point. All planned requests
            # and validation finish first; old content-addressed blobs stay
            # valid even if publication is interrupted.
            for digest, content in self._binary_blobs.items():
                target = directory / f"{digest}.bin"
                if target.is_symlink():
                    raise ValueError("binary fixture must not be a symlink")
                if target.exists():
                    if target.read_bytes() != content:
                        raise ValueError("existing binary fixture differs from its content hash")
                else:
                    with target.open("xb") as stream:
                        stream.write(content)
        path.write_text(text)


def record_through(ctx: Any, inner: Any) -> RecordingFetcher:
    """Route every network adapter on a runtime context through one recorder.

    Adapters are discovered structurally — every field on the context whose
    value has a `_fetcher` seam — rather than listed. The listed version of
    this lived in two places, and both omitted the EIA adapter: the one
    adapter whose requests carry a credential. Adding it to either list
    without the redaction above would have written the key into a fixture.

    Each installed adapter's cache is cleared, because a recording that is
    served from cache records nothing.
    """
    recorder = RecordingFetcher(
        inner=inner,
        secrets=frozenset(v for v in ctx.credentials.values.values() if v))
    installed = 0
    for spec in dataclasses.fields(ctx):
        adapter = getattr(ctx, spec.name)
        if not hasattr(adapter, "_fetcher"):
            continue
        adapter._fetcher = recorder                # noqa: SLF001
        cache = getattr(adapter, "_cache", None)
        if cache is not None:
            cache.clear()
        installed += 1
    if not installed:
        raise ValueError("no adapter on this context has a fetcher seam")
    return recorder
