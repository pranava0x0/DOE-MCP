# Prepare a local package release

The release command builds a source distribution, builds its wheel from that
source distribution, inspects packaged assets and exercises fresh installs.
It writes local artifacts and a checksum receipt. It does not publish a package,
create a tag or change Git history.

From the repository's development environment:

```bash
python -m pip install build==1.3.0 hatchling==1.27.0
python tools/prepare_release.py --output ./research/releases/candidate
```

Use a new output directory each time. Build and install steps need access to the
configured Python package index. Runtime checks use packaged recordings and a
local MCP server. They do not require a publisher key.

## What is checked

- The source archive includes only the code, public registry, licenses, schemas,
  skills and recorded fixtures required to rebuild the wheel.
- The wheel includes the runtime source registry, skills, fixtures and schemas.
- Fresh base and energy-tech installations return the expected profile readiness.
  Guarded preflight checks refuse credential reads and network operations.
- The installed package runs every recorded workflow and application preset
  outside the checkout, exports its bundles and compares each with itself.
- A local SDK client completes initialization, tool discovery, a structured
  response and a typed error. Installed dependencies pass `pip check`.

The source archive uses an explicit inclusion list. Local research, design
notes, sessions and browser captures are not distribution inputs.

## Release decision

The artifacts retain the version in pyproject.toml and doe_mcp.__version__.
A development version remains a development version. Review release-check.json
and the artifact checksums before deciding on a public version and publication.
The separate repository test, lint, registry, schema, site and writing gates must
also pass. This preparation does not establish package-name ownership, upload
credentials or publication approval.

[First-install instructions](first-run.html)
