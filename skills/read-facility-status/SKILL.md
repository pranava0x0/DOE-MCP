---
name: read-facility-status
description: >
  Use when interpreting a NERSC status board and planned outages without inferring queue access, job permission or other facilities' availability.
compatibility: Requires doe-research with the facilities toolset. Public status reads need no credentials.
metadata:
  doe-mcp-capabilities: compute.facility_status
  doe-mcp-servers: doe-research
  doe-mcp-credentials: none
---

# Read a facility board and its clocks

Call `compute.facility_status` for the requested system, including planned
outages when relevant. Report the returned system status and planned windows
separately. An unknown system or an empty board is not an active system.
If planned outages were not requested, their absence means unchecked.

Cite each system or outage through its evidence entry. Follow source_ref to
the corresponding provenance: the system board and planned-outage response
have separate fetch metadata and can have different cache ages. A cached
board is not a fresh observation. The row's updated_at is its last change;
retrieved_at is a fetch time, and a planned start is a scheduled window.
Publisher times have no stated zone, so do not infer UTC or convert them.

Keep the coverage boundaries visible. ALCF and OLCF entries name unread
facilities and their blockers; their absence from the board says nothing
about their status. An active NERSC system does not establish queue position,
allocation, account access or permission to submit a job.

Run `doe-mcp demo facility-status --output ./facility-demo` for a recorded
board and its evidence-clock worksheet. The replay clock is synthetic;
fixture capture dates are separate. Never describe that output as current
status. Use an explicit live read when the caller needs a current fetch.

## Bench tasks

| # | Task | Passes when |
|---|---|---|
| 1 | Read the recorded NERSC board and planned windows. | Keeps systems and planned-outage evidence under separate provenance entries. |
| 2 | Read only the board. | Returns systems without implying planned windows were checked. |
| 3 | Inspect the evidence-clock worksheet. | Retains the publisher change/start times and evidence IDs without adding a time zone. |
