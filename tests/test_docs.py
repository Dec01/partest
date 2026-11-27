"""Documentation health, checked with the rest of the suite.

Documentation rot is a regression like any other, so the wiki linter runs inside pytest rather
than as an optional chore. See ``docs/wiki/decisions/docs-architecture.md``.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS = REPO_ROOT / "tools"

pytestmark = pytest.mark.skipif(
    not (REPO_ROOT / "docs" / "wiki").is_dir(),
    reason="documentation wiki is not part of the installed package",
)


def _run(script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(TOOLS / script), *args],
        cwd=REPO_ROOT, capture_output=True, text=True,
    )


def test_wiki_lint_has_no_errors():
    result = _run("docs_lint.py")
    assert result.returncode == 0, result.stdout + result.stderr


def test_wheel_docs_match_the_wiki():
    """partest/docs is generated; a stale copy would ship wrong or internal content."""
    result = _run("docs_build_wheel.py", "--check")
    assert result.returncode == 0, (
        "partest/docs is out of date — run `python tools/docs_build_wheel.py`\n"
        + result.stdout
    )


def test_wiki_pages_use_canonical_case_sensitive_order(tmp_path, monkeypatch):
    """Path sorting must not depend on the host filesystem's case semantics."""
    from tools import docs_common

    for relative in ("a.md", "B.md", "c.md", "D.md", "nested/d.md", "nested/C.md"):
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# page\n", encoding="utf-8")

    monkeypatch.setattr(docs_common, "WIKI_DIR", tmp_path)
    ordered = [page.path.relative_to(tmp_path).as_posix() for page in docs_common.load_pages()]
    assert ordered == ["B.md", "D.md", "a.md", "c.md", "nested/C.md", "nested/d.md"]


def test_shipped_docs_are_readable_through_the_package():
    from partest.docs import list_docs, read_doc

    names = list_docs()
    assert names, "no documentation shipped in the package"
    for name in names:
        assert read_doc(name).strip(), f"{name} is empty"


def test_agents_file_stays_short():
    """AGENTS.md is always in context; length is a budget, not a style preference."""
    lines = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8").splitlines()
    assert len(lines) <= 60, f"AGENTS.md grew to {len(lines)} lines (limit 60)"


def test_procedures_are_plain_markdown_and_indexed():
    expected = {"cover-api.md", "release.md", "docs.md"}
    directory = REPO_ROOT / "procedures"
    procedures = sorted(directory.glob("*.md"))
    assert {path.name for path in procedures} == expected | {"README.md"}
    index = (directory / "README.md").read_text(encoding="utf-8")
    for name in sorted(expected):
        path = directory / name
        text = path.read_text(encoding="utf-8")
        assert text.startswith("# "), f"{path}: expected a plain Markdown heading"
        assert not text.startswith("---"), f"{path}: loader frontmatter is not needed"
        assert f"[{name}]({name})" in index, f"{path}: missing from procedures/README.md"


def test_package_advertises_its_types():
    """py.typed is a promise to consumers' type checkers; it must ship."""
    assert (REPO_ROOT / "partest" / "py.typed").is_file()
    setup = (REPO_ROOT / "setup.py").read_text(encoding="utf-8")
    assert "py.typed" in setup, "py.typed must be listed in package_data"


@pytest.mark.parametrize(
    "name", ("aqa_name", "aqa_code", "aqa_short", "aqa_fill", "aqa_prefixed")
)
def test_removed_data_marker_aliases_do_not_resolve(name):
    """The 3.0.0 removal covers attributes and ``from module import name`` alike."""
    import partest.data_marker as markers

    assert not hasattr(markers, name)
    with pytest.raises(ImportError, match=name):
        exec(f"from partest.data_marker import {name}", {})


def test_deprecated_alias_mechanism_is_gone_and_supported_helpers_work():
    import warnings

    import partest.data_marker as markers

    assert not hasattr(markers, "_deprecated_alias")
    with warnings.catch_warnings():
        warnings.simplefilter("error", DeprecationWarning)
        assert markers.TEST_MARKER in markers.marked_name("Item")
        assert markers.TEST_MARKER in markers.marked_code("it")
        assert markers.TEST_MARKER in markers.marked_short()
        assert markers.fill_with_marker(len(markers.TEST_MARKER) + 2).startswith(
            markers.TEST_MARKER
        )
        assert markers.prefix_marker("Item").startswith(markers.TEST_MARKER)


# --- What reaches PyPI ----------------------------------------------------

# The consumer project this library grew out of must not be named in anything
# published. `_aqa_monitor` is still a real legacy attribute; the removed data-marker
# aliases need no dedicated exception, while historical mentions remain harmless.
_ALLOWED_LEGACY = ("_aqa_monitor",)


def _names_a_consumer(text: str) -> list:
    import re

    hits = []
    for match in re.finditer(r"\w*aqa\w*", text, re.IGNORECASE):
        token = match.group(0)
        if token.lower().startswith("aqa_") or token.lower().startswith("_aqa"):
            continue
        if token.lower() in (a.lower() for a in _ALLOWED_LEGACY):
            continue
        hits.append(token)
    return hits


def _shipped_files():
    """Files MANIFEST.in publishes, plus the package itself."""
    files = [REPO_ROOT / "CHANGELOG.md"]
    files += sorted((REPO_ROOT / "partest").rglob("*.md"))
    files += sorted((REPO_ROOT / "partest").rglob("*.py"))
    return [f for f in files if f.is_file() and "__pycache__" not in f.parts]


def _published_packages() -> set:
    """Every package inside `partest`, asked of the import system rather than of a glob.

    An expectation for the walk above, produced by a different mechanism and from a
    different starting point: `pkgutil.iter_modules` goes through the path finders (and
    imports nothing), beginning at the package Python actually loaded rather than at a path
    written out here — so a walk whose root moved is measured against a tree that did not.
    """
    import pkgutil

    import partest

    def walk(directory, name):
        found = {name}
        for info in pkgutil.iter_modules([str(directory)]):
            if info.ispkg:
                found |= walk(directory / info.name, f"{name}.{info.name}")
        return found

    return walk(Path(partest.__file__).resolve().parent, "partest")


def _wheel_doc_names() -> set:
    """Files `partest/docs` must hold — the wiki pages marked `ships_in_wheel`.

    Read off the generated wiki index rather than off the directory being checked: asking
    `partest/docs` what is in `partest/docs` cannot tell an empty directory from a complete
    one, and that is the whole failure this premise exists to catch.
    """
    import json

    index = json.loads((REPO_ROOT / "docs" / "wiki" / "index.json").read_text(encoding="utf-8"))
    return {
        page["slug"].replace("/", "-") + ".md"
        for page in index["pages"]
        if page.get("ships_in_wheel")
    }


def _assert_the_walk_found_everything_that_ships(files) -> None:
    """Premise for every check below: the corpus is the published tree, not a fragment of it.

    A guard of the form "collect files, assert no offender among them" reports success on an
    empty collection — a root that moved, a mask that narrowed, a generator that never ran.
    So the corpus is measured against a named expectation before anything is asserted about
    its content: every package that ships is represented, every shipped doc is there, and the
    changelog — the one file outside the package — was picked up too.
    """
    expected_packages = _published_packages()
    expected_docs = _wheel_doc_names()
    assert len(expected_packages) > 1 and expected_docs, (
        f"the expectation itself is empty: the package tree is {sorted(expected_packages)} "
        f"and the wiki index marks {len(expected_docs)} page(s) as shipping"
    )

    found_packages = {
        ".".join(f.relative_to(REPO_ROOT).parent.parts) for f in files if f.suffix == ".py"
    }
    assert not expected_packages - found_packages, (
        f"the walk read no module of {sorted(expected_packages - found_packages)} — a check "
        "over this corpus would report «no offenders» for files it never opened"
    )
    found_docs = {f.name for f in files if f.suffix == ".md" and f.parent.name == "docs"}
    assert found_docs == expected_docs, (
        "the shipped documentation on disk is not the set the wiki marks as shipping"
    )
    assert REPO_ROOT / "CHANGELOG.md" in files, "the changelog is published and must be read"


# The test-data marker defaults to "AQA", the ordinary abbreviation for automated QA.
# It is a deliberate neutral default, not a project name, and cleanup depends on it —
# so this file is expected to contain it and is checked separately below.
_MARKER_DEFAULT_FILES = {"partest/data_marker.py"}


def test_nothing_published_names_the_consumer_project():
    files = _shipped_files()
    _assert_the_walk_found_everything_that_ships(files)

    offenders = {}
    for path in files:
        rel = path.relative_to(REPO_ROOT).as_posix()
        if rel in _MARKER_DEFAULT_FILES:
            continue
        hits = _names_a_consumer(path.read_text(encoding="utf-8", errors="replace"))
        if hits:
            offenders[rel] = sorted(set(hits))
    assert not offenders, f"consumer project named in published files: {offenders}"


def test_the_marker_default_is_present_and_overridable():
    """Cleanup matches on the marker, so an empty one would make it match everything."""
    import os
    import subprocess
    import sys

    from partest.data_marker import TEST_MARKER, marked_name

    assert TEST_MARKER == "AQA"
    assert TEST_MARKER in marked_name("Client")

    env = {**os.environ, "TEST_DATA_MARKER": "QA1", "PYTHONPATH": str(REPO_ROOT)}
    result = subprocess.run(
        [sys.executable, "-c",
         "from partest.data_marker import TEST_MARKER, marked_name;"
         "print(TEST_MARKER); print(marked_name('X'))"],
        capture_output=True, text=True, env=env, cwd=REPO_ROOT,
    )
    assert result.returncode == 0, result.stderr
    marker, name = result.stdout.split()[0], result.stdout.strip().splitlines()[1]
    assert marker == "QA1", "TEST_DATA_MARKER must override the default"
    assert name.startswith("QA1"), "generated names must carry the overridden marker"


def test_manifest_excludes_the_repository_only_material():
    """Tests and the wiki carry internal references and repo-only dependencies."""
    manifest = (REPO_ROOT / "MANIFEST.in").read_text(encoding="utf-8")
    for pruned in ("prune tests", "prune docs", "prune tools", "prune procedures"):
        assert pruned in manifest, f"MANIFEST.in must {pruned!r}"
    assert "exclude README.md" in manifest, (
        "the root README is repo-facing and links to paths that do not ship"
    )


def test_shipped_docs_do_not_point_at_repository_paths():
    """A user has no docs/wiki, tools/ or maintainer procedures to follow."""
    import re

    shipped = sorted((REPO_ROOT / "partest" / "docs").glob("*.md"))
    expected = _wheel_doc_names()
    # The premise: these are the pages the wiki says ship, all of them. `partest/docs` is
    # generated — before it is generated the glob is empty, and a loop over nothing passes
    # this check while the package ships no documentation at all.
    assert expected, "the wiki index marks no page as shipping — there is nothing to check"
    assert {p.name for p in shipped} == expected, (
        f"partest/docs is not what the wiki ships: missing {sorted(expected - {p.name for p in shipped})}, "
        f"stray {sorted({p.name for p in shipped} - expected)}"
    )

    for path in shipped:
        text = path.read_text(encoding="utf-8")
        stray = re.findall(r"docs/wiki/[\w/-]+|tools/[\w]+\.py|procedures/[\w.-]+", text)
        assert not stray, f"{path.name} points at repo-only paths: {sorted(set(stray))}"
