<!-- Part of the partest package: generated documentation, not hand-written.
     Read it with `python -m partest.docs`. Local edits are lost on upgrade. -->

# Allure execution completeness

`partest.allure_completeness` proves that raw Allure snapshots cover an explicit test manifest.
It answers **which test IDs executed**, not whether they passed and not whether the OpenAPI coverage
matrix is complete.

## Public contract

```python
from partest.allure_completeness import (
    AllureCompletenessError,
    read_allure_snapshot,
    redact_completeness_report,
    validate_completeness,
    write_completeness_report,
)
```

- `validate_completeness(expected, snapshots)` accepts expected IDs and a mapping
  `snapshot name → actual IDs`. It returns a deterministic **raw** report with `ok`, `missing`,
  `extra`, `duplicates` (the same ID in different snapshots), `expected_duplicates` and per-snapshot
  raw/unique/rerun counts. Repetitions inside one snapshot are reruns and are allowed.
- `redact_completeness_report(report)` returns a separate `pseudonymized-v1` report. Every distinct
  caller-owned test ID and snapshot name gets a deterministic alias within that report; aliases do
  not collapse distinct values, and no reverse mapping is exposed. Only the three documented
  per-snapshot counters survive redaction: arbitrary metadata and provenance fields are dropped.
  Handled input failures contain only `see protected completeness report`, not the raw error text.
- `read_allure_snapshot(directory, id_map)` reads only `*-result.json` and resolves each exact
  Allure `fullName` through the caller's `id_map`. It returns mapped IDs, including reruns.
- `write_completeness_report(report, destination)` atomically replaces either the raw or the redacted
  JSON report through a sibling temporary file and `os.replace`.
- `AllureCompletenessError` means the input cannot prove completeness. Malformed or excessively
  nested JSON, duplicate keys at any object depth, non-standard `NaN`/`Infinity` constants, invalid
  UTF-8, unknown `fullName`, empty raw directories and conflicting non-empty `historyId` values for
  one mapped test are errors, not a partially successful proof. Input and output use strict RFC JSON.
  A duplicate-key error names the file but not the key or its value; malformed source JSON is not
  retained through exception chaining.

An empty baseline, missing or extra IDs, a repeated expected ID and cross-snapshot duplicates produce
`ok: false`. Invalid input types and empty IDs raise `AllureCompletenessError`.

## CLI

`baseline.txt` contains one expected test ID per line. `ids.json` is an explicit object whose keys
are exact Allure `fullName` values and whose values are the corresponding expected IDs:

```json
{
  "tests.test_calculation.test_total[one]": "tests/test_calculation.py::test_total[one]",
  "tests.test_calculation.test_total[two]": "tests/test_calculation.py::test_total[two]"
}
```

Repeat `--snapshot` for every shard:

```bash
python -m partest.allure_completeness \
  --baseline baseline.txt \
  --id-map ids.json \
  --snapshot first=artifacts/first \
  --snapshot second=artifacts/second \
  --output completeness.raw.json \
  --redacted-output completeness.redacted.json
```

`--output` is the protected raw evidence with exact IDs; `--redacted-output` is the separately
shareable pseudonymized report. Both paths are required and must differ. Both files are staged and
fsynced first, then replaced under one in-process and filesystem lock, with the same `report_id`.
A fresh cryptographically random 256-bit ID (64 lowercase hex characters) is generated once per pair
write independently of either report's contents. It is not a content digest, so it provides no
offline dictionary oracle for test IDs or snapshot names. Two replacements are not one filesystem
transaction: if a crash leaves only one file replaced, readers must reject the pair because its
`report_id` values differ instead of mixing two runs.

The CLI writes both incomplete reports before returning `1`. A handled baseline, ID-map or Allure
input error replaces both previous reports with `ok: false` only after every selector has been
parsed, every snapshot input glob has succeeded and both outputs have passed all collision and
snapshot-result checks. Raw retains the diagnostic; redacted points to the protected report without
repeating its text. A malformed or duplicate selector, an input-glob `OSError` or any output-safety
check failure prints its diagnostic and returns `1` without writing either report: existing inputs
and outputs keep their original bytes, and an absent output is not created. Argparse usage errors
return `2`; success returns `0`.

Before reading the baseline, ID map or snapshot JSON, the CLI rejects either output whose direct
parent is a snapshot directory and whose name matches `*-result.json` (case-insensitively), whether
or not the output already exists. This prevents a report from becoming an apparent Allure input on
a later invocation; no failure reports are written after this collision. Outputs in other locations,
including a nested directory that is not itself a snapshot, are not covered by this filename rule.

If either output resolves to the baseline, ID map, any raw `*-result.json` or the other output, the
CLI also returns `1` without writing either report: existing evidence keeps its original bytes.
These comparisons resolve relative paths and symlinks, then apply `normcase` and `casefold` on every
platform. Case-only path variants therefore collide even on a case-sensitive filesystem; genuinely
distinct paths remain allowed.

## What the proof does not say

The caller owns test identity and provenance. The module deliberately has no pytest-nodeid
conversion, parameter-ID guessing, collection/execution-order fallback, `API_PREFIX`, xdist merging
or knowledge of a project's directory layout. A fullName absent from the exact mapping is rejected.

The report does **not** prove that snapshots belong to one chain, are fresh, or share a source/config
digest. Bind `chain_id`, `suite`, `run_id`, snapshot IDs and digests in the calling manifest before
trusting the result. A stale or unrelated snapshot supplied by the caller cannot be detected by set
comparison alone. A process killed before the atomic replacement can also leave the previous report;
the external run manifest must distinguish that interrupted attempt from a completed proof.

The report does not inspect test status: a failed or skipped test still counts as executed. It also
does not replace the serial OpenAPI coverage procedure in [Interactive coverage report and CLI](howto-coverage-html.md).

Test IDs, parameter values and snapshot names can be sensitive. The library never collects `repr()`
values itself. The caller-provided baseline, ID map and raw report are protected artifacts; share
only the pseudonymized report outside that boundary, according to the project's data policy.
Attachments are never opened.
