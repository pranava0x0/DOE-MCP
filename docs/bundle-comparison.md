# Compare saved evidence bundles

Compare two exports from the same application without querying a publisher.
Inputs can be bundle directories or the ZIP downloads on the applications page.
Every manifest-listed file must match its declared size and SHA256 checksum.

```bash
doe-mcp app compare-bundles --before ./earlier-run --after ./later-run --output ./comparison
```

The command writes a new directory with a summary, exact JSON changes, original
reports and original manifests. Existing output directories are refused.
The manifest hashes identify the supplied inputs; they do not authenticate a
publisher or establish when a caller obtained the data.

## Read the result

Each report change carries an operation, a JSON pointer and before/after values.
A missing field differs from a field whose value is null. Categories separate
source data, units, coverage, assumptions, retrieval metadata, provenance and
application results. Auxiliary files are compared by their bytes and hashes.

`unchanged` means the reports and declared auxiliary files match. `retrieval_only`
means only recognized retrieval metadata changed and auxiliary files match.
`changed` covers every other difference. Modes remain visible, including a
comparison between recorded and live bundles.

Lists and steps are compared by position. Reordering can produce several
changes; the command does not infer identity from titles or similar rows.
An added or removed item describes the saved reports, not a publisher creating
or deleting a record. A different query, page, unit or coverage state can explain
changed values. The comparison performs no arithmetic or unit conversion.

## Recorded example

The example compares ten rows with five rows from the same recorded ATB
selection. It demonstrates a changed row limit and changed returned content;
it does not demonstrate that the publisher revised an assumption.

[Comparison report](data/bundle-comparison/comparison/report.json) ·
[Exact changes](data/bundle-comparison/comparison/changes.json) ·
[Earlier report](data/bundle-comparison/before/report.json) ·
[Later report](data/bundle-comparison/after/report.json)

To reproduce with an installation that includes the energy-tech extra:

```bash
doe-mcp app energy-assumptions --rows 10 --output ./ten-rows
doe-mcp app energy-assumptions --rows 5 --output ./five-rows
doe-mcp app compare-bundles --before ./ten-rows --after ./five-rows --output ./row-comparison
```

## Input limits

A manifest may list up to 128 files. Each file is limited to 16 MiB and the
bundle to 64 MiB. A comparison allows up to 10,000 report changes and 64 levels
of JSON nesting. Exceeding a limit refuses the comparison without writing a
partial output. ZIP files are read without extraction; nested paths, duplicate
members and symbolic links are refused. Only manifest-listed files participate.
