"""Encode a labelled schematic from the Factorio iron-ore demo's observed positions."""
import json
import math
from pathlib import Path
import sys

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

VISUALS = {"burner-mining-drill": ("Mining drill", "#8bd5f2"),
           "wooden-chest": ("Output chest", "#f3bc7b"),
           "player": ("Player", "#bcf17c")}


def render(frames, steps, destination):
    if len(steps) < 2 or [frame["step"] for frame in frames] != list(range(len(steps) + 1)):
        raise ValueError("expected one Factorio map observation before and after each command")
    if not any(frame["entities"] for frame in frames):
        raise ValueError("native Factorio observations did not include any recorded machines")

    players = [frame["player"] for frame in frames]
    machines = [entity["position"] for frame in frames for entity in frame["entities"]]
    positions = players + machines
    west, east = min(p["x"] for p in positions) - 3, max(p["x"] for p in positions) + 3
    north, south = min(p["y"] for p in positions) - 3, max(p["y"] for p in positions) + 3
    scale = min(21, 690 / (east - west), 295 / (south - north))

    def pixel(x, y):
        return 384 + (x - (west + east) / 2) * scale, 244 + (y - (north + south) / 2) * scale

    title = ImageFont.load_default(size=24)
    text = ImageFont.load_default(size=15)
    with imageio.get_writer(destination, fps=6, codec="libx264", pixelformat="yuv420p",
                            output_params=["-movflags", "+faststart"]) as writer:
        for frame in frames:
            step = frame["step"]
            image = Image.new("RGB", (768, 448), "#101b20")
            draw = ImageDraw.Draw(image)
            draw.text((20, 17), "Factorio  /  Iron ore production", font=title, fill="#f1f2ef")
            draw.text((20, 50), f"Schematic from game observations  /  REPL step {step}/{len(steps)}",
                      font=text, fill="#a7bac2")
            draw.rectangle((18, 76, 750, 402), fill="#1c2a30")
            grid_step = max(1, math.ceil(14 / scale))
            for x in range(math.ceil(west), math.floor(east) + 1, grid_step):
                draw.line((pixel(x, north), pixel(x, south)), fill="#344850")
            for y in range(math.ceil(north), math.floor(south) + 1, grid_step):
                draw.line((pixel(west, y), pixel(east, y)), fill="#344850")
            draw.line([pixel(p["x"], p["y"]) for p in players[:step + 1]], fill="#588859", width=2)
            for entity in [*frame["entities"], {"name": "player", "position": frame["player"]}]:
                pos = entity["position"]
                x, y = pixel(pos["x"], pos["y"])
                color = VISUALS[entity["name"]][1]
                box = (x - 6, y - 6, x + 6, y + 6)
                if entity["name"] == "player":
                    draw.ellipse(box, fill=color, outline="#101b20", width=1)
                else:
                    draw.rectangle(box, fill=color, outline="#101b20", width=1)
            for i, (label, color) in enumerate(VISUALS.values()):
                left = 20 + i * 138
                draw.rectangle((left, 421, left + 9, 430), fill=color)
                draw.text((left + 15, 416), label, font=text, fill="#f1f2ef")
            if step:
                native = steps[step - 1]
                score = f"Reward {native['reward']:g}  /  Production {native['production_score']:g}"
                draw.text((748, 416), score, anchor="rt", font=text, fill="#f1f2ef")
            # Commands advance one game state each. Hold frames long enough to read.
            pixels = np.asarray(image)
            for _ in range(12 if step < len(steps) else 18):
                writer.append_data(pixels)


if __name__ == "__main__":
    trial, = Path(sys.argv[1]).glob("*/verifier/reward.json")
    evidence = trial.parents[1] / "artifacts/evidence"
    frames = json.loads((evidence / "frames.json").read_text(encoding="utf-8"))
    episode = json.loads((evidence / "episode.json").read_text(encoding="utf-8"))
    render(frames, episode["steps"], evidence / "replay.mp4")
