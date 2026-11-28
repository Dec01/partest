from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re

import pytest

import partest.allure_completeness as completeness
from partest.allure_completeness import (
    AllureCompletenessError,
    main,
    read_allure_snapshot,
    redact_completeness_report,
    validate_completeness,
    write_completeness_report,
)


def _result(directory: Path, name: str, full_name: str, history_id="history") -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / name).write_text(
        json.dumps({"fullName": full_name, "historyId": history_id}), encoding="utf-8"
    )


def test_complete_snapshots_allow_reruns_only_inside_one_snapshot():
    report = validate_completeness(
        ["test_a", "test_b"], {"one": ["test_a", "test_a"], "two": ["test_b"]}
    )

    assert report["ok"] is True
    assert report["expected_count"] == 2
    assert report["executed_unique_count"] == 2
    assert report["snapshots"]["one"] == {
        "raw_results": 2,
        "unique_results": 1,
        "reruns": 1,
    }
    assert report["duplicates"] == {}


def test_report_retains_missing_extra_cross_snapshot_and_expected_duplicates():
    report = validate_completeness(
        ["test_a", "test_a", "test_c"],
        {"one": ["test_a", "test_x"], "two": ["test_a"]},
    )

    assert report["ok"] is False
    assert report["missing"] == ["test_c"]
    assert report["extra"] == ["test_x"]
    assert report["duplicates"] == {"test_a": ["one", "two"]}
    assert report["expected_duplicates"] == ["test_a"]


def test_duplicate_keys_have_deterministic_order_in_both_reports():
    report = validate_completeness(
        ["test_b", "test_a"],
        {"two": ["test_b", "test_a"], "one": ["test_a", "test_b"]},
    )

    assert list(report["duplicates"]) == ["test_a", "test_b"]
    redacted = redact_completeness_report(report)
    assert list(redacted["duplicates"]) == ["test-0001", "test-0002"]
    assert list(redacted["duplicates"].values()) == [
        ["snapshot-0001", "snapshot-0002"],
        ["snapshot-0001", "snapshot-0002"],
    ]


def test_redacted_report_pseudonymizes_ids_without_collapsing_them():
    report = validate_completeness(
        ["case[param=one]", "case[param=one]", "missing[param=three]"],
        {
            "shard-private-one": ["case[param=one]", "case[param=two]"],
            "shard-private-two": ["case[param=one]"],
        },
    )

    redacted = redact_completeness_report(report)

    assert redacted["ok"] == report["ok"] is False
    assert redacted["redaction"] == "pseudonymized-v1"
    assert len(set(redacted["missing"] + redacted["extra"])) == 2
    duplicate_id, duplicate_snapshots = next(iter(redacted["duplicates"].items()))
    assert duplicate_id.startswith("test-")
    assert len(duplicate_snapshots) == 2
    assert len(set(duplicate_snapshots)) == 2
    assert redacted["expected_duplicates"] == [duplicate_id]
    serialized = json.dumps(redacted)
    for sensitive in (
        "case[param=one]", "case[param=two]", "missing[param=three]",
        "shard-private-one", "shard-private-two",
    ):
        assert sensitive not in serialized


def test_redacted_report_drops_unrecognized_snapshot_metadata():
    report = validate_completeness(["test_a"], {"one": ["test_a"]})
    report["snapshots"]["one"]["run_id"] = "caller-owned-run-id"

    redacted = redact_completeness_report(report)

    assert redacted["snapshots"]["snapshot-0001"] == {
        "raw_results": 1,
        "unique_results": 1,
        "reruns": 0,
    }
    assert "caller-owned-run-id" not in json.dumps(redacted)


def test_redacted_failure_does_not_retain_raw_error_text():
    failure = {"ok": False, "error": "snapshot 'private-name' contains an invalid test ID"}

    assert redact_completeness_report(failure) == {
        "ok": False,
        "error": "see protected completeness report",
    }


def test_empty_expected_is_not_a_complete_proof():
    assert validate_completeness([], {})["ok"] is False


def test_empty_actual_snapshot_misses_whole_expected_manifest():
    report = validate_completeness(["test_a", "test_b"], {"empty": []})

    assert report["ok"] is False
    assert report["missing"] == ["test_a", "test_b"]
    assert report["snapshots"]["empty"]["raw_results"] == 0


def test_unicode_ids_survive_validation_and_json_write(tmp_path):
    report = validate_completeness(["тест_ё"], {"снимок": []})
    destination = tmp_path / "unicode.json"

    write_completeness_report(report, destination)

    text = destination.read_text(encoding="utf-8")
    assert report["ok"] is False
    assert report["missing"] == ["тест_ё"]
    assert "тест_ё" in text
    assert "снимок" in text
    assert "\\u0442" not in text


@pytest.mark.parametrize(
    "expected,snapshots",
    [
        ("test_a", {}),
        ([""], {}),
        ([None], {}),
        ([], []),
        ([], {"": []}),
        ([], {"one": "test_a"}),
        ([], {"one": [""]}),
    ],
)
def test_invalid_manifest_types_are_rejected(expected, snapshots):
    with pytest.raises(AllureCompletenessError):
        validate_completeness(expected, snapshots)


def test_raw_snapshot_uses_exact_ids_and_ignores_attachments(tmp_path):
    _result(tmp_path, "a-result.json", "pkg.test_a[param]", "one")
    _result(tmp_path, "b-result.json", "pkg.test_a[param]", "one")
    _result(tmp_path, "c-result.json", "pkg.test_b", "two")
    (tmp_path / "attachment.json").write_text("not json", encoding="utf-8")

    actual = read_allure_snapshot(
        tmp_path, {"pkg.test_a[param]": "test_a", "pkg.test_b": "test_b"}
    )

    assert actual == ["test_a", "test_a", "test_b"]


def test_raw_snapshot_does_not_guess_parameter_variants(tmp_path):
    _result(tmp_path, "a-result.json", "pkg.test_a[unknown]")

    with pytest.raises(AllureCompletenessError, match="unmapped Allure fullName"):
        read_allure_snapshot(tmp_path, {"pkg.test_a[known]": "test_a"})


@pytest.mark.parametrize(
    "content",
    [
        "not json",
        "[]",
        '{"fullName":"pkg.test_a","extra":NaN}',
        '{"fullName":"pkg.test_a","extra":Infinity}',
        '{"fullName":"pkg.test_a","extra":-Infinity}',
    ],
)
def test_raw_snapshot_rejects_malformed_results(tmp_path, content):
    (tmp_path / "a-result.json").write_text(content, encoding="utf-8")

    with pytest.raises(AllureCompletenessError):
        read_allure_snapshot(tmp_path, {"pkg.test_a": "test_a"})


def test_raw_snapshot_rejects_empty_directory(tmp_path):
    with pytest.raises(AllureCompletenessError, match=r"no \*-result.json"):
        read_allure_snapshot(tmp_path, {})


def test_raw_snapshot_rejects_conflicting_history_ids(tmp_path):
    _result(tmp_path, "a-result.json", "pkg.test_a", "one")
    _result(tmp_path, "b-result.json", "pkg.test_a", "two")

    with pytest.raises(AllureCompletenessError, match="conflicting Allure historyId"):
        read_allure_snapshot(tmp_path, {"pkg.test_a": "test_a"})


def test_raw_snapshot_rejects_non_string_history_id(tmp_path):
    _result(tmp_path, "a-result.json", "pkg.test_a", 42)

    with pytest.raises(AllureCompletenessError, match="invalid Allure historyId"):
        read_allure_snapshot(tmp_path, {"pkg.test_a": "test_a"})


def test_atomic_report_replaces_existing_file(tmp_path):
    destination = tmp_path / "nested" / "report.json"
    destination.parent.mkdir()
    destination.write_text("old", encoding="utf-8")

    assert write_completeness_report({"ok": True}, destination) == destination

    assert json.loads(destination.read_text(encoding="utf-8")) == {"ok": True}
    assert list(destination.parent.glob("*.tmp")) == []


def test_atomic_report_preserves_previous_file_on_replace_failure(
    tmp_path, monkeypatch
):
    destination = tmp_path / "report.json"
    destination.write_text("previous", encoding="utf-8")

    def fail_replace(source, target):
        raise OSError("replace failed")

    monkeypatch.setattr(completeness.os, "replace", fail_replace)
    with pytest.raises(OSError, match="replace failed"):
        write_completeness_report({"ok": True}, destination)

    assert destination.read_text(encoding="utf-8") == "previous"
    assert list(tmp_path.glob("*.tmp")) == []


def test_atomic_report_preserves_previous_file_on_serialization_failure(tmp_path):
    destination = tmp_path / "report.json"
    destination.write_text("previous", encoding="utf-8")

    with pytest.raises(TypeError):
        write_completeness_report({"ok": object()}, destination)

    assert destination.read_text(encoding="utf-8") == "previous"
    assert list(tmp_path.glob("*.tmp")) == []


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_atomic_report_rejects_non_standard_numbers(tmp_path, value):
    destination = tmp_path / "report.json"
    destination.write_text("previous", encoding="utf-8")

    with pytest.raises(ValueError):
        write_completeness_report({"value": value}, destination)

    assert destination.read_text(encoding="utf-8") == "previous"


def test_concurrent_report_pair_writers_leave_matching_report_ids(tmp_path):
    raw = tmp_path / "raw.json"
    redacted = tmp_path / "redacted.json"
    reports = [
        validate_completeness(["test_a"], {"one": ["test_a"]}),
        validate_completeness(["test_b"], {"two": ["test_b"]}),
    ]

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(
            lambda report: completeness._write_completeness_pair(
                report, raw, redacted
            ),
            reports,
        ))

    raw_value = json.loads(raw.read_text(encoding="utf-8"))
    redacted_value = json.loads(redacted.read_text(encoding="utf-8"))
    assert raw_value["report_id"] == redacted_value["report_id"]


def test_identical_report_pair_writes_get_fresh_random_shared_ids(tmp_path):
    raw = tmp_path / "raw.json"
    redacted = tmp_path / "redacted.json"
    report = validate_completeness(["test_a[param]"], {"private-shard": []})
    report_ids = []

    for _ in range(2):
        completeness._write_completeness_pair(report, raw, redacted)
        raw_value = json.loads(raw.read_text(encoding="utf-8"))
        redacted_value = json.loads(redacted.read_text(encoding="utf-8"))
        assert raw_value["report_id"] == redacted_value["report_id"]
        report_ids.append(raw_value["report_id"])

    assert report_ids[0] != report_ids[1]
    assert all(re.fullmatch(r"[0-9a-f]{64}", value) for value in report_ids)
    serialized = json.dumps(
        report,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
    legacy_id = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    assert all(value != legacy_id for value in report_ids)


@pytest.mark.parametrize(
    "identical", [False, True], ids=["different-content", "identical-content"]
)
def test_partial_report_pair_replacement_is_detectable(
    tmp_path, monkeypatch, identical
):
    raw = tmp_path / "raw.json"
    redacted = tmp_path / "redacted.json"
    first = validate_completeness(["test_a"], {"one": ["test_a"]})
    second = first if identical else validate_completeness(
        ["test_b"], {"two": ["test_b"]}
    )
    completeness._write_completeness_pair(first, raw, redacted)
    previous_redacted = json.loads(redacted.read_text(encoding="utf-8"))
    original_replace = completeness.os.replace

    def fail_redacted_replace(source, target):
        if Path(target) == redacted:
            raise OSError("redacted replace failed")
        return original_replace(source, target)

    monkeypatch.setattr(completeness.os, "replace", fail_redacted_replace)
    with pytest.raises(OSError, match="redacted replace failed"):
        completeness._write_completeness_pair(second, raw, redacted)

    current_raw = json.loads(raw.read_text(encoding="utf-8"))
    assert current_raw["report_id"] != previous_redacted["report_id"]
    assert json.loads(redacted.read_text(encoding="utf-8")) == previous_redacted


def _cli_files(tmp_path):
    baseline = tmp_path / "baseline.txt"
    baseline.write_text("test_a\ntest_b\n", encoding="utf-8")
    id_map = tmp_path / "ids.json"
    id_map.write_text(
        json.dumps({"pkg.test_a": "test_a", "pkg.test_b": "test_b"}), encoding="utf-8"
    )
    snapshot = tmp_path / "raw"
    _result(snapshot, "a-result.json", "pkg.test_a")
    _result(snapshot, "b-result.json", "pkg.test_b")
    return baseline, id_map, snapshot


def _read_cli_pair(output):
    raw = json.loads(output.read_text(encoding="utf-8"))
    redacted = json.loads(output.with_name("redacted.json").read_text(encoding="utf-8"))
    assert raw["report_id"] == redacted["report_id"]
    return raw, redacted


def test_cli_writes_complete_report(tmp_path, capsys):
    baseline, id_map, snapshot = _cli_files(tmp_path)
    output = tmp_path / "report.json"

    exit_code = main([
        "--baseline", str(baseline), "--id-map", str(id_map),
        "--snapshot", f"one={snapshot}", "--output", str(output),
        "--redacted-output", str(output.with_name("redacted.json")),
    ])

    assert exit_code == 0
    raw_value, redacted_value = _read_cli_pair(output)
    assert raw_value["ok"] is True
    assert redacted_value["redaction"] == "pseudonymized-v1"
    redacted_text = json.dumps(redacted_value)
    assert "test_a" not in redacted_text
    assert "one" not in redacted_text
    assert "ALLURE COMPLETENESS: OK" in capsys.readouterr().out


def test_cli_writes_incomplete_report_and_fails(tmp_path, capsys):
    baseline, id_map, snapshot = _cli_files(tmp_path)
    baseline.write_text("test_a\ntest_b\ntest_missing\n", encoding="utf-8")
    output = tmp_path / "report.json"

    exit_code = main([
        "--baseline", str(baseline), "--id-map", str(id_map),
        "--snapshot", f"one={snapshot}", "--output", str(output),
        "--redacted-output", str(output.with_name("redacted.json")),
    ])

    assert exit_code == 1
    raw_value, redacted_value = _read_cli_pair(output)
    assert raw_value["missing"] == ["test_missing"]
    assert redacted_value["missing"] == ["test-0001"]
    assert "test_missing" not in json.dumps(redacted_value)
    assert "ALLURE COMPLETENESS: FAIL" in capsys.readouterr().out


def test_cli_rejects_duplicate_snapshot_selector(tmp_path, capsys):
    baseline, id_map, snapshot = _cli_files(tmp_path)
    output = tmp_path / "report.json"
    redacted_output = output.with_name("redacted.json")
    output.write_text('{"ok": true, "report_id": "stale-raw"}\n', encoding="utf-8")
    redacted_output.write_text(
        '{"ok": true, "report_id": "stale-redacted"}\n', encoding="utf-8"
    )
    protected = [baseline, id_map, output, redacted_output]
    before = {path: path.read_bytes() for path in protected}

    exit_code = main([
        "--baseline", str(baseline), "--id-map", str(id_map),
        "--snapshot", f"one={snapshot}", "--snapshot", f"one={snapshot}",
        "--output", str(output), "--redacted-output", str(redacted_output),
    ])

    assert exit_code == 1
    assert {path: path.read_bytes() for path in protected} == before
    assert "duplicate snapshot selector" in capsys.readouterr().out


@pytest.mark.parametrize("selector_failure", ["malformed", "duplicate"])
@pytest.mark.parametrize(
    "collision",
    ["baseline", "id-map", "raw-result", "new-result", "redacted-baseline"],
)
def test_cli_selector_failures_preserve_all_inputs_and_outputs(
    tmp_path, capsys, selector_failure, collision
):
    baseline, id_map, snapshot = _cli_files(tmp_path)
    existing_result = snapshot / "a-result.json"
    output = tmp_path / "report.json"
    redacted_output = tmp_path / "redacted.json"
    if collision == "redacted-baseline":
        redacted_output = baseline
    else:
        output = {
            "baseline": baseline,
            "id-map": id_map,
            "raw-result": existing_result,
            "new-result": snapshot / "new-result.json",
        }[collision]
    for path in (output, redacted_output):
        is_input = path in (baseline, id_map, existing_result)
        if not is_input and path.name != "new-result.json":
            path.write_text(f"previous {path.name}\n", encoding="utf-8")
    protected = [baseline, id_map, existing_result, snapshot / "b-result.json"]
    protected.extend(path for path in (output, redacted_output) if path.exists())
    before = {path: path.read_bytes() for path in set(protected)}
    snapshots = (
        ["malformed"]
        if selector_failure == "malformed"
        else [f"one={snapshot}", f"one={snapshot}"]
    )
    argv = ["--baseline", str(baseline), "--id-map", str(id_map)]
    for selector in snapshots:
        argv.extend(["--snapshot", selector])
    argv.extend([
        "--output", str(output), "--redacted-output", str(redacted_output),
    ])

    exit_code = main(argv)

    assert exit_code == 1
    assert {path: path.read_bytes() for path in before} == before
    if collision == "new-result":
        assert not output.exists()
    diagnostic = (
        "--snapshot must be NAME=DIR"
        if selector_failure == "malformed"
        else "duplicate snapshot selector"
    )
    assert diagnostic in capsys.readouterr().out


def test_cli_glob_oserror_does_not_write_failure_pair(
    tmp_path, capsys, monkeypatch
):
    baseline, id_map, snapshot = _cli_files(tmp_path)
    output = tmp_path / "report.json"
    redacted_output = tmp_path / "redacted.json"
    output.write_text("previous raw\n", encoding="utf-8")
    redacted_output.write_text("previous redacted\n", encoding="utf-8")
    protected = [baseline, id_map, output, redacted_output]
    before = {path: path.read_bytes() for path in protected}
    original_glob = Path.glob

    def fail_snapshot_glob(path, pattern):
        if path == snapshot and pattern == "*-result.json":
            raise OSError("snapshot glob failed")
        return original_glob(path, pattern)

    monkeypatch.setattr(Path, "glob", fail_snapshot_glob)

    exit_code = main([
        "--baseline", str(baseline), "--id-map", str(id_map),
        "--snapshot", f"one={snapshot}", "--output", str(output),
        "--redacted-output", str(redacted_output),
    ])

    assert exit_code == 1
    assert {path: path.read_bytes() for path in protected} == before
    assert "snapshot glob failed" in capsys.readouterr().out


@pytest.mark.parametrize(
    "helper", ["_ensure_output_separate", "_ensure_output_not_snapshot_result"]
)
def test_cli_collision_check_oserror_does_not_write_failure_pair(
    tmp_path, capsys, monkeypatch, helper
):
    baseline, id_map, snapshot = _cli_files(tmp_path)
    output = tmp_path / "report.json"
    redacted_output = tmp_path / "redacted.json"
    output.write_text("previous raw\n", encoding="utf-8")
    redacted_output.write_text("previous redacted\n", encoding="utf-8")
    protected = [baseline, id_map, output, redacted_output]
    before = {path: path.read_bytes() for path in protected}

    def fail_check(*_args, **_kwargs):
        raise OSError("collision check failed")

    monkeypatch.setattr(completeness, helper, fail_check)

    exit_code = main([
        "--baseline", str(baseline), "--id-map", str(id_map),
        "--snapshot", f"one={snapshot}", "--output", str(output),
        "--redacted-output", str(redacted_output),
    ])

    assert exit_code == 1
    assert {path: path.read_bytes() for path in protected} == before
    assert "collision check failed" in capsys.readouterr().out


def test_cli_rejects_duplicate_id_map_keys(tmp_path):
    baseline, id_map, snapshot = _cli_files(tmp_path)
    id_map.write_text(
        '{"pkg.test_a":"test_a","pkg.test_a":"test_b"}', encoding="utf-8"
    )
    output = tmp_path / "report.json"
    output.write_text('{"ok": true}\n', encoding="utf-8")

    exit_code = main([
        "--baseline", str(baseline), "--id-map", str(id_map),
        "--snapshot", f"one={snapshot}", "--output", str(output),
        "--redacted-output", str(output.with_name("redacted.json")),
    ])

    assert exit_code == 1
    failure, _ = _read_cli_pair(output)
    assert failure.pop("report_id")
    assert failure == {"ok": False, "error": "duplicate JSON object key: ids.json"}


def test_raw_snapshot_rejects_duplicate_keys_without_chaining_source(tmp_path):
    snapshot = tmp_path / "raw"
    snapshot.mkdir()
    result = snapshot / "a-result.json"
    result.write_text(
        '{"fullName":"pkg.test_a","fullName":"pkg.test_b"}', encoding="utf-8"
    )

    with pytest.raises(AllureCompletenessError) as caught:
        read_allure_snapshot(snapshot, {"pkg.test_a": "test_a"})

    assert str(caught.value) == "duplicate JSON object key: a-result.json"
    assert caught.value.__cause__ is None
    assert caught.value.__context__ is None


def test_cli_rejects_duplicate_raw_result_keys(tmp_path):
    baseline, id_map, snapshot = _cli_files(tmp_path)
    (snapshot / "a-result.json").write_text(
        '{"fullName":"pkg.test_a","fullName":"pkg.test_b"}', encoding="utf-8"
    )
    output = tmp_path / "report.json"
    output.write_text('{"ok": true}\n', encoding="utf-8")

    exit_code = main([
        "--baseline", str(baseline), "--id-map", str(id_map),
        "--snapshot", f"one={snapshot}", "--output", str(output),
        "--redacted-output", str(output.with_name("redacted.json")),
    ])

    assert exit_code == 1
    failure, _ = _read_cli_pair(output)
    assert failure.pop("report_id")
    assert failure == {
        "ok": False, "error": "duplicate JSON object key: a-result.json"
    }


def test_cli_deep_json_replaces_stale_success_with_failure(tmp_path):
    baseline, id_map, snapshot = _cli_files(tmp_path)
    (snapshot / "deep-result.json").write_text("[" * 200_000, encoding="utf-8")
    output = tmp_path / "report.json"
    output.write_text('{"ok": true}\n', encoding="utf-8")

    exit_code = main([
        "--baseline", str(baseline), "--id-map", str(id_map),
        "--snapshot", f"one={snapshot}", "--output", str(output),
        "--redacted-output", str(output.with_name("redacted.json")),
    ])

    assert exit_code == 1
    failure, _ = _read_cli_pair(output)
    assert failure.pop("report_id")
    assert failure == {"ok": False, "error": "invalid Allure result JSON: deep-result.json"}


def test_cli_invalid_utf8_baseline_replaces_stale_success_with_failure(tmp_path):
    baseline, id_map, snapshot = _cli_files(tmp_path)
    baseline.write_bytes(b"\xff")
    output = tmp_path / "report.json"
    redacted_output = output.with_name("redacted.json")
    output.write_text('{"ok": true, "report_id": "stale-raw"}\n', encoding="utf-8")
    redacted_output.write_text(
        '{"ok": true, "report_id": "stale-redacted"}\n', encoding="utf-8"
    )

    exit_code = main([
        "--baseline", str(baseline), "--id-map", str(id_map),
        "--snapshot", f"one={snapshot}", "--output", str(output),
        "--redacted-output", str(redacted_output),
    ])

    assert exit_code == 1
    failure, redacted_failure = _read_cli_pair(output)
    report_id = failure["report_id"]
    assert re.fullmatch(r"[0-9a-f]{64}", report_id)
    assert failure == {
        "ok": False, "error": "baseline cannot be read", "report_id": report_id
    }
    assert redacted_failure == {
        "ok": False,
        "error": "see protected completeness report",
        "report_id": report_id,
    }


@pytest.mark.parametrize("collision", ["baseline", "id-map", "raw-result"])
def test_cli_output_collision_preserves_input_bytes(tmp_path, collision, capsys):
    baseline, id_map, snapshot = _cli_files(tmp_path)
    inputs = {
        "baseline": baseline,
        "id-map": id_map,
        "raw-result": snapshot / "a-result.json",
    }
    output = inputs[collision]
    before = {path: path.read_bytes() for path in inputs.values()}

    exit_code = main([
        "--baseline", str(baseline), "--id-map", str(id_map),
        "--snapshot", f"one={snapshot}", "--output", str(output),
        "--redacted-output", str(output.with_name("redacted.json")),
    ])

    assert exit_code == 1
    assert "must not overwrite an input file" in capsys.readouterr().out
    assert {path: path.read_bytes() for path in inputs.values()} == before


@pytest.mark.parametrize("collision", ["raw-output", "baseline"])
def test_cli_redacted_output_collision_preserves_existing_files(tmp_path, collision):
    baseline, id_map, snapshot = _cli_files(tmp_path)
    output = tmp_path / "report.json"
    output.write_text("raw previous", encoding="utf-8")
    redacted_output = output if collision == "raw-output" else baseline
    before = {path: path.read_bytes() for path in (baseline, id_map, output)}

    exit_code = main([
        "--baseline", str(baseline), "--id-map", str(id_map),
        "--snapshot", f"one={snapshot}", "--output", str(output),
        "--redacted-output", str(redacted_output),
    ])

    assert exit_code == 1
    assert {path: path.read_bytes() for path in before} == before


@pytest.mark.parametrize("output_kind", ["raw", "redacted"])
@pytest.mark.parametrize("output_exists", [False, True], ids=["absent", "existing"])
def test_cli_snapshot_result_output_is_rejected_before_reading_or_writing(
    tmp_path, capsys, monkeypatch, output_kind, output_exists
):
    baseline, id_map, snapshot = _cli_files(tmp_path)
    forbidden = snapshot / "z-result.json"
    output = tmp_path / "report.json"
    redacted_output = tmp_path / "redacted.json"
    if output_kind == "raw":
        output = forbidden
    else:
        redacted_output = forbidden
    other_output = redacted_output if output_kind == "raw" else output
    other_output.write_text("previous counterpart", encoding="utf-8")
    if output_exists:
        forbidden.write_text("previous forbidden output", encoding="utf-8")

    protected = [
        baseline,
        id_map,
        snapshot / "a-result.json",
        snapshot / "b-result.json",
        other_output,
    ]
    if output_exists:
        protected.append(forbidden)
    before = {path: path.read_bytes() for path in protected}

    def unexpected_read(*_args, **_kwargs):
        pytest.fail("an input was read before the output collision was rejected")

    monkeypatch.setattr(completeness, "_read_baseline", unexpected_read)
    monkeypatch.setattr(completeness, "_read_json_map", unexpected_read)
    monkeypatch.setattr(completeness, "read_allure_snapshot", unexpected_read)
    argv = [
        "--baseline", str(baseline), "--id-map", str(id_map),
        "--snapshot", f"one={snapshot}", "--output", str(output),
        "--redacted-output", str(redacted_output),
    ]

    for _ in range(2):
        assert main(argv) == 1
        assert "ALLURE COMPLETENESS: FAIL" in capsys.readouterr().out
        assert {path: path.read_bytes() for path in before} == before
        assert forbidden.exists() is output_exists


def test_cli_output_baseline_collision_is_conservatively_case_insensitive(
    tmp_path, capsys
):
    baseline, id_map, snapshot = _cli_files(tmp_path)
    uppercase_baseline = baseline.with_name("Baseline.txt")
    baseline.rename(uppercase_baseline)
    baseline = uppercase_baseline
    output = tmp_path / "baseline.txt"
    redacted_output = tmp_path / "redacted.json"
    redacted_output.write_text("previous redacted", encoding="utf-8")
    protected = [
        baseline,
        id_map,
        snapshot / "a-result.json",
        snapshot / "b-result.json",
        redacted_output,
    ]
    before = {path: path.read_bytes() for path in protected}

    exit_code = main([
        "--baseline", str(baseline), "--id-map", str(id_map),
        "--snapshot", f"one={snapshot}", "--output", str(output),
        "--redacted-output", str(redacted_output),
    ])

    assert exit_code == 1
    assert "must not overwrite an input file" in capsys.readouterr().out
    assert {path: path.read_bytes() for path in before} == before


def test_cli_output_pair_collision_is_conservatively_case_insensitive(
    tmp_path, capsys
):
    baseline, id_map, snapshot = _cli_files(tmp_path)
    output = tmp_path / "Report.json"
    redacted_output = tmp_path / "report.json"

    exit_code = main([
        "--baseline", str(baseline), "--id-map", str(id_map),
        "--snapshot", f"one={snapshot}", "--output", str(output),
        "--redacted-output", str(redacted_output),
    ])

    assert exit_code == 1
    assert "must not overwrite an input file" in capsys.readouterr().out
    assert not output.exists()
    assert not redacted_output.exists()


def test_cli_conservative_case_check_allows_normal_distinct_outputs(tmp_path):
    baseline, id_map, snapshot = _cli_files(tmp_path)
    output = tmp_path / "Report.json"
    redacted_output = tmp_path / "report-redacted.json"

    exit_code = main([
        "--baseline", str(baseline), "--id-map", str(id_map),
        "--snapshot", f"one={snapshot}", "--output", str(output),
        "--redacted-output", str(redacted_output),
    ])

    assert exit_code == 0
    raw_value = json.loads(output.read_text(encoding="utf-8"))
    redacted_value = json.loads(redacted_output.read_text(encoding="utf-8"))
    assert raw_value["ok"] is True
    assert raw_value["report_id"] == redacted_value["report_id"]
