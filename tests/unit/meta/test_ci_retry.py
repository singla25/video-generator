"""The CI retry helper (scripts/ci_retry.sh) and its use around every apt-based CI step.

Background: the "Install system packages" step hung for 11 to 25 minutes on four runs in one
batch (runner or mirror trouble). Each try now has its own time limit and a failed try is repeated.
"""

from __future__ import annotations

import re
import subprocess
import time
from pathlib import Path

from tests.unit.meta.conftest import ROOT

HELPER = ROOT / "scripts" / "ci_retry.sh"
WORKFLOW = ROOT / ".github" / "workflows" / "ci.yml"


def _run(
    tmp_path: Path,
    seconds: int,
    command: list[str],
    tries: int = 3,
    before: str | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run the helper with no waiting between tries."""
    env = {"PATH": "/usr/bin:/bin", "CI_RETRY_TRIES": str(tries), "CI_RETRY_DELAY": "0"}
    if before is not None:
        env["CI_RETRY_BEFORE"] = before
    return subprocess.run(  # noqa: S603 - fixed argument list, no shell
        ["bash", str(HELPER), str(seconds), *command],  # noqa: S607
        capture_output=True,
        text=True,
        check=False,
        cwd=tmp_path,
        env=env,
        timeout=60,
    )


def _flaky(tmp_path: Path, fail_times: int) -> list[str]:
    """A command that fails ``fail_times`` times, then succeeds; it counts its calls in a file."""
    script = tmp_path / "flaky.sh"
    counter = tmp_path / "calls"
    script.write_text(
        f'n=$(cat "{counter}" 2>/dev/null || echo 0); n=$((n+1)); echo $n > "{counter}"\n'
        f'[ "$n" -gt {fail_times} ]\n'
    )
    return ["bash", str(script)]


def _calls(tmp_path: Path) -> int:
    return int((tmp_path / "calls").read_text())


def test_a_command_that_works_runs_once(tmp_path: Path) -> None:
    """No retry when the first try succeeds."""
    result = _run(tmp_path, 10, _flaky(tmp_path, fail_times=0))
    assert result.returncode == 0
    assert _calls(tmp_path) == 1


def test_a_failing_command_is_tried_again_until_it_works(tmp_path: Path) -> None:
    """Two failures then success: three tries, exit code 0."""
    result = _run(tmp_path, 10, _flaky(tmp_path, fail_times=2))
    assert result.returncode == 0
    assert _calls(tmp_path) == 3


def test_a_command_that_always_fails_stops_after_three_tries(tmp_path: Path) -> None:
    """No endless loop: three tries, then the failure is reported."""
    result = _run(tmp_path, 10, _flaky(tmp_path, fail_times=99))
    assert result.returncode != 0
    assert _calls(tmp_path) == 3


def test_a_hanging_try_is_stopped_and_the_next_try_runs(tmp_path: Path) -> None:
    """The first try sleeps far longer than its limit; it is killed and try two succeeds."""
    counter = tmp_path / "calls"
    script = tmp_path / "hang_once.sh"
    script.write_text(
        f'n=$(cat "{counter}" 2>/dev/null || echo 0); n=$((n+1)); echo $n > "{counter}"\n'
        '[ "$n" -eq 1 ] && sleep 30\n'
        "exit 0\n"
    )
    started = time.monotonic()
    result = _run(tmp_path, 1, ["bash", str(script)])
    assert result.returncode == 0
    assert _calls(tmp_path) == 2
    assert time.monotonic() - started < 15  # nowhere near the 30 s sleep


def test_the_exit_code_of_the_last_try_is_kept(tmp_path: Path) -> None:
    """A command that exits with 7 every time makes the helper exit non-zero."""
    result = _run(tmp_path, 10, ["bash", "-c", "exit 7"])
    assert result.returncode != 0


def test_the_tries_and_the_failure_are_visible_in_the_log(tmp_path: Path) -> None:
    """The CI log says which try failed, without printing the environment."""
    result = _run(tmp_path, 10, _flaky(tmp_path, fail_times=1))
    assert "try 1 of 3" in result.stdout + result.stderr
    assert "try 2 of 3" in result.stdout + result.stderr


def test_a_missing_time_limit_is_a_usage_error(tmp_path: Path) -> None:
    """The first argument must be a number of seconds."""
    result = _run(tmp_path, 10, [])
    assert result.returncode != 0
    result = subprocess.run(  # noqa: S603 - fixed argument list, no shell
        ["bash", str(HELPER), "abc", "true"],  # noqa: S607
        capture_output=True,
        text=True,
        check=False,
        timeout=20,
    )
    assert result.returncode != 0


def _steps(job: str) -> list[str]:
    """The ``- name:`` blocks of one job, as text."""
    text = WORKFLOW.read_text(encoding="utf-8")
    match = re.search(rf"^  {job}:\n(.*?)(?=^  [a-z0-9_-]+:\n|\Z)", text, re.M | re.S)
    assert match, job
    body = re.sub(r"(?m)^\s*#.*\n", "", match.group(1))  # comments belong to no step
    return re.split(r"(?m)^      - name: ", body)[1:]


def test_every_apt_step_is_limited_and_retried() -> None:
    """Each step that calls apt (directly or through Playwright --with-deps) uses the helper."""
    found = 0
    for job in ("python", "e2e"):
        for step in _steps(job):
            if "apt-get" in step or "playwright install" in step:
                found += 1
                assert re.search(r"timeout-minutes: \d+", step), step.splitlines()[0]
                assert "scripts/ci_retry.sh" in step, step.splitlines()[0]
                assert not re.search(r"^\s+(sudo )?apt-get", step, re.M), step.splitlines()[0]
    assert found >= 3  # python apt, e2e apt, e2e playwright


def test_the_before_hook_runs_before_each_retry_but_not_before_the_first_try(
    tmp_path: Path,
) -> None:
    """A repair command (dpkg --configure -a for apt) runs between failed tries only."""
    hook_log = tmp_path / "hook_calls"
    hook = f'echo x >> "{hook_log}"'
    result = _run(tmp_path, 10, _flaky(tmp_path, fail_times=2), before=hook)
    assert result.returncode == 0
    assert _calls(tmp_path) == 3
    assert len(hook_log.read_text().split()) == 2  # before try 2 and before try 3


def test_the_before_hook_does_not_run_when_the_first_try_works(tmp_path: Path) -> None:
    """No repair work when nothing failed."""
    hook_log = tmp_path / "hook_calls"
    result = _run(tmp_path, 10, _flaky(tmp_path, fail_times=0), before=f'echo x >> "{hook_log}"')
    assert result.returncode == 0
    assert not hook_log.exists()


def test_a_failing_before_hook_does_not_stop_the_retries(tmp_path: Path) -> None:
    """The repair is best effort: its failure is ignored and the next try still runs."""
    result = _run(tmp_path, 10, _flaky(tmp_path, fail_times=1), before="exit 9")
    assert result.returncode == 0
    assert _calls(tmp_path) == 2


def test_the_apt_steps_repair_apt_before_a_retry() -> None:
    """Every apt call passes the repair script as the before-hook (kills orphans, dpkg repair)."""
    text = WORKFLOW.read_text(encoding="utf-8")
    apt_calls = re.findall(r"^\s+(.*scripts/ci_retry\.sh .*)$", text, re.M)
    assert len(apt_calls) >= 5, apt_calls  # 2 x (update + install) + playwright
    for call in apt_calls:
        assert re.search(r"CI_RETRY_BEFORE=(\.\./)?scripts/ci_apt_repair\.sh ", call), call


def test_our_own_apt_calls_wait_for_the_dpkg_lock_and_run_the_timeout_as_root() -> None:
    """apt waits up to 60 s for the lock; the time limit runs as root so it can kill apt."""
    text = WORKFLOW.read_text(encoding="utf-8")
    ours = [
        c for c in re.findall(r"^\s+(.*scripts/ci_retry\.sh .*)$", text, re.M) if "apt-get" in c
    ]
    assert len(ours) >= 4, ours  # update and install, in two jobs
    for call in ours:
        assert "-o DPkg::Lock::Timeout=60" in call, call
        assert re.search(r"sudo -n timeout --kill-after=\d+ \d+ apt-get", call), call


REPAIR_SECONDS_PER_RETRY = 40  # wait up to 20 s for apt to vanish, dpkg --configure up to 20 s


def test_the_repair_budget_used_by_the_step_limit_matches_the_script() -> None:
    """The 40 s per retry assumed below is what the repair script can really take."""
    script = (ROOT / "scripts" / "ci_apt_repair.sh").read_text(encoding="utf-8")
    wait = int(re.search(r"CI_REPAIR_WAIT:-(\d+)", script).group(1))  # type: ignore[union-attr]
    dpkg = int(re.search(r"CI_REPAIR_DPKG_LIMIT:-(\d+)", script).group(1))  # type: ignore[union-attr]
    assert wait + dpkg <= REPAIR_SECONDS_PER_RETRY


def _worst_case_seconds(step: str, tries: int = 3, delay: int = 5) -> int:
    """The longest a step can take: every try hits its limit, plus waits and repairs between."""
    limits = [int(m) for m in re.findall(r"scripts/ci_retry\.sh (\d+) ", step)]
    between = tries - 1
    return sum(limit * tries + (delay + REPAIR_SECONDS_PER_RETRY) * between for limit in limits)


def test_the_step_limit_covers_all_retries_of_all_its_calls() -> None:
    """timeout-minutes must not cut the retries short: it is larger than the worst case."""
    checked = 0
    for job in ("python", "e2e"):
        for step in _steps(job):
            if "scripts/ci_retry.sh" not in step:
                continue
            checked += 1
            limit = int(re.search(r"timeout-minutes: (\d+)", step).group(1)) * 60  # type: ignore[union-attr]
            assert _worst_case_seconds(step) <= limit, step.splitlines()[0]
    assert checked >= 3
