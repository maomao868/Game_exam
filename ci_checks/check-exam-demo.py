"""Check that one credential-free exam trial produced the expected native outcome."""
import json
import math
import sys
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check(exam, job):
    trial_result, = job.glob("*/result.json")
    trial = trial_result.parent
    result = read(trial_result)
    assert result["exception_info"] is None, result["exception_info"]
    scores = read(trial / "verifier/reward.json")
    assert result["verifier_result"]["rewards"] == scores
    artifacts = trial / "artifacts"
    if exam == "factorio":
        episode = read(artifacts / "evidence/episode.json")
        assert episode["task"] == "iron_ore_throughput" and episode["sealed"] and episode["fault"] is None
        assert episode["steps"][-1]["terminated"] and all(not step["error_occurred"] for step in episode["steps"])
        assert scores["iron_ore_goal_reached"] == 1 and math.isfinite(scores["fle_inspect_score"])
    elif exam == "towermind":
        final = read(artifacts / "data/final.json")
        assert (final["env_id"], final["seed"]) == ("TowerMind-Level-4", 101)
        assert final["result_valid"] and final["finalized"] and final["reason"] == "native_terminated"
        assert final["steps"] > 0 and scores["native_episode_completed"] == 1
        assert scores["native_return"] == final["return"] and math.isfinite(final["return"])
        for name in ("start.png", "end.png"):
            frame, = artifacts.rglob(name)
            assert frame.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    elif exam == "collab-overcooked":
        trace, = (artifacts / "evidence/raw").rglob("experiment_*.json")
        assert read(trace)["total_order_finished"] == ["boiled_egg"]
        assert scores == {"SR": 1, "PC": 1, "IC": 1, "RC": 1}
    else:
        raise ValueError(f"Unknown exam {exam}")
    print(f"{exam}: {scores}")


if __name__ == "__main__":
    check(sys.argv[1], Path(sys.argv[2]))
