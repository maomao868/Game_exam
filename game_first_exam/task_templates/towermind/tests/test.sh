#!/bin/bash
set -euo pipefail
# Harbor 0.23.0 mounts this output directory into the agent too.
find /logs/verifier -mindepth 1 -maxdepth 1 -exec rm -rf -- {} +
python /tests/grade.py 2>/logs/verifier/grade-error.log
python /tests/exam_metrics.py
