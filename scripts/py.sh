#!/usr/bin/env bash
# Runs a Roblox Dev Kit script with the first working Python 3.8+ (python3, python or py -3).
# On Windows, `python3` is often a Store alias that does nothing, so each candidate is tested.
# If no Python is found the hook stays silent (exit 0) instead of blocking your edits.
for py in python3 python "py -3"; do
  if $py -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >/dev/null 2>&1; then
    exec $py "$@"
  fi
done
echo "roblox-devkit: Python 3.8+ not found; scripts skipped" >&2
exit 0
