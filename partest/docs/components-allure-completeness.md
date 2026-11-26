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
    validate_completeness,
    write_completeness_report,
)
```

- `validate_completeness(expected, snapshots)` accepts expected IDs and a mapping
  `snapshot name → actual IDs`. It returns a deterministic report with `ok`, `missing`, `extra`,
  `duplicates` (the same ID in different snapshots), `expected_duplicates` and per-snapshot
  raw/unique/rerun counts. Repetitions inside one snapshot are reruns and are allowed.
- `read_allure_snapshot(directory, id_map)` reads only `*-result.json` and resolves each exact
  Allure `fullName` through the caller's `id_map`. It returns mapped IDs, including reruns.
- `write_completeness_report(report, destination)` atomically replaces the JSON report through a
  sibling temporary file and `os.replace`.
- `AllureCompletenessError` means the input cannot prove completeness. Malformed JSON, unknown
  `fullName`, empty raw directories and conflicting non-empty `historyId` values for one mapped
  test are errors, not a partially successful proof.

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
  --output completeness.json
```

The CLI writes an incomplete report before returning `1`. A handled input error atomically replaces
any previous report with `ok: false` and an `error` message, so a stale successful proof is not left
behind. Argparse usage errors return `2`; success returns `0`.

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

Test IDs and parameter values can be sensitive. The library never collects `repr()` values itself,
but the caller-provided baseline, ID map and resulting report must be handled according to the
project's data policy. Attachments are never opened.
