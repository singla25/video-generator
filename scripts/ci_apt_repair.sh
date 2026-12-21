#!/usr/bin/env bash
# Clear what a killed apt-get leaves behind, before the next try (used as CI_RETRY_BEFORE).
#
# Why: on CI, try 1 of an apt step hung and was killed by `timeout`, but the root-owned apt-get
# that sudo had started kept running and held the dpkg lock, so every later try failed with
# "Could not get lock". A normal user's `timeout` cannot kill a root process, so this script
# kills the leftovers by name (with sudo), waits until they are gone, then runs
# `dpkg --configure -a` (a killed install can leave dpkg half configured).
#
# Best effort: it always exits 0, so the retry still runs. Settings (mainly for tests):
#   CI_REPAIR_SUDO         prefix for privileged calls (default "sudo -n"; empty = none)
#   CI_REPAIR_PROCESSES    process names to kill (default "apt-get apt dpkg")
#   CI_REPAIR_WAIT         seconds to wait for them to vanish (default 20)
#   CI_REPAIR_DPKG         the dpkg repair command (default "sudo -n dpkg --configure -a")
#   CI_REPAIR_DPKG_LIMIT   seconds the dpkg repair may take (default 20)
# The two limits add up to at most 40 s per retry; the step limits in ci.yml count with that.
set -u

privileged="${CI_REPAIR_SUDO-sudo -n}"
processes="${CI_REPAIR_PROCESSES:-apt-get apt dpkg}"
wait_seconds="${CI_REPAIR_WAIT:-20}"
repair="${CI_REPAIR_DPKG-sudo -n dpkg --configure -a}"
repair_limit="${CI_REPAIR_DPKG_LIMIT:-20}"

echo "ci_apt_repair: clearing leftover apt processes"
for name in $processes; do
  # shellcheck disable=SC2086  # the prefix is deliberately split into words
  $privileged pkill -KILL -x "$name" 2>/dev/null || true
done

# Killing releases the dpkg lock; wait until nothing with those names is left.
deadline=$((SECONDS + wait_seconds))
while [ "$SECONDS" -lt "$deadline" ]; do
  busy=0
  for name in $processes; do
    if pgrep -x "$name" >/dev/null 2>&1; then
      busy=1
    fi
  done
  if [ "$busy" -eq 0 ]; then
    break
  fi
  sleep 1
done

echo "ci_apt_repair: repairing dpkg"
timeout "$repair_limit" bash -c "$repair" || echo "ci_apt_repair: dpkg repair did not finish (ignored)" >&2
exit 0
