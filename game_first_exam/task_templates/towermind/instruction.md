# Defend the base in TowerMind

Play the full episode and minimize enemies reaching the base. Each leak costs one point. A completed level ends naturally with the base alive. The time budget is 600 seconds. You cannot reset.

Use Python from /app. View the 512 by 512 player image and issue one native decision at a time:

```python
import base64
from pathlib import Path
from game_client import GameClient
client = GameClient(url="http://sim:8000", startup_timeout=120)
obs = client.observe()
Path("/tmp/frame.png").write_bytes(base64.b64decode(obs["observation"]["image_png_base64"]))
# Example of the command format, with both coordinates in [-3, 3].
obs = client.step("0 0 0", expected_step=obs["step"])
```

Use the returned image and step number for the next decision. The origin is the map center. The third number selects the action. Types 0, 1 and 2 build an archer, magician or knight tower. Type 3 upgrades a tower and 4 sells it. Type 5 moves a knight assembly point. Type 6 waits. Type 7 sends knight reinforcements. Type 8 moves the hero, 9 activates the hero skill, 10 increases hero health capacity, and 11 displays tower range. Stop when the response reports done.
