#!/bin/sh
# One watchdog pass for the 5 Kangaroo solvers (see watchdog.py / WATCHDOG.md)
cd "$(dirname "$0")" || exit 1
exec .venv/bin/python watchdog.py "$@"
