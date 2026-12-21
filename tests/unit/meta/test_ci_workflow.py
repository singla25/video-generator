"""Static checks of the CI workflow file: speed choices that must not silently disappear."""

from __future__ import annotations

import re

from tests.unit.meta.conftest import ROOT

WORKFLOW = ROOT / ".github" / "workflows" / "ci.yml"


def _text() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def _job_block(name: str) -> str:
    """The text of one top-level job (from its ``  name:`` line to the next job)."""
    match = re.search(rf"^  {name}:\n(.*?)(?=^  [a-z0-9_-]+:\n|\Z)", _text(), re.M | re.S)
    assert match, f"job {name} not found"
    return match.group(1)


def test_e2e_job_runs_in_parallel_with_the_other_jobs() -> None:
    """The end-to-end job only needs its own services, so it must not wait for the others."""
    assert not re.search(r"^    needs:", _job_block("e2e"), re.M)


def test_pytest_prints_the_slowest_tests() -> None:
    """``--durations`` keeps the slowest tests visible in every CI log."""
    assert re.search(r"pytest .*--durations=\d+", _job_block("python"))


def test_pytest_still_runs_in_parallel() -> None:
    """The xdist setting (PR #41) stays."""
    assert "-n auto" in _job_block("python")


def test_superseded_runs_are_cancelled() -> None:
    """A new push cancels the older run of the same branch."""
    assert re.search(r"^concurrency:\n(?:  .*\n)*?  cancel-in-progress: true", _text(), re.M)


def test_e2e_job_caches_the_dashboard_dependencies() -> None:
    """node_modules is restored by key (the lock file hash); ``npm ci`` runs only on a miss."""
    block = _job_block("e2e")
    assert re.search(
        r"uses: actions/cache@v\d+[\d.]*\n(?:.*\n)*?\s+path: frontend/node_modules", block
    )
    assert "hashFiles('frontend/package-lock.json')" in block
    assert re.search(
        r"if: steps\.node-modules\.outputs\.cache-hit != 'true'\n"
        r"\s+working-directory: frontend\n\s+run: npm ci",
        block,
    )


def test_e2e_job_caches_the_playwright_browser() -> None:
    """The browser download is cached; system libraries are still installed on every run."""
    block = _job_block("e2e")
    assert "path: ~/.cache/ms-playwright" in block
    assert re.search(
        r"if: steps\.playwright-browser\.outputs\.cache-hit != 'true'\n(?:.*\n)*?"
        r"\s+run: .*npx playwright install --with-deps chromium",  # may be wrapped by ci_retry.sh
        block,
    )
    assert re.search(
        r"if: steps\.playwright-browser\.outputs\.cache-hit == 'true'\n(?:.*\n)*?"
        r"\s+run: .*npx playwright install-deps chromium",
        block,
    )


def test_cache_keys_include_the_operating_system() -> None:
    """A cache made on one runner image is not reused on another."""
    assert _job_block("e2e").count("key: ${{ runner.os }}-") >= 2
