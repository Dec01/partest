---
title: Package map — what lives where
status: current
verified: 2026-11-27
sources: [partest/methodology/__init__.py, partest/__init__.py, partest/client.py, partest/coverage.py, partest/parparser.py, partest/openapi.py, partest/reports/__init__.py, partest/reporting/__init__.py, partest/ui/__init__.py, partest/security/__init__.py, partest/auth/__init__.py, partest/tls.py, partest/http/client.py, partest/call_storage.py, partest/reports/payload.py, partest/pytest_plugin.py, partest/conf.py, partest/optin.py, partest/polling.py, partest/rounding.py, partest/known_defect.py, partest/reports/compare.py, partest/allure_completeness.py]
audience: agent
ships_in_wheel: true
---

# Package map

Orientation before reading code. Module docstrings and `__all__` are the real contract; this page
only says where to look.

```text
partest/
  client.py            ApiClient — async HTTP + coverage tracking + rich status errors
  coverage.py          track_api_calls, endpoint classification entry point; spec loaded on first use
  call_storage.py      per-process counters; dump/merge for xdist
  test_types.py        TypesTestCases, canonicalize_type, TYPE_LABELS
  conf.py              load/validate confpartest; swagger_files grammar and swagger_auth validation
  parparser.py         OpenAPIParser / SwaggerSettings — coverage parsing and source-scoped HTTPS Basic Auth
  openapi.py           resolve_swagger / resolve_from_confpartest — spec limits, redirects and service auth
  tracking.py          TrackingApiClient, CreatedRegistry, id extractors, resource owners
  polling.py           poll_until / poll_until_sync — wait for a terminal state, keep the path
  rounding.py          agrees_with_formula / agrees_with_sum / assert_all_agree — tolerance derived from scales
  files.py             upload byte factories and mutation corpus; deterministic zip/xlsx bytes
  optin.py             opt-in marker sets for the pytest plugin (ini `partest_optin_markers`); would_select
  known_defect.py      @pytest.mark.known_defect — strict xfail that only an AssertionError in the body satisfies
  payloads.py          BaseRequestBody
  validation/          BaseResponseValidator, ProblemDetail* (+ declared extensions), raw IncorrectBody cases
  data_marker.py       TEST_MARKER, marked_name/code/short — test-data naming
  env/                 project root, .env loading, require_env
  http/                Config, HeadersBind, httpx_client/httpx_async_client factory
  auth/                TokenManager, JWT decode
  reporting/           check_* helpers, «not measured» third outcome, steps, attaches, instrumented requests
  reports/             coverage analyzer, JSON payload, HTML, compare/badge/stubs/history
  allure_completeness.py fail-closed raw Allure shard completeness by explicit test IDs
  methodology/         methodology SoT, two areas:
    api/               subtypes, matrix, classifier, inference, steps (derived from OpenAPI)
    ui/                surfaces, checks, matrix, steps (surface type declared by the consumer)
    <name>.py          deprecated aliases for the pre-2.0.0 paths, same objects, gone in 3.0.0
  security/            RiskProfile model, SecHttp raw transport, JWT tampering
  collections/         BaseCollection, CollectionsManager
  ui/                  partest[ui]: BasePage, PageMonitor, Storage, visual, capture_baselines
  project_gen/         deprecated bridge to the separate partest-gen distribution
  redact.py            secret redaction: redact_text, redact_url, redact_mapping, redact_headers
  http_retry.py        transport retries
  flags.py             coerce_bool/env_bool — one reading of every on/off switch
  tls.py               one place deciding verify= for every client (see below)
  zorro_report.py      zorro() — Allure + simple coverage HTML
  docs/                generated user docs shipped in the wheel (do not hand-edit)
```

## Roles

| Module | Role |
|---|---|
| `ApiClient` | the only sanctioned way to make suite HTTP calls — raw httpx calls are invisible to coverage |
| `tls` | `default_verify()` / `resolve_verify()`: certificates are verified unless the project says otherwise |
| `TrackingApiClient` / `CreatedRegistry` | record created ids, clean up in LIFO with 409 retry; a resource can belong to a wider area than the test — see [[howto/recipes]] |
| `polling` | `poll_until`: a background job to its terminal state, with the states seen and a timeout that says where it stopped — see [[howto/layers]] |
| `rounding` | `agrees_with_formula` / `agrees_with_sum`: "this value is that formula" within the rounding of every input and the output, and how sharp that check was; `Rounded(..., significant=N)` for an unrounded computed float, `rounding="floor" / "ceiling" / "toward_zero"` for a value rounded one way; `assert_all_agree` — one verdict and one protocol for many checks — see [[howto/layers]] |
| `TokenManager` | OIDC multi-role token cache; credentials come from an injected provider |
| `Config` / `HeadersBind` | header and param builders, `apply_token` binding |
| `httpx_client` / `httpx_async_client` | a client of your own **inside** the TLS policy — no retries, no coverage |
| `reporting` (`import partest.reporting as ah`) | `ah.check_*`, Allure steps and attaches; `check_measured` adds a third outcome, «not measured»; Allure is a soft dependency |
| `reports` | `zorro_enhanced`, `coverage.json`, interactive HTML, `python -m partest.reports` CLI |
| `allure_completeness` | fail-closed expected/actual manifest proof for raw Allure shards; exact caller-owned ID mapping and atomic JSON — see [[components/allure-completeness]] |
| `methodology.api` | subtypes × matrix × inference, all derived from the specification — see [[concepts/methodology]] |
| `methodology.ui` | surfaces × checks × depth; no classifier — the surface type is declared, not inferred |
| `security` | `RiskProfile` model, `SecHttp`, `build_tampered_set`; entity PROFILES stay in the consumer |
| `ui` | shared UI harness only; page objects stay in the consumer — see [[howto/ui]] |
| `project_gen` | deprecated bridge to `partest_gen`; the scaffold is its own distribution, `pip install partest-gen` |

## Public surface

Everything re-exported from `partest/__init__.py` is public and covered by the alias policy
(legacy names kept at least one minor). Submodule internals are not.

```python
from partest import (
    ApiClient, TrackingApiClient, CreatedRegistry, TokenManager,
    BaseRequestBody, Config, HeadersBind, SecHttp, build_tampered_set,
    TypesTestCases, canonicalize_type, marked_name, TEST_MARKER,
    RiskProfile, BaseCollection, CollectionsManager, reset_storage,
)
import partest.reporting as ah
from partest.validation import BaseResponseValidator, ProblemDetailValidation
from partest.reports import zorro_enhanced
from partest.zorro_report import zorro
from partest.ui import BasePage, PageMonitor, Storage          # partest[ui]
```

## Consumer side

Never in this package: `confpartest.py` values, project tests, entity paths/DTO, RBAC roles,
page objects, SQL cleanup, baselines. Those belong to the suite that uses partest — the library
stays project-agnostic so a second project can adopt it without stripping anything out.

## pytest plugin

Auto-loads via the `pytest11` entry point (`partest/pytest_plugin.py`) and does two unrelated
things, each behind its own switch — a third, opt-in marker sets, that is inert until the
ini file asks for it, and a fourth, the `known_defect` marker, registered in every session
(both below).

| Switch | Default | Governs |
|---|---|---|
| `PARTEST_PYTEST_PLUGIN=0` / `pytest_plugin = False` | on | Allure display names from docstrings, failure summary attachment |
| `PARTEST_RUN_METADATA=0` / `run_metadata = False` | on | `run_info["selection"]`: the `-m`/`-k` expression and how many tests were deselected |

`pytest -p no:partest` disables the plugin entirely, both halves.

Turning the Allure half off is normal — a project that owns its Allure hooks would otherwise get
double titles and double attachments. **It does not turn off the run metadata.** It used to, and
that was a defect: recording the selection attaches nothing and prints nothing, so it has nothing
to collide with, while losing it costs the report the only exact signal that a run covered a
subset of the suite ([[concepts/coverage-honesty]]). The deselected count is a set of node ids,
so a parallel run merges them: workers deselect the *same* tests, and sets merge where counts
would double. The same representation makes a second run in one process harmless.
When the change landed is in [[howto/migration]].

### Where `confpartest` is found, and when

Importing `partest` reads no project file and touches no network. The OpenAPI spec is loaded on
the first tracked call or report, `subtype_overrides` on the first classification; what was
decided is forgotten when the pytest session ends (`pytest_unconfigure`).

Every reader finds the file the same way (`partest.conf._find_confpartest`): already imported;
importable from `sys.path` (`pythonpath = .`, or a `conftest.py` beside the ini file); else
`confpartest.py` in the ini file's directory (pytest's rootdir when there is no ini file), loaded
by location. That last step needs the plugin — it reports the directory in `pytest_configure` —
and is skipped with `--noconftest` / `-p no:conftest`, when the directory contains neither the
current directory nor the test paths, and for the plugin's own switches (`pytest_plugin`,
`run_metadata`): they are read in every session, so they neither execute a file nobody else
asked for nor read one loaded that way. A session starts from a clean slate and puts back what
was decided before it, so nested and sequential sessions in one process do not see each other's
specification; under pytest-xdist the workers' summary lines reach the controller. A file loaded that way, or one that failed to load, is named in a
`partest: confpartest` section of the terminal summary; a report that counts nothing gets a
`partest: coverage NOT COUNTED` section with the reason. Neither is a warning: both come from
hooks where `filterwarnings = error` would make a warning an internal error.

### Opt-in marker sets

Tests that must not run in a plain `pytest` — long, expensive, needing a stand prepared by
hand — are **deselected**, not skipped, until someone asks for them. An everlasting skip sits
in every report and teaches people to read past it; a deselected test is simply not in the run.

```ini
[pytest]
partest_optin_markers =
    slow:RUN_SLOW
    nightly
markers =
    slow: long-running, opt-in
    slow_db: the database part of slow
    nightly: only when asked for
```

A test carrying `slow` or any `slow_*` marker — the set's *family* — stays in the run when
either holds:

- the variable after the colon reads as true (`RUN_SLOW=1`; same words as every other partest
  switch), which takes the whole set regardless of `-m`;
- the `-m` expression **asks for the family**: it depends on the family positively in at
  least one context. With `M` the test's markers, `F` its family markers and `I` the marker
  names the expression mentions outside the family, evaluated by pytest's own parser:

  ```text
  expr(M)  and  there is S ⊆ I with  expr(S) = False  and  expr(S ∪ F) = True
  ```

| `-m` | test marked | in the run | why |
|---|---|---|---|
| `slow`, `slow_db`, `slow and not flaky` | `slow`, `slow_db` | yes | `S = ∅`: false without the family, true with it |
| `slow or api` | `slow`, `api` | yes | `S = ∅` again: `api` matching too does not cancel the request |
| `slow or not flaky` | `slow`, with or without `flaky` | yes | `S = {flaky}`: false, then true once `slow` is added |
| `nightly or slow` | `nightly`, `slow` (two sets) | yes | the same, for each set |
| `not slow_db and not flaky` | `slow` | **no** | adding `slow` never turns it true — the classic workaround does not pull the set in |
| `smoke` | `smoke`, `slow` | **no** | about something else: `slow` changes nothing about it |

Every `S` is tried — 2^k evaluations for `k` names outside the family. Above 8 such names the
search gives way to a two-context rule, `expr(M) and (not expr(M − F) or (expr(F) and not
expr(∅)))`, which never selects more and can miss a request phrased through many names.

The rule is an evaluation, not a search for the word: a substring check would take the
workaround row as a request. Keyword matching such as `-m "slow(level=2)"` means what it means
to pytest. The parser is `_pytest.mark.expression`, a private module — one of the two reasons
`setup.py` caps pytest below 10.

- **Sub-markers by prefix:** `slow` covers `slow_*`. A set is one family of names, and a prefix
  keeps a new member from slipping out of it because a list was not extended. The price is that
  a marker named `slow_something` joins the set whether or not that was meant — so the session
  header names what each prefix captured among the registered markers
  (`partest opt-in markers: slow (or RUN_SLOW=1) covers: slow, slow_db`), and the collection
  summary the markers it met on tests and how many it deselected. A marker outside the family
  joins with its own entry and the same variable (`heavy:RUN_SLOW`).
- A test in two sets must be opted into both.
- Deselected tests go through `pytest_deselected`, so they show in pytest's summary and in
  `run_info["selection"]` like any other filter.
- **The decision is in the run metadata.** `run_info["selection"]["optin"]` — `coverage.json`
  `meta.selection.optin` — holds, per set, how it was decided and how many tests it removed:
  `{"slow": {"state": "off" | "markexpr" | "env", "env": "RUN_SLOW", "deselected": 3}}`. It
  crosses xdist shards like the rest of the selection. The key is additive: `partialRun` does
  not read it. `python -m partest.reports compare` does: two payloads that both carry it and
  disagree on a set's state are reported as not comparable — the run with the expensive set
  switched on simply has more cases, and nothing else in the payload would say why. When only
  one payload carries the key and a set there deselected tests or ran by its variable, the
  result gets a soft entry in `notes` — "comparability cannot be confirmed" — which leaves
  `comparable` alone: an older artifact proves nothing either way. The same verdict alone:
  `partest.reports.optin_comparable(old, new)` → `(True, [])` same states, `(False,
  ["slow: off → env", …])` different, `(None, [])` when either payload has no record.
- **Checking a configuration without running pytest.** The rule is public in
  `partest.optin`: `would_select(marks, optin_markers, markexpr="", environ=None)` answers
  "does a test with these marks stay in the run" for the ini value as written (one string or
  the `config.getini` list), pytest's own `-m` included; `is_selected(optin_set, markexpr,
  marks, environ)` and `selected_through(markexpr, marks, optin_set)` are its parts for one
  set. `-k`, `skip` and other plugins are not modelled.

  ```python
  from partest.optin import would_select

  ini = "slow:RUN_SLOW nightly"
  assert would_select(["slow", "slow_db"], ini, "slow")
  assert not would_select(["slow"], ini, "not slow_db and not flaky")
  assert would_select(["slow"], ini, "", environ={"RUN_SLOW": "1"})
  ```
- With `partest_optin_markers` empty nothing is registered and nothing is printed. A malformed
  entry is a usage error, not a silently ignored line.
- Markers are still registered under `markers` — `--strict-markers` is not this plugin's job.
- Not behind `PARTEST_PYTEST_PLUGIN` or `PARTEST_RUN_METADATA` (the latter only stops the
  metadata record): it decides what runs, and a project that turned the Allure half off still
  wants its long tests kept out.
- **`-p no:partest` turns this off too** — and then the opt-in sets are ordinary tests: the
  expensive suites start running in every plain `pytest`. A project that disables the plugin
  and still has opt-in sets needs its own deselection.

### Known defects: `@pytest.mark.known_defect`

`xfail` counts any failure as the expected one: a setup that could not reach the stand, a
fixture timeout, a `ConnectionError` in the body — all read as XFAIL, "the defect is still
there", when nothing about the defect was observed. `known_defect` is a strict xfail that only
an assertion satisfies:

```python
@pytest.mark.known_defect("BUG-123", reason="total ignores the discount")
async def test_total_with_discount(api):
    ...
    assert body["total"] == expected
```

| What happened | Outcome |
|---|---|
| `AssertionError` in the test body — `assert`, `ah.check_*`, a status or schema mismatch in `make_request` (500 included) | **XFAIL**, reason `BUG-123: total ignores the discount` |
| a status mismatch (`StatusMismatchError`) with 502, 503 or 504 — a gateway or the stand did not answer (429 is not here: throttling is the service's own behaviour, a reproduction) | **failed**, with a `known_defect` report section: not a reproduction |
| any other exception in the body (network, httpx's timeout, `KeyError`, `pytest.fail`) | **failed**, with the same section |
| an error in setup or teardown | **error**, with the same section |
| the body passes | **failed** `[XPASS(strict)] BUG-123 …` — fixed? remove the marker |

When the defect *is* a gateway status (an ingress answering 502 because the service falls
over), assert it in the body, for that status only — any other status stays what it was:

```python
try:
    await api.make_request(..., expected_status_code=200)
except StatusMismatchError as err:
    if err.status_code != 502:
        raise
    raise AssertionError(f"BUG-123 reproduced: {err.status_code}") from None
```

The id is in the XFAIL reason (`-rx`), in `item.user_properties` as `("known_defect", id)` —
JUnit XML writes it as a property — and, with allure-pytest, an Allure issue link (map an id to
a URL with `--allure-link-pattern=issue:…/{}`). A marker without an id is a setup error.
`--runxfail` turns it off, as for `xfail`; together with `xfail` on one test it is a setup
error, and `pytest.xfail()` in the body is left to pytest. The verdict is set inside the
report wrappers of other plugins: allure-pytest records a reproduction as skipped (XFAIL) and
a fixed defect as failed; pytest-rerunfailures does not re-run a reproduction or hold back the
finalizers of its module fixtures. Registered in every session, behind neither switch: it
decides an outcome. `-p no:partest` removes it, and `--strict-markers` then rejects the
marker; a suite with its own `known_defect` marker of another signature gets a setup error on
each such test — rename it, or move it to this signature and drop its hooks.

The line is drawn by the exception's type, not by what it means. A helper that reports a
timeout or a missing environment as an `AssertionError` inside the body —
`partest.polling.PollTimeout`, Playwright's `expect` — counts as a reproduction. Put such
waits in a fixture (its failure is an error) or assert what the defect is about; where the
line should be is an open question for the maintainers.

## TLS verification

Every client in the package — `ApiClient`, `SecHttp`, `TokenManager`, `CreatedRegistry.cleanup`,
`TrackingApiClient`, and the browser context of `capture_baselines` — takes its `verify=` from
`partest/tls.py` when the caller does not pass one. **Certificates are verified.** They used not
to be, and `ApiClient(domain)` said nothing about it — see [[howto/migration]] for the release
that changed it and for the one line that restores the old behaviour.

```bash
PARTEST_TLS_VERIFY=0                     # a self-signed stand: off for the whole run
PARTEST_TLS_VERIFY=/etc/ssl/corp-ca.pem  # better: trust the private CA, keep checking
```

```python
# confpartest.py — the same decision, in the project instead of the environment
tls_verify = False
```

The environment wins over `confpartest`; an explicit `verify=` on a call wins over both. Whenever
verification ends up off, the run emits one `partest.tls.TLSVerificationDisabled` warning —
once per process, so it is visible in the pytest summary without being noise per request — and
the report carries `meta.tlsVerified: false`, because a warning does not survive the session.
"Off" includes an `ssl.SSLContext` built with `verify_mode = ssl.CERT_NONE`: it accepts any
certificate, so it is recorded like `verify=False` rather than passing for verification.

Need a client of your own? `partest.http.httpx_client` / `httpx_async_client` build one with
the same decision applied, so a fixture fetching a live specification no longer has to leave
the policy to accept a self-signed stand — see [[howto/enterprise]]. Inside the package these
two are the **only** place that calls httpx's constructors; a test in `tests/test_tls_factory.py`
fails if a module grows a raw one again. Both take `env_only=True` to stop at the environment
and not read `confpartest`, the way `default_verify` and `partest.ui.ignore_https_errors` do.

`meta.tlsVerified: true` means "no client partest built for this run skipped verification". It
cannot mean more than that: a consumer may still construct an httpx client by hand, and an
injected `client=` decided its TLS before partest saw it.

### Which hosts, not only whether

`tlsVerified` is one bit for a whole run and says that **at least one** connection went
unchecked — not that every one did. One auxiliary service is enough to switch it off. Measured
on a consumer: a plugin of theirs sits in `addopts` and signs into an auxiliary service with a
self-signed certificate while pytest is still configuring itself, so every run of that project —
including runs that never call the API — went unverified by that one connection. The flag went `false` honestly and always, and "the suite ran
unverified throughout" stopped being distinguishable from "one service host was accepted, the
stand was verified from the first call to the last".

Two lists stand next to the flag and never instead of it:

```json
"meta": {
  "tlsVerified": false,
  "tlsUnverifiedHosts": ["admin.stand.invalid:9443"],
  "tlsUnknownHosts": []
}
```

- **`tlsUnverifiedHosts`** — hosts this run actually sent a request to while verification was
  off, `host` or `host:port` (a default port is dropped; credentials in a URL never reach the
  artifact). The host is taken **per request**, not from `base_url`: `base_url` says what a
  client was pointed at, a redirect leaves it behind, and `ApiClient` — the road the system
  under test travels — passes no `base_url` at all. A client built unverified and never used
  contributes nothing, because nothing was accepted.
- **`tlsUnknownHosts`** — hosts whose TLS partest did not decide and cannot read: today that is
  `ApiClient(domain, client=hx)`, which sets `self.verify = None` because the injected client
  settled `verify=` out of sight. That case used to be reported as a verified run. It is *not*
  the same claim as the first list and is kept apart from it: "not ours to check" is not
  "unchecked".

Both lists are sorted, deduplicated and unioned across xdist workers, and both are present even
when empty — so "nothing was accepted unverified" stays distinguishable from "an artifact
written by an older partest". Neither changes the type or the meaning of `tlsVerified`: adding a
key to `meta` is compatible for `partest-atlas`, `partest-load` and the map, changing the type
of one is not. The remaining option once considered here — a strict mode that fails the run
outright — is still untaken.
