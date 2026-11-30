"""Run the pinned native FLE task with a Harbor agent."""
from pathlib import Path
import fnmatch
import json
import shutil
import tempfile
import subprocess
import sys
import tomllib


def launch(root, include, exclude, limit, listing, args, harbor, exam=False):
    task = root / "game_first_exam/benchmarks/factorio/iron_plate_throughput"
    names = [task.name]
    if exam:
        names = [f"{item}_throughput" for item in
                 ("iron_ore", "iron_plate", "iron_gear_wheel", "electronic_circuit")]
    names = [name for name in names
             if (not include or any(fnmatch.fnmatchcase(name, p) for p in include))
             and not any(fnmatch.fnmatchcase(name, p) for p in exclude)][:limit]
    if not names:
        print("No matching Factorio task", file=sys.stderr)
        return 2
    if listing:
        print("\n".join(names))
        return 0
    spec = tomllib.loads((task / "task.toml").read_text(encoding="utf-8"))["metadata"]
    revision = spec["source_commit"]
    image = f"game-exam-fle:{revision}"
    upstream_image = f"game-exam-fle-upstream:{revision}"
    # Build the authors' Dockerfile against the exact matching remote tree.
    # Only the local image store is shared between trials.
    try:
        subprocess.run(["docker", "build", "-t", upstream_image, "-f", "fle/eval/inspect/sandbox/Dockerfile",
                        f'{spec["source"]}#{revision}'], check=True)
        subprocess.run(["docker", "build", "--build-arg", f"UPSTREAM_IMAGE={upstream_image}",
                        "-t", image, str(task.parent / "runtime")], check=True)
    except FileNotFoundError:
        print("Factorio requires Docker with Linux containers and Compose v2.", file=sys.stderr)
        return 2
    except subprocess.CalledProcessError as exc:
        return exc.returncode
    if not exam:
        return harbor(["run", "-p", str(task), *args])
    prepared = root / "jobs/prepared"
    prepared.mkdir(parents=True, exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix="factorio-", dir=prepared))
    for name in names:
        prepare_task(task, dest / name, name)
    config = dest / "exam.json"
    config.write_text(json.dumps({"tasks": [{"path": str(dest / n)} for n in names],
                                  "n_attempts": 3}))
    return harbor(["run", "-c", str(config), *args])


def prepare_task(template, target, name):
    shutil.copytree(template, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    if name == "iron_ore_throughput":
        shutil.copy2(template.parent / "reference/iron_ore.sh", target / "solution/solve.sh")
    item = name.removesuffix("_throughput")
    singular = item.replace("_", " ")
    plural = singular if item == "iron_ore" else singular + "s"
    for rel in ("task.toml", "environment/docker-compose.yaml", "environment/adapter.py",
                "instruction.md", "tests/grade.py"):
        path = target / rel
        source = path.read_text(encoding="utf-8")
        source = source.replace("iron_plate_throughput", name).replace("iron_plate_goal_reached", item + "_goal_reached")
        source = source.replace("iron plates", plural).replace("iron plate", singular)
        path.write_text(source, encoding="utf-8", newline="\n")
