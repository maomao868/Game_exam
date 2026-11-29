"""Report terminal returns and action validity alongside the common verified evidence."""
import json
from pathlib import Path

output = Path("/logs/verifier")
metrics = json.loads((output / "metrics.json").read_text())
rewards = json.loads((output / "reward.json").read_text())
complete = metrics["reason"] == "native_terminated"
rewards["native_episode_completed"] = int(complete)
if complete:
    rewards["native_return"] = metrics["native_metrics"]["native_return"]
else:
    rewards.pop("primary_score", None)
    rewards.pop("return", None)
native = metrics["native_metrics"]
if native["native_counted_actions"]:
    rewards["valid_action_rate"] = 1 - native["native_invalid_actions"] / native["native_counted_actions"]
(output / "reward.json").write_text(json.dumps(rewards, allow_nan=False))
