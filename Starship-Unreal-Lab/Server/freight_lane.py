"""Local two-pilot trial: live neighbours and durable per-pilot flight checkpoints."""
import hashlib
import json
import math
import re
import secrets
import threading
import time
from freight_receipts import FreightReceipts
import lane_order_api
from lane_berths import Berths


class FreightLane:
    radius = 5_000  # system metres
    timeout = 4.0

    def __init__(self, database):
        self.lock = threading.Lock()
        self.sessions = {}
        self.receipts = FreightReceipts(database)
        self.db = self.receipts.db
        self.berths = Berths(self.db)
        self.db.execute("CREATE TABLE IF NOT EXISTS pilots (id TEXT PRIMARY KEY, pose TEXT NOT NULL)")

    @staticmethod
    def vector(value, size, limit):
        return (isinstance(value, list) and len(value) == size
                and all(type(v) in (float, int) and math.isfinite(v) and abs(v) <= limit for v in value))

    def handle(self, path, body, credential):
        if not re.fullmatch(r"[a-fA-F0-9]{32}", credential):
            return 401, {"error": "pilot-credential"}
        pilot = hashlib.sha256(credential.lower().encode("ascii")).hexdigest()
        with self.lock:
            if path == "/v1/lane/join":
                prior = self.db.execute("SELECT pose FROM pilots WHERE id=?", (pilot,)).fetchone()
                session = secrets.token_hex(16)
                saved = prior[0] if prior else None
                self.sessions[pilot] = dict(session=session, seq=0, at=time.monotonic(), pose=None, saved=saved)
                return 200, dict(session=session, checkpoint=json.loads(saved) if saved is not None else None,
                                 clearance=self.berths.current(pilot))
            if path != "/v1/lane/position" and path not in lane_order_api.PATHS:
                return 404, {"error": "unknown-path"}
            owner = self.sessions.get(pilot)
            if not owner:
                return 410, {"error": "session-expired"}
            if owner["session"] != body.get("session"):
                return 409, {"error": "session-replaced"}
            if path in lane_order_api.PATHS:
                return lane_order_api.transact(self.receipts, owner, path, body, credential, self.berths)
            seq = body.get("seq")
            if type(seq) is not int or seq <= owner["seq"]:
                return 409, {"error": "old-sequence"}
            pose = body.get("pose")
            if "pose" not in body or (pose is not None and not self.valid_pose(pose)):
                return 400, {"error": "invalid-pose"}
            encoded = json.dumps(pose, separators=(",", ":"))
            with self.db:
                if encoded != owner["saved"]:
                    self.db.execute("INSERT OR REPLACE INTO pilots VALUES (?,?)", (pilot, encoded))
                clearance = self.berths.advance(pilot, pose)
            owner["saved"] = encoded
            now = time.monotonic()
            owner.update(seq=seq, at=now, pose=pose)
            peers = []
            for key, other in list(self.sessions.items()):
                if key == pilot:
                    continue
                age = now - other["at"]
                if age > 300:
                    del self.sessions[key]
                    continue
                remote = other["pose"]
                if (not remote or not pose or age > self.timeout or not remote["visible"] or not pose["visible"]
                        or math.dist(remote["pos"], pose["pos"]) > self.radius):
                    continue
                peers.append({**{k: remote[k] for k in ("pos", "q", "frame", "speed")}, "id": key[:20]})
            return 200, dict(seq=seq, peers=peers, clearance=clearance)

    def valid_pose(self, p):
        if not isinstance(p, dict) or p.get("frame") not in ("haven", "mine_surface"):
            return False
        flight = p.get("flight")
        return (self.vector(p.get("pos"), 3, 1e14) and self.vector(p.get("q"), 4, 1.001)
                and abs(sum(v*v for v in p["q"]) - 1) < .003
                and self.vector([p.get("speed")], 1, 1e12) and type(p.get("visible")) is bool
                and type(p.get("serial")) is int and isinstance(p.get("stage"), str)
                and isinstance(flight, dict) and self.vector(flight.get("pos"), 3, 1e6)
                and self.vector([flight.get("yaw"), flight.get("pitch")], 2, 1e6)
                and flight.get("dock") in ("", "haven", "mine_surface"))
