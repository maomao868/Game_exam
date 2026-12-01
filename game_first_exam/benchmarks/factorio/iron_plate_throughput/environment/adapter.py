"""Mediate one native FLE episode. The REPL runs only in the engine container."""
import hashlib
import json
import math
import os
import selectors
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

from fle_client import request

TASK = "iron_plate_throughput"
LIMIT = 64  # Checked against the upstream task in the verifier.
COLLECT_SOCKET = "/tmp/fle-collect.sock"  # Recorder-private filesystem.


def native(command, payload=None):
    try:
        return request("/native/fle_bridge.sock", command, payload)
    except (ValueError, OSError) as error:
        raise RuntimeError(f"FLE bridge {command} failed: {error}") from error


def coordinates(position):
    # FLE v0.4.3 stringifies nested Pydantic Position values in JSON observations.
    if isinstance(position, str):
        position = dict(pair.split("=", 1) for pair in position.split())
    return {axis: float(position[axis]) for axis in ("x", "y")}


class Episode:
    def __init__(self, call, evidence, record_replay=False):
        self.call = call
        self.evidence = evidence
        self.steps = []
        self.last_reply = None
        self.sealed = False
        self.fault = None
        self.replay = [] if record_replay else None
        call("reset", {})
        self.prompt = call("system-prompt")["system_prompt"]
        self.initial = call("observe")
        self.record_frame()
        self.save()

    def record_frame(self):
        if self.replay is None:
            return
        try:
            observation = self.call("observe") if self.steps else self.initial
            player, = observation["character_positions"]
            entities = [
                {"name": item["name"], "position": coordinates(item["position"])}
                for item in observation["entities"]
                if item.get("name") in {"burner-mining-drill", "wooden-chest"}
            ]
            self.replay.append({"step": len(self.steps), "player": coordinates(player), "entities": entities})
        except Exception as error:
            print(f"Factorio demo capture failed: {error}", file=sys.stderr, flush=True)

    def save(self):
        data = {"task": TASK, "sealed": self.sealed, "fault": self.fault, "steps": self.steps}
        tmp = self.evidence.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, allow_nan=False), encoding="utf-8")
        tmp.replace(self.evidence)

    def status(self):
        done = (self.sealed or self.fault is not None or len(self.steps) == LIMIT
                or bool(self.steps and (self.steps[-1]["terminated"] or self.steps[-1]["truncated"])))
        return {"steps": len(self.steps), "next_step": None if done else len(self.steps) + 1,
                "done": done, "fault": self.fault}

    def execute(self, number, code):
        if type(number) is not int or not isinstance(code, str):
            raise ValueError("Expected an integer step number and Python source text")
        digest = hashlib.sha256(code.encode()).hexdigest()
        if self.steps and number == len(self.steps) and digest == self.steps[-1]["code_sha256"]:
            return {**self.last_reply, **self.status()}
        if number != self.status()["next_step"]:
            raise ValueError("Episode closed or unexpected step number. Check status.")
        result = self.call("execute", {"agent_idx": 0, "code": code})
        step = {"number": number, "code_sha256": digest, "code": code}
        for key in ("reward", "production_score", "automated_production_score"):
            value = result[key]
            if type(value) not in (float, int) or not math.isfinite(value):
                raise RuntimeError(f"Invalid native {key}")
            step[key] = value
        for key in ("terminated", "truncated", "error_occurred"):
            if type(result[key]) is not bool:
                raise RuntimeError(f"Invalid native {key}")
            step[key] = result[key]
        self.steps.append(step)
        self.save()
        self.record_frame()
        # Rollback snapshots are private to the upstream bridge.
        self.last_reply = {k: v for k, v in result.items() if k != "game_state_raw"}
        self.last_reply.update(self.status())
        return self.last_reply

    def dispatch(self, method, path, payload):
        if (method, path) == ("GET", "/status"):
            return self.status()
        if self.fault:
            raise RuntimeError(self.fault)
        if (method, path) == ("GET", "/prompt"):
            return {"system_prompt": self.prompt}
        if (method, path) == ("GET", "/observe"):
            return self.call("observe") if self.steps else self.initial
        if (method, path) == ("POST", "/step"):
            return self.execute(payload.get("number"), payload.get("code"))
        raise ValueError("Unknown operation")

    def seal(self):
        if self.fault:
            raise RuntimeError(self.fault)
        self.sealed = True
        self.save()
        if self.replay is not None:
            try:
                self.evidence.with_name("frames.json").write_text(
                    json.dumps(self.replay, allow_nan=False), encoding="utf-8")
            except (OSError, ValueError) as error:
                print(f"Factorio demo capture could not be saved: {error}", file=sys.stderr, flush=True)
        return self.status()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def dispatch(self, episode, payload):
        return episode.dispatch(self.command, self.path, payload)

    def handle_request(self):
        episode = self.server.episode
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 <= length <= 1024 * 1024:
                raise ValueError("Request exceeds the 1 MiB transport limit")
            payload = json.loads(self.rfile.read(length)) if length else {}
            if not isinstance(payload, dict):
                raise ValueError("Expected a JSON object")
            result = self.dispatch(episode, payload)
            status = 200
        except ValueError as error:
            status, result = 400, {"error": str(error)}
        except Exception as error:
            # The engine could already have applied an action. Never retry that step.
            if episode.fault is None:
                episode.fault = f"Native environment failure ({type(error).__name__}): {error}"
                episode.save()
            status, result = 503, {"error": episode.fault}
        body = json.dumps(result).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_GET = do_POST = handle_request
    timeout = 15


class CollectHandler(Handler):
    def dispatch(self, episode, payload):
        if (self.command, self.path) != ("POST", "/seal"):
            raise ValueError("Unknown collection operation")
        return episode.seal()


def serve():
    from socketserver import UnixStreamServer

    sock = Path("/channel/game.sock")
    with (UnixStreamServer(str(sock), Handler) as public,
          UnixStreamServer(COLLECT_SOCKET, CollectHandler) as private,
          selectors.DefaultSelector() as ready):
        os.chmod(sock, 0o666)
        os.chmod(COLLECT_SOCKET, 0o600)
        public.episode = private.episode = Episode(
            native, Path("/evidence/episode.json"), record_replay=os.environ.get("FLE_DEMO_REPLAY") == "1")
        for server in (public, private):
            ready.register(server, selectors.EVENT_READ)
        # Both listeners use the same thread. A collection waits for an in-flight step.
        while True:
            for key, _ in ready.select():
                key.fileobj.handle_request()


if __name__ == "__main__":
    if sys.argv[1:] == ["seal"]:
        print(json.dumps(request(COLLECT_SOCKET, "seal", {})))
    else:
        serve()
