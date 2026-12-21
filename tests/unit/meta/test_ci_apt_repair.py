"""scripts/ci_apt_repair.sh: clear what a killed apt-get leaves behind before the next try.

Seen on CI (PR #66): try 1 hung and was killed at 100 s, but the root-owned ``apt-get`` that
``sudo`` had started kept running and held the dpkg lock, so tries 2 and 3 failed at once with
"Could not get lock". ``timeout`` run by a normal user cannot kill a root process. The repair
script kills such leftovers by name, waits until they are gone, then repairs dpkg.

These tests use a copy of ``sleep`` under an invented process name, so no real apt process of
the machine is ever touched, and they run the repair without sudo.
"""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

from tests.unit.meta.conftest import ROOT

REPAIR = ROOT / "scripts" / "ci_apt_repair.sh"
HELPER = ROOT / "scripts" / "ci_retry.sh"


def _fake_apt(tmp_path: Path, name: str) -> Path:
    """An executable that behaves like ``sleep`` but shows up under the given process name."""
    link = tmp_path / name
    link.symlink_to("/usr/bin/sleep")
    return link


def _is_running(name: str) -> bool:
    return subprocess.run(["pgrep", "-x", name], capture_output=True, check=False).returncode == 0  # noqa: S603, S607


def _env(tmp_path: Path, name: str, **extra: str) -> dict[str, str]:
    """Environment of the repair script: no sudo, our fake process name, a harmless dpkg step."""
    return {
        "PATH": "/usr/bin:/bin",
        "CI_REPAIR_SUDO": "",
        "CI_REPAIR_PROCESSES": name,
        "CI_REPAIR_DPKG": f'echo repaired >> "{tmp_path}/dpkg_log"',
        "CI_REPAIR_WAIT": "5",
        **extra,
    }


def _start_orphan(tmp_path: Path, name: str) -> subprocess.Popen[bytes]:
    """A long-running process in its own session, like the root apt-get that outlived timeout."""
    return subprocess.Popen(  # noqa: S603
        [str(_fake_apt(tmp_path, name)), "60"], start_new_session=True
    )


def _wait_until_running(name: str) -> None:
    for _ in range(50):
        if _is_running(name):
            return
        time.sleep(0.05)
    raise AssertionError(f"{name} did not start")


def test_the_repair_kills_a_leftover_process_and_waits_until_it_is_gone(tmp_path: Path) -> None:
    """After the script ends no process of that name is left."""
    name = f"orph{os.getpid() % 100000}"
    orphan = _start_orphan(tmp_path, name)
    try:
        _wait_until_running(name)
        result = subprocess.run(  # noqa: S603
            ["bash", str(REPAIR)],  # noqa: S607
            env=_env(tmp_path, name),
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        orphan.wait(timeout=5)  # reap the killed child so it is not a zombie
        assert result.returncode == 0
        assert not _is_running(name)
    finally:
        orphan.kill()


def test_the_repair_then_runs_the_dpkg_repair(tmp_path: Path) -> None:
    """dpkg --configure -a (here a stand-in) runs after the leftovers are gone."""
    name = f"orpt{os.getpid() % 100000}"
    result = subprocess.run(  # noqa: S603
        ["bash", str(REPAIR)],  # noqa: S607
        env=_env(tmp_path, name),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert result.returncode == 0
    assert (tmp_path / "dpkg_log").read_text().strip() == "repaired"


def test_the_default_dpkg_repair_is_dpkg_configure_a() -> None:
    """Without overrides the script runs ``dpkg --configure -a`` through sudo -n."""
    text = REPAIR.read_text(encoding="utf-8")
    assert "dpkg --configure -a" in text
    assert "sudo -n" in text


def test_a_failing_dpkg_repair_does_not_fail_the_script(tmp_path: Path) -> None:
    """The repair is best effort: the retry must still run."""
    name = f"orpf{os.getpid() % 100000}"
    result = subprocess.run(  # noqa: S603
        ["bash", str(REPAIR)],  # noqa: S607
        env=_env(tmp_path, name, CI_REPAIR_DPKG="exit 3"),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert result.returncode == 0


def test_the_script_never_names_anything_but_the_given_processes(tmp_path: Path) -> None:
    """A bystander with another name survives (only apt-get, apt and dpkg by default)."""
    victim = f"orpv{os.getpid() % 100000}"
    bystander = f"orpb{os.getpid() % 100000}"
    victim_proc = _start_orphan(tmp_path, victim)
    bystander_proc = _start_orphan(tmp_path, bystander)
    try:
        _wait_until_running(victim)
        _wait_until_running(bystander)
        subprocess.run(  # noqa: S603
            ["bash", str(REPAIR)],  # noqa: S607
            env=_env(tmp_path, victim),
            capture_output=True,
            check=False,
            timeout=30,
        )
        victim_proc.wait(timeout=5)
        assert not _is_running(victim)
        assert _is_running(bystander)
    finally:
        victim_proc.kill()
        bystander_proc.kill()


def test_the_retry_clears_an_orphan_that_outlived_the_timeout_before_the_next_try(
    tmp_path: Path,
) -> None:
    """The CI failure end to end.

    Try 1 starts a child in its own session (like the root apt-get under sudo) and then hangs; the
    helper's time limit kills the try but not the child. The repair hook must remove the child, so
    that try 2 finds nothing holding the lock and succeeds.
    """
    name = f"orph{(os.getpid() + 7) % 100000}"
    fake = _fake_apt(tmp_path, name)
    counter = tmp_path / "calls"
    script = tmp_path / "try.sh"
    script.write_text(
        f'n=$(cat "{counter}" 2>/dev/null || echo 0); n=$((n+1)); echo $n > "{counter}"\n'
        'if [ "$n" -eq 1 ]; then\n'
        f'  setsid "{fake}" 60 >/dev/null 2>&1 &\n'
        "  sleep 30\n"  # hangs: the helper's limit kills this shell, not the child
        "fi\n"
        # try 2 and later: succeed only when nothing named like the orphan is left
        f'if pgrep -x "{name}" >/dev/null; then echo "lock still held"; exit 100; fi\n'
        "exit 0\n"
    )
    env = _env(
        tmp_path,
        name,
        CI_RETRY_TRIES="3",
        CI_RETRY_DELAY="0",
        CI_RETRY_BEFORE=f"bash {REPAIR}",
    )
    try:
        result = subprocess.run(  # noqa: S603
            ["bash", str(HELPER), "1", "bash", str(script)],  # noqa: S607
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        assert int(counter.read_text()) == 2  # try 2 worked at once, no third try
        assert not _is_running(name)
    finally:
        subprocess.run(["pkill", "-KILL", "-x", name], check=False)  # noqa: S603, S607
