import json
from pathlib import Path

import pytest

import partest.allure_completeness as completeness
from partest.allure_completeness import (
    AllureCompletenessError,
    main,
    read_allure_snapshot,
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


@pytest.mark.parametrize("content", ["not json", "[]"])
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


def test_cli_writes_complete_report(tmp_path, capsys):
    baseline, id_map, snapshot = _cli_files(tmp_path)
    output = tmp_path / "report.json"

    exit_code = main([
        "--baseline", str(baseline), "--id-map", str(id_map),
        "--snapshot", f"one={snapshot}", "--output", str(output),
    ])

    assert exit_code == 0
    assert json.loads(output.read_text(encoding="utf-8"))["ok"] is True
    assert "ALLURE COMPLETENESS: OK" in capsys.readouterr().out


def test_cli_writes_incomplete_report_and_fails(tmp_path, capsys):
    baseline, id_map, snapshot = _cli_files(tmp_path)
    baseline.write_text("test_a\ntest_b\ntest_missing\n", encoding="utf-8")
    output = tmp_path / "report.json"

    exit_code = main([
        "--baseline", str(baseline), "--id-map", str(id_map),
        "--snapshot", f"one={snapshot}", "--output", str(output),
    ])

    assert exit_code == 1
    assert json.loads(output.read_text(encoding="utf-8"))["missing"] == ["test_missing"]
    assert "ALLURE COMPLETENESS: FAIL" in capsys.readouterr().out


def test_cli_rejects_duplicate_snapshot_selector(tmp_path, capsys):
    baseline, id_map, snapshot = _cli_files(tmp_path)
    output = tmp_path / "report.json"
    output.write_text('{"ok": true}\n', encoding="utf-8")

    exit_code = main([
        "--baseline", str(baseline), "--id-map", str(id_map),
        "--snapshot", f"one={snapshot}", "--snapshot", f"one={snapshot}",
        "--output", str(output),
    ])

    assert exit_code == 1
    failure = json.loads(output.read_text(encoding="utf-8"))
    assert failure["ok"] is False
    assert failure["error"] == "duplicate snapshot selector"
    assert "duplicate snapshot selector" in capsys.readouterr().out
