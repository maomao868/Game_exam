#!/bin/sh
# No-action reference policy for measuring the unattended base.
set -eu
cd /app
python - <<'PY'
from game_client import GameClient

client = GameClient(url="http://sim:8000", startup_timeout=120)
obs = client.observe()
while not obs["done"]:
    obs = client.step("0 0 6", expected_step=obs["step"])
PY
