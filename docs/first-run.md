# First cited answer

Use Python 3.12 or later. From a checkout of this repository, install the base
package in an isolated environment. The repository is the installation source;
these instructions do not assume a published package-index release.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/doe-mcp doctor --profile research:default
.venv/bin/doe-mcp demo evidence --output ./first-evidence
.venv/bin/doe-mcp demo client
```

On Windows, use `.venv\Scripts\python.exe` and
`.venv\Scripts\doe-mcp.exe` for the commands above.

The profile check should report installation ready. It does not check credentials
or publisher availability. The evidence walkthrough uses recorded responses and
writes source evidence locally. The client walkthrough starts a local stdio
server and checks an MCP request and a typed error; it does not contact a publisher.

If you prefer pipx, run `pipx install .` from the checkout, then use `doe-mcp`
without the environment prefix. For ATB applications, install `.[energy-tech]`
instead of `.`. The base install does not include the Parquet reader.

## Connect one client

Preview the research server configuration before applying it:

```bash
.venv/bin/doe-mcp configure claude-code research --dry-run
.venv/bin/doe-mcp configure claude-code research
```

Use `claude-desktop`, `vscode` or `cursor` in place of `claude-code` for those
clients. Restart or reload the client after applying the configuration.
The configure command preserves other entries and backs up an existing config.
The research server needs no publisher credential.

Ask the client: “Find DOE-funded work on perovskite solar cells. Show the source,
retrieval time and whether these results cover every match.” Check the returned
provenance, evidence locators and pagination. For a live command-line query:

```bash
.venv/bin/doe-mcp tools call research.search_literature --args '{"query":"perovskite solar","rows":3}'
```

That command contacts public publishers. A recorded walkthrough demonstrates
installation and interpretation; it does not establish current availability.

## If something fails

| Symptom | Next action |
|---|---|
| Python rejects installation | Check that the selected interpreter is Python 3.12 or later. |
| Shell cannot find doe-mcp | Use the environment's full executable path, or activate that environment. |
| ATB preflight reports missing pyarrow | Install the energy-tech extra in the same environment. |
| Client lists no DOE tools | Inspect the configuration preview, apply it to the intended client and reload that client. |
| Recorded answer works but live query fails | Read the named source error and coverage; this is separate from installation readiness. |

[Application commands](apps.html) · [Compare saved runs](bundle-comparison.html) ·
[Release preparation](release-preparation.html)
