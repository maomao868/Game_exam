#!/bin/sh
# Run the reference factory through the same public REPL that the coding agent uses.
set -eu
python /opt/fle_client.py step 1 - <<'PY' > /tmp/mining-result.json
ore = nearest(Resource.IronOre)
move_to(ore)
patch = get_resource_patch(Resource.IronOre, ore).bounding_box
center = Position(x=(patch.left_top.x + patch.right_bottom.x) / 2,
                  y=(patch.left_top.y + patch.right_bottom.y) / 2)
PY
python /opt/fle_client.py step 2 - <<'PY' > /tmp/mining-result.json
drills = []
for dx, dy in [(0, 0), (4, 0), (-4, 0), (0, 4), (0, -4), (4, 4), (-4, -4)]:
    pos = Position(x=center.x + dx, y=center.y + dy)
    try:
        move_to(pos)
        drill = place_entity(Prototype.BurnerMiningDrill, position=pos, exact=False)
        place_entity(Prototype.WoodenChest, position=drill.drop_position)
    except Exception as error:
        print(error)
        continue
    drills.append(drill)
    if len(drills) == 2:
        break
assert drills, "No drill with an output chest could be placed"
PY
python /opt/fle_client.py step 3 - <<'PY' > /tmp/mining-result.json
for drill in drills:
    insert_item(Prototype.Coal, drill, quantity=30)
print(f"Fueled {len(drills)} mining drills")
PY
python - <<'PY'
import json
from pathlib import Path

result = json.loads(Path("/tmp/mining-result.json").read_text())
print(result.get("result"), flush=True)
if result["error_occurred"] or not result["terminated"]:
    raise SystemExit("Reference factory did not meet the native iron ore quota")
PY
