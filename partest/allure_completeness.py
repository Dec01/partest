"""Fail-closed proof that raw Allure snapshots cover an explicit test manifest.

The caller owns test identity and provenance. In particular, this module does not convert
pytest nodeids, guess parameter IDs, order ambiguous variants, or prove that snapshots share
a chain, source revision or configuration digest.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Iterable, Mapping
import json
import os
from pathlib import Path
import tempfile
from typing import Any

__all__ = [
    "AllureCompletenessError",
    "read_allure_snapshot",
    "validate_completeness",
    "write_completeness_report",
]


class AllureCompletenessError(ValueError):
    """Input cannot provide an unambiguous completeness proof."""


def _ids(values: Iterable[str], label: str) -> list[str]:
    if isinstance(values, (str, bytes)) or not isinstance(values, Iterable):
        raise AllureCompletenessError(f"{label} must be an iterable of test IDs")
    result = []
    for value in values:
        if not isinstance(value, str) or not value.strip():
            raise AllureCompletenessError(f"{label} contains an invalid test ID")
        result.append(value)
    return result


def validate_completeness(
    expected: Iterable[str], snapshots: Mapping[str, Iterable[str]]
) -> dict[str, Any]:
    """Compare explicit expected and actual IDs, retaining every proof failure.

    Repeated actual IDs inside one snapshot are reruns. An ID occurring in two snapshots is
    a cross-snapshot duplicate and makes the report incomplete. The function is deterministic
    and does not inspect files, timestamps, test outcomes or snapshot provenance.
    """
    baseline = _ids(expected, "expected")
    if not isinstance(snapshots, Mapping):
        raise AllureCompletenessError("snapshots must be a mapping of names to actual IDs")
    baseline_counts = Counter(baseline)
    baseline_set = set(baseline)
    owners: dict[str, list[str]] = {}
    metadata: dict[str, dict[str, int]] = {}
    for name, values in snapshots.items():
        if not isinstance(name, str) or not name.strip():
            raise AllureCompletenessError("snapshot name must be a non-empty string")
        actual = _ids(values, f"snapshot {name!r}")
        unique = set(actual)
        metadata[name] = {
            "raw_results": len(actual),
            "unique_results": len(unique),
            "reruns": len(actual) - len(unique),
        }
        for test_id in unique:
            owners.setdefault(test_id, []).append(name)
    union = set(owners)
    duplicates = {
        test_id: sorted(names)
        for test_id, names in owners.items()
        if len(names) > 1
    }
    expected_duplicates = sorted(
        test_id for test_id, count in baseline_counts.items() if count > 1
    )
    missing = sorted(baseline_set - union)
    extra = sorted(union - baseline_set)
    return {
        "ok": bool(
            baseline
            and not missing
            and not extra
            and not duplicates
            and not expected_duplicates
        ),
        "expected_count": len(baseline),
        "executed_unique_count": len(union),
        "missing": missing,
        "extra": extra,
        "duplicates": duplicates,
        "expected_duplicates": expected_duplicates,
        "snapshots": {name: metadata[name] for name in sorted(metadata)},
    }


def read_allure_snapshot(
    directory: str | os.PathLike[str], id_map: Mapping[str, str]
) -> list[str]:
    """Resolve one raw Allure directory through an exact ``fullName`` mapping.

    Only ``*-result.json`` files are opened. Unknown full names, malformed results and
    conflicting non-empty ``historyId`` values for one mapped test are hard failures. The
    returned list retains reruns; no parameter values or attachments are inspected.
    """
    if not isinstance(id_map, Mapping):
        raise AllureCompletenessError("id_map must map Allure fullName to expected test ID")
    for full_name, test_id in id_map.items():
        if not isinstance(full_name, str) or not full_name.strip():
            raise AllureCompletenessError("id_map contains an invalid Allure fullName")
        if not isinstance(test_id, str) or not test_id.strip():
            raise AllureCompletenessError("id_map contains an invalid expected test ID")
    paths = sorted(Path(directory).glob("*-result.json"))
    if not paths:
        raise AllureCompletenessError("snapshot has no *-result.json files")
    actual: list[str] = []
    history_ids: dict[str, str] = {}
    for path in paths:
        try:
            result = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError) as exc:
            raise AllureCompletenessError(
                f"invalid Allure result JSON: {path.name}"
            ) from exc
        if not isinstance(result, dict):
            raise AllureCompletenessError(f"Allure result is not an object: {path.name}")
        full_name = result.get("fullName")
        if not isinstance(full_name, str) or full_name not in id_map:
            raise AllureCompletenessError(f"unmapped Allure fullName: {path.name}")
        test_id = id_map[full_name]
        history_id = result.get("historyId")
        if history_id is not None and not isinstance(history_id, str):
            raise AllureCompletenessError(f"invalid Allure historyId: {path.name}")
        if history_id:
            previous = history_ids.setdefault(test_id, history_id)
            if previous != history_id:
                raise AllureCompletenessError(
                    f"conflicting Allure historyId values: {path.name}"
                )
        actual.append(test_id)
    return actual


def write_completeness_report(
    report: Mapping[str, Any], destination: str | os.PathLike[str]
) -> Path:
    """Atomically replace a JSON report, preserving the old file on write failure."""
    if not isinstance(report, Mapping):
        raise AllureCompletenessError("report must be a mapping")
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=path.name + ".", suffix=".tmp", dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            os.close(descriptor)
        except OSError:
            pass
        temporary.unlink(missing_ok=True)
        raise
    return path


def _read_json_map(path: Path) -> Mapping[str, str]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise AllureCompletenessError("id-map cannot be read") from exc
    if not isinstance(value, dict):
        raise AllureCompletenessError("id-map must be a JSON object")
    return value


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for an explicit baseline and exact fullName mapping."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--id-map", type=Path, required=True)
    parser.add_argument("--snapshot", action="append", required=True, metavar="NAME=DIR")
    parser.add_argument("--output", type=Path, required=True)
    options = parser.parse_args(argv)
    try:
        baseline = _ids(
            options.baseline.read_text(encoding="utf-8").splitlines(), "baseline"
        )
        id_map = _read_json_map(options.id_map)
        snapshots = {}
        for raw in options.snapshot:
            name, separator, directory = raw.partition("=")
            if not name or not separator or not directory:
                raise AllureCompletenessError("--snapshot must be NAME=DIR")
            if name in snapshots:
                raise AllureCompletenessError("duplicate snapshot selector")
            snapshots[name] = read_allure_snapshot(directory, id_map)
        report = validate_completeness(baseline, snapshots)
        write_completeness_report(report, options.output)
    except (OSError, AllureCompletenessError) as exc:
        try:
            write_completeness_report(
                {"ok": False, "error": str(exc)}, options.output
            )
        except OSError as write_error:
            print(f"ALLURE COMPLETENESS: cannot write failure report — {write_error}")
        print(f"ALLURE COMPLETENESS: FAIL — {exc}")
        return 1
    print(f"expected: {report['expected_count']}")
    print(f"executed unique: {report['executed_unique_count']}")
    print(f"missing: {len(report['missing'])}")
    print(f"extra: {len(report['extra'])}")
    print(f"duplicates: {len(report['duplicates'])}")
    if not report["ok"]:
        print(f"ALLURE COMPLETENESS: FAIL — see {options.output}")
        return 1
    print("ALLURE COMPLETENESS: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
