---
name: trace-research-relationships
description: >
  Use when checking whether DOE catalog records carry an explicit paper, dataset or software relationship and resolving a publisher-supplied DOI.
compatibility: Requires doe-research. Reads public metadata only; no credentials.
metadata:
  doe-mcp-capabilities: dataset.search literature.search software.search
  doe-mcp-servers: doe-research
  doe-mcp-credentials: none
---

# Trace a publisher relationship

Find the requested record through its catalog with detailed metadata. Inspect
the typed assertions in related_artifacts. Retain the source-scoped origin ID,
relationship type, target namespace, target identifier, origin field and raw
publisher value with their evidence. Missing or unparsed assertions remain
unresolved. Similar titles, authors or topics do not establish a relationship.

For a publisher-supplied DOI target, call `research.resolve_doi` with explicit
request_limit, rows and page_budget. This searches four fixed active catalogs,
compares exact normalized returned DOIs and follows no further relationships.
Never build a record URL from an identifier or fetch the DOI target as part of
this walk. Other target namespaces remain unresolved by this resolver.

Read status, search_complete, search_scope and candidate records together.
Keep each candidate's source ID, record ID and evidence. Two source-scoped
candidates remain ambiguous, even when they share a DOI. Do not choose the
first candidate or call it a verified dependency. A resolved lookup establishes
an exact candidate within these catalogs; the relationship remains the
publisher's assertion. A budget-limited or empty lookup cannot establish
absence elsewhere. Report source failures and unread catalogs explicitly.

Run `doe-mcp demo research-relationships --output ./relationship-demo` for a
recorded EAGLE-I assertion with two candidates. The JSON retains the origin
assertion and candidate records; the worksheet identifies each step's evidence.
The local research-linkage application can resolve original assertions with
--resolve-relationships under its shared --relationship-request-budget.

## Bench tasks

| # | Task | Passes when |
|---|---|---|
| 1 | Follow the recorded EAGLE-I DOI assertion. | Preserves IsPartOf and both catalog candidates without choosing one. |
| 2 | Resolve its DOI with one request. | Reports budget_limited and search_complete false while retaining the candidate read. |
| 3 | Resolve with four requests. | Reports ambiguous and complete search scope, with two source-scoped candidates and evidence. |
