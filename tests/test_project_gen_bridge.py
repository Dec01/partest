"""The generator bridge is gone; the separate distribution remains installable."""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def _run_isolated(script: str, cwd: Path) -> subprocess.CompletedProcess:
    """Use only this checkout, never the caller's cwd or PYTHONPATH."""
    prefix = f"import sys\nsys.path.insert(0, {str(REPO_ROOT)!r})\n"
    return subprocess.run(
        [sys.executable, "-I", "-c", prefix + script],
        cwd=cwd,
        capture_output=True,
        text=True,
    )


def test_project_gen_package_is_not_on_disk():
    assert not (REPO_ROOT / "partest" / "project_gen").exists()


def test_removed_bridge_fails_without_touching_optional_generator(tmp_path):
    script = """\
import importlib
import sys

class BlockGenerator:
    def find_spec(self, fullname, path=None, target=None):
        if fullname == 'partest_gen' or fullname.startswith('partest_gen.'):
            raise AssertionError('partest must not import partest_gen')
        return None

sys.meta_path.insert(0, BlockGenerator())
import partest
for name in ('partest.project_gen', 'partest.project_gen.cli'):
    for _ in range(2):
        try:
            importlib.import_module(name)
        except ModuleNotFoundError as exc:
            assert exc.name == 'partest.project_gen', (name, exc.name, str(exc))
        else:
            raise AssertionError(name + ' unexpectedly resolved')
        assert name not in sys.modules
assert not hasattr(partest, 'project_gen')
"""
    result = _run_isolated(script, tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr


def _extras_require():
    """``extras_require`` as written in setup.py, read without running it."""
    source = (REPO_ROOT / "setup.py").read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "setup":
            for keyword in node.keywords:
                if keyword.arg == "extras_require":
                    return ast.literal_eval(keyword.value)
    raise AssertionError("setup(extras_require=...) not found in setup.py")


def test_gen_extra_still_installs_the_separate_distribution():
    """The convenience extra survives the import bridge it used to support."""
    gen = _extras_require()["gen"]

    assert any(req.split(">")[0].split("=")[0].strip() == "partest-gen" for req in gen), gen


def test_the_console_script_is_not_declared_here():
    """Two distributions declaring one command make the winner depend on install order."""
    setup = (REPO_ROOT / "setup.py").read_text(encoding="utf-8")
    assert "partest-gen=" not in setup, (
        "the partest-gen console script belongs to the partest-gen distribution"
    )
