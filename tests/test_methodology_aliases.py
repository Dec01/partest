"""Regression checks for the flat methodology paths removed in 3.0.0."""

from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
METHODOLOGY_DIR = REPO_ROOT / "partest" / "methodology"
MOVED_IN_2_0_0 = (
    "classifier",
    "inference",
    "matrix",
    "overrides",
    "steps",
    "subtypes",
)


@pytest.mark.parametrize("leaf", (*MOVED_IN_2_0_0, "_moved"))
def test_compatibility_module_is_not_on_disk(leaf):
    assert not (METHODOLOGY_DIR / f"{leaf}.py").exists()


@pytest.mark.parametrize("leaf", MOVED_IN_2_0_0)
def test_removed_path_fails_repeatedly_in_isolated_interpreter(leaf, tmp_path):
    """Neither a warm import cache nor a sibling checkout can resurrect an old path."""
    old = f"partest.methodology.{leaf}"
    new = f"partest.methodology.api.{leaf}"
    script = f"""\
import importlib
import sys
sys.path.insert(0, {str(REPO_ROOT)!r})
supported = importlib.import_module({new!r})
assert supported.__file__.startswith({str(REPO_ROOT)!r})
for _ in range(2):
    try:
        importlib.import_module({old!r})
    except ModuleNotFoundError as exc:
        assert exc.name == {old!r}, (exc.name, str(exc))
    else:
        raise AssertionError({old!r} + ' unexpectedly resolved')
    assert {old!r} not in sys.modules
assert not hasattr(sys.modules['partest.methodology'], {leaf!r})
"""
    result = subprocess.run(
        [sys.executable, "-I", "-c", script],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize(
    "leaf,public_name",
    [
        ("classifier", "classify_endpoint"),
        ("inference", "infer_test_type"),
        ("matrix", "required_test_cases"),
        ("overrides", "active_overrides"),
        ("steps", "call_depth"),
        ("subtypes", "MethodSubtype"),
    ],
)
def test_supported_methodology_path_still_exports_its_api(leaf, public_name):
    module = importlib.import_module(f"partest.methodology.api.{leaf}")

    assert Path(module.__file__).resolve().is_relative_to(REPO_ROOT)
    facade = importlib.import_module("partest.methodology")
    assert public_name in facade.__all__
    assert getattr(module, public_name) is getattr(facade, public_name)


def test_active_overrides_has_two_supported_homes():
    import partest.methodology as facade
    import partest.methodology.api as api
    from partest.methodology.api.overrides import active_overrides

    assert facade.active_overrides is active_overrides
    assert api.active_overrides is active_overrides
    assert "active_overrides" in facade.__all__
    assert "active_overrides" in api.__all__


def test_supported_packages_import_without_deprecation_warnings(tmp_path):
    script = f"""\
import sys
sys.path.insert(0, {str(REPO_ROOT)!r})
import partest.methodology
import partest.methodology.api
import partest.methodology.ui
"""
    result = subprocess.run(
        [sys.executable, "-I", "-W", "error::DeprecationWarning", "-c", script],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
