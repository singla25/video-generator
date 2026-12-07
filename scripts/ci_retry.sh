#!/usr/bin/env bash
# Run a command with a time limit per try and up to 3 tries (CI helper, no secrets involved).
#
#   scripts/ci_retry.sh <seconds-per-try> <command> [args...]
#
# Why: apt-get steps hung for 11 to 25 minutes on CI runners. A hung try is killed after its
# limit and tried again; a command that keeps failing still fails the job (exit code of the last
# try), so real errors are not hidden. CI_RETRY_TRIES (default 3) and CI_RETRY_DELAY (default 5
# seconds between tries) can be changed, mainly for tests.
#
# CI_RETRY_BEFORE (optional) is a shell command run before each retry (never before the first
# try), for repair work: a killed apt-get can leave dpkg half configured, so the apt steps pass
# "dpkg --configure -a". Its failure is ignored.
set -u

limit="${1:-}"
if ! [[ "$limit" =~ ^[0-9]+$ ]] || [ "$#" -lt 2 ]; then
  echo "usage: ci_retry.sh <seconds-per-try> <command> [args...]" >&2
  exit 2
fi
shift

tries="${CI_RETRY_TRIES:-3}"
delay="${CI_RETRY_DELAY:-5}"
status=1
for attempt in $(seq 1 "$tries"); do
  echo "ci_retry: try ${attempt} of ${tries} (limit ${limit}s): $1"
  timeout --kill-after=5 "$limit" "$@"
  status=$?
  if [ "$status" -eq 0 ]; then
    exit 0
  fi
  echo "ci_retry: try ${attempt} of ${tries} failed with exit code ${status}" >&2
  if [ "$attempt" -lt "$tries" ]; then
    sleep "$delay"
    if [ -n "${CI_RETRY_BEFORE:-}" ]; then
      echo "ci_retry: repair before the next try"
      bash -c "$CI_RETRY_BEFORE" || echo "ci_retry: repair command failed (ignored)" >&2
    fi
  fi
done
exit "$status"
