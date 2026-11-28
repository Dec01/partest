"""Fail-closed proof that raw Allure snapshots cover an explicit test manifest.

The caller owns test identity and provenance. In particular, this module does not convert
pytest nodeids, guess parameter IDs, order ambiguous variants, or prove that snapshots share
a chain, source revision or configuration digest.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Iterable, Mapping
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import secrets
import tempfile
import threading
from typing import Any

__all__ = [
    "AllureCompletenessError",
    "read_allure_snapshot",
    "redact_completeness_report",
    "validate_completeness",
    "write_completeness_report",
]


class AllureCompletenessError(ValueError):
    """Input cannot provide an unambiguous completeness proof."""


class _DuplicateJsonKey(Exception):
    """Internal marker whose message never carries the duplicate key or its value."""


class _OutputCollision(AllureCompletenessError):
    """The failure report itself must not replace one of its input files."""


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise _DuplicateJsonKey
        result[key] = value
    return result


def _reject_json_constant(_value: str) -> None:
    """Reject NaN and infinities, which are not RFC JSON values."""
    raise ValueError("non-standard JSON constant")


def _read_json(path: Path, invalid_message: str) -> Any:
    """Read strict JSON without retaining its source text in an exception chain."""
    text = None
    failure = None
    try:
        text = path.read_text(encoding="utf-8")
        return json.loads(
            text,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_json_constant,
        )
    except _DuplicateJsonKey:
        failure = f"duplicate JSON object key: {path.name}"
    except (OSError, UnicodeError, ValueError, RecursionError, MemoryError):
        failure = invalid_message
    text = None
    raise AllureCompletenessError(failure) from None


def _read_baseline(path: Path) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError, MemoryError):
        raise AllureCompletenessError("baseline cannot be read") from None
    return _ids(text.splitlines(), "baseline")


def _path_key(path: Path) -> str:
    return os.path.normcase(str(path.resolve())).casefold()


def _ensure_output_separate(output: Path, inputs: Iterable[Path]) -> None:
    output_key = _path_key(output)
    if any(_path_key(path) == output_key for path in inputs):
        raise _OutputCollision("--output must not overwrite an input file")


def _ensure_output_not_snapshot_result(
    output: Path, directories: Iterable[Path]
) -> None:
    if not output.name.casefold().endswith("-result.json"):
        return
    parent_key = _path_key(output.parent)
    if any(parent_key == _path_key(directory) for directory in directories):
        raise _OutputCollision(
            "outputs must not be Allure *-result.json files inside a snapshot directory"
        )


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
        test_id: sorted(owners[test_id])
        for test_id in sorted(owners)
        if len(owners[test_id]) > 1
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


def redact_completeness_report(report: Mapping[str, Any]) -> dict[str, Any]:
    """Pseudonymize caller-owned IDs without changing the completeness verdict.

    Raw reports remain sensitive evidence. This separate representation uses deterministic
    aliases within the report, so distinct IDs and snapshot names cannot collapse after
    masking. It does not expose a reversible ID map.
    """
    if not isinstance(report, Mapping):
        raise AllureCompletenessError("report must be a mapping")
    if report.get("ok") is False and "error" in report:
        return {"ok": False, "error": "see protected completeness report"}
    try:
        missing = _ids(report["missing"], "missing")
        extra = _ids(report["extra"], "extra")
        expected_duplicates = _ids(
            report["expected_duplicates"], "expected_duplicates"
        )
        duplicates = report["duplicates"]
        snapshots = report["snapshots"]
        if not isinstance(duplicates, Mapping) or not isinstance(snapshots, Mapping):
            raise AllureCompletenessError("report has an invalid structure")
        test_ids = set(missing) | set(extra) | set(expected_duplicates) | set(duplicates)
        snapshot_names = set(snapshots)
        for names in duplicates.values():
            snapshot_names.update(_ids(names, "duplicate snapshots"))
        test_aliases = {
            value: f"test-{number:04d}"
            for number, value in enumerate(sorted(test_ids), start=1)
        }
        snapshot_aliases = {
            value: f"snapshot-{number:04d}"
            for number, value in enumerate(sorted(snapshot_names), start=1)
        }
        return {
            "ok": report["ok"],
            "redaction": "pseudonymized-v1",
            "expected_count": report["expected_count"],
            "executed_unique_count": report["executed_unique_count"],
            "missing": [test_aliases[value] for value in missing],
            "extra": [test_aliases[value] for value in extra],
            "duplicates": {
                test_aliases[value]: [
                    snapshot_aliases[name] for name in duplicates[value]
                ]
                for value in sorted(duplicates)
            },
            "expected_duplicates": [
                test_aliases[value] for value in expected_duplicates
            ],
            "snapshots": {
                snapshot_aliases[name]: {
                    key: snapshots[name][key]
                    for key in ("raw_results", "unique_results", "reruns")
                }
                for name in snapshots
            },
        }
    except AllureCompletenessError:
        raise
    except (KeyError, TypeError, ValueError):
        raise AllureCompletenessError("report has an invalid structure") from None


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
        result = _read_json(path, f"invalid Allure result JSON: {path.name}")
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


def _stage_report(report: Mapping[str, Any], path: Path) -> Path:
    """Serialize and fsync one report without replacing its destination."""
    if not isinstance(report, Mapping):
        raise AllureCompletenessError("report must be a mapping")
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=path.name + ".", suffix=".tmp", dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
    except Exception:
        try:
            os.close(descriptor)
        except OSError:
            pass
        temporary.unlink(missing_ok=True)
        raise
    return temporary


def write_completeness_report(
    report: Mapping[str, Any], destination: str | os.PathLike[str]
) -> Path:
    """Atomically replace a strict JSON report, preserving the old file on failure."""
    path = Path(destination)
    temporary = _stage_report(report, path)
    try:
        os.replace(temporary, path)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    return path


_PAIR_LOCKS: dict[str, threading.Lock] = {}
_PAIR_LOCKS_GUARD = threading.Lock()


@contextmanager
def _report_pair_lock(raw_path: Path, redacted_path: Path):
    """Serialize writers of one output pair within and across processes."""
    identity = "\n".join(sorted((_path_key(raw_path), _path_key(redacted_path))))
    digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()
    with _PAIR_LOCKS_GUARD:
        thread_lock = _PAIR_LOCKS.setdefault(digest, threading.Lock())
    with thread_lock:
        raw_path.parent.mkdir(parents=True, exist_ok=True)
        lock_path = raw_path.parent / f".allure-completeness-{digest[:16]}.lock"
        descriptor = os.open(lock_path, os.O_RDWR | os.O_CREAT)
        locked = False
        try:
            if os.name == "nt":
                import msvcrt

                if os.fstat(descriptor).st_size == 0:
                    os.write(descriptor, b"\0")
                os.lseek(descriptor, 0, os.SEEK_SET)
                msvcrt.locking(descriptor, msvcrt.LK_LOCK, 1)
            else:
                import fcntl

                fcntl.flock(descriptor, fcntl.LOCK_EX)
            locked = True
            yield
        finally:
            try:
                if locked:
                    if os.name == "nt":
                        os.lseek(descriptor, 0, os.SEEK_SET)
                        msvcrt.locking(descriptor, msvcrt.LK_UNLCK, 1)
                    else:
                        fcntl.flock(descriptor, fcntl.LOCK_UN)
            except OSError:
                pass
            finally:
                os.close(descriptor)


def _write_completeness_pair(
    report: Mapping[str, Any],
    raw_destination: str | os.PathLike[str],
    redacted_destination: str | os.PathLike[str],
) -> tuple[Path, Path]:
    """Stage both reports, then replace them under one lock with a random shared ID.

    Two replacements cannot be one filesystem transaction. A crash between them leaves
    different ``report_id`` values, which readers must reject instead of mixing runs.
    """
    raw_path = Path(raw_destination)
    redacted_path = Path(redacted_destination)
    _ensure_output_separate(redacted_path, [raw_path])
    report_id = secrets.token_hex(32)
    raw_value = dict(report)
    raw_value["report_id"] = report_id
    redacted_value = redact_completeness_report(report)
    redacted_value["report_id"] = report_id
    with _report_pair_lock(raw_path, redacted_path):
        raw_temporary = _stage_report(raw_value, raw_path)
        try:
            redacted_temporary = _stage_report(redacted_value, redacted_path)
        except Exception:
            raw_temporary.unlink(missing_ok=True)
            raise
        try:
            os.replace(raw_temporary, raw_path)
            os.replace(redacted_temporary, redacted_path)
        finally:
            raw_temporary.unlink(missing_ok=True)
            redacted_temporary.unlink(missing_ok=True)
    return raw_path, redacted_path


def _read_json_map(path: Path) -> Mapping[str, str]:
    value = _read_json(path, "id-map cannot be read")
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
    parser.add_argument("--redacted-output", type=Path, required=True)
    options = parser.parse_args(argv)
    outputs_validated = False
    try:
        selectors: list[tuple[str, Path]] = []
        names = set()
        for raw in options.snapshot:
            name, separator, directory = raw.partition("=")
            if not name or not separator or not directory:
                raise AllureCompletenessError("--snapshot must be NAME=DIR")
            if name in names:
                raise AllureCompletenessError("duplicate snapshot selector")
            names.add(name)
            selectors.append((name, Path(directory)))
        inputs = [options.baseline, options.id_map]
        for _, directory in selectors:
            inputs.extend(directory.glob("*-result.json"))
        _ensure_output_separate(options.output, inputs)
        _ensure_output_separate(
            options.redacted_output, [*inputs, options.output]
        )
        for output in (options.output, options.redacted_output):
            _ensure_output_not_snapshot_result(
                output, (directory for _, directory in selectors)
            )
        outputs_validated = True
        baseline = _read_baseline(options.baseline)
        id_map = _read_json_map(options.id_map)
        snapshots = {
            name: read_allure_snapshot(directory, id_map)
            for name, directory in selectors
        }
        report = validate_completeness(baseline, snapshots)
        _write_completeness_pair(
            report, options.output, options.redacted_output
        )
    except _OutputCollision as exc:
        print(f"ALLURE COMPLETENESS: FAIL — {exc}")
        return 1
    except (
        OSError, UnicodeError, RecursionError, MemoryError, AllureCompletenessError
    ) as exc:
        if outputs_validated:
            failure = {"ok": False, "error": str(exc)}
            try:
                _write_completeness_pair(
                    failure, options.output, options.redacted_output
                )
            except (OSError, AllureCompletenessError) as write_error:
                print(f"ALLURE COMPLETENESS: cannot write failure reports — {write_error}")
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
