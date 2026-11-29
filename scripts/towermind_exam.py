"""Stage the fixed TowerMind RGB exam and launch Harbor on the selected instances."""
import fnmatch
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


LEVELS = (4, 5, 7, 6, 8)
SEEDS = (101, 203, 307, 409, 503)
FREEZE = """
import json, sys
sys.path[:0] = ['game_first_exam/runtime', 'game_first_exam/benchmarks/towermind']
import instance_schema
from config_schema import register_instance_schema
from adapter import Adapter
register_instance_schema(instance_schema)
game = Adapter(json.loads(sys.argv[1]))
try:
    print('FINGERPRINT', game.fingerprint())
finally:
    game.close()
"""


def stage(root, target, config):
    game = root / "game_first_exam"
    benchmark = game / "benchmarks/towermind"
    shutil.copytree(game / "task_templates/towermind", target)
    for name in ("grade.py", "config_schema.py", "reducers.py"):
        shutil.copy2(game / "runtime" / name, target / "tests")
    for name in ("instance_schema.py", "metric_rules.py"):
        shutil.copy2(benchmark / name, target / "tests")
    for directory in ("environment/sim", "tests"):
        (target / directory / "instance.json").write_text(json.dumps(config, indent=2))


def launch(root, families, include, exclude, limit, listing, args, harbor):
    tasks = []
    for level in LEVELS:
        family = f"level-{level}"
        for seed in SEEDS:
            name = f"towermind-{family}-s{seed}-standard"
            if families and family not in families:
                continue
            if include and not any(fnmatch.fnmatchcase(name, p) for p in include):
                continue
            if not any(fnmatch.fnmatchcase(name, p) for p in exclude):
                tasks.append((name, family, level, seed))
    tasks = tasks[:limit]
    if not tasks:
        print("No matching TowerMind exam instance")
        return 2
    if listing:
        print("\n".join(name for name, *_ in tasks))
        return 0
    prepared = root / "jobs/prepared"
    prepared.mkdir(parents=True, exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix="towermind-", dir=prepared))
    tests = root / "game_first_exam/tests"
    base = json.loads((tests / "fixtures/towermind-instance.json").read_text())
    try:
        for stage_name, image in (("sim", "game-tests:towermind"), ("client", "game-tests:towermind-client")):
            subprocess.run(["docker", "build", "--target", stage_name, "-t", image,
                            "-f", str(tests / "envs/towermind.Dockerfile"), str(root)], check=True)
        for name, family, level, seed in tasks:
            config = dict(base, family=family, env_id=f"TowerMind-Level-{level}", level_id=level, seed=seed)
            result = subprocess.run(["docker", "run", "--rm", "--init", "--network", "none",
                                     "game-tests:towermind", "xvfb-run", "-a", "-s", "-screen 0 1400x900x24",
                                     "python", "-c", FREEZE, json.dumps(config)],
                                    stdout=subprocess.PIPE, text=True, check=True)
            digest, = re.findall(r"^FINGERPRINT ([0-9a-f]{64})$", result.stdout, re.MULTILINE)
            config["initial_state_sha256"] = digest
            stage(root, dest / name, config)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"TowerMind preparation failed: {exc}")
        return 2
    job = dest / "exam.json"
    job.write_text(json.dumps({"tasks": [{"path": str(dest / name)} for name, *_ in tasks]}))
    return harbor(["run", "-c", str(job), *args])
