#!/bin/sh
# Launch / inspect all 5 kangaroo targets (#140 #145 #150 #155 #160)
#   ./run_all5.sh           -> status
#   ./run_all5.sh start     -> launch all 5 (resumes from checkpoints)
#   ./run_all5.sh stop
exec .venv/bin/python runner.py "${1:-status}"
