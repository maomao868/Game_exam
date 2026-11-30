#!/bin/sh
# No-action reference policy for measuring the unattended base.
set -eu
cd /app
python - <<'PY'
import base64
from pathlib import Path

from game_client import GameClient

client = GameClient(url="http://sim:8000", startup_timeout=120)
obs = client.observe()
out = Path("/logs/artifacts")
out.mkdir(parents=True, exist_ok=True)
(out / "start.png").write_bytes(base64.b64decode(obs["observation"]["image_png_base64"]))
while not obs["done"]:
    obs = client.step("0 0 6", expected_step=obs["step"])
(out / "end.png").write_bytes(base64.b64decode(obs["observation"]["image_png_base64"]))
PY
