"""Server-side authoritative freight manifest registration and idempotent delivery receipts.

Designed to plug into Starship-Unreal-Lab/Server/entry_gateway.py alongside FreightLane,
sharing the same SQLite database file and X-Wayfarer-Pilot credential hashing convention.
"""
import hashlib
import json
import re
import sqlite3
import threading
import time


class FreightReceipts:
    allowed_ports = ("haven", "mine_surface")
    allowed_cargo = ("water", "food", "medicine", "ore", "parts", "relief", "mine_supply")
    order_re = re.compile(r"^[A-Za-z0-9_-]{3,40}$")

    def __init__(self, database):
        self.lock = threading.Lock()
        self.db = sqlite3.connect(database, check_same_thread=False)
        with self.db:
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS freight_orders ("
                "pilot_id TEXT NOT NULL, order_id TEXT NOT NULL, "
                "destination TEXT NOT NULL, cargo_kind TEXT NOT NULL, reward INTEGER NOT NULL, "
                "status TEXT NOT NULL, registered_at INTEGER NOT NULL, loaded_at INTEGER, "
                "PRIMARY KEY (pilot_id, order_id))"
            )
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS freight_receipts ("
                "pilot_id TEXT NOT NULL, order_id TEXT NOT NULL, receipt_id TEXT NOT NULL UNIQUE, "
                "destination TEXT NOT NULL, cargo_kind TEXT NOT NULL, reward INTEGER NOT NULL, "
                "delivered_at INTEGER NOT NULL, dock TEXT NOT NULL, payload_json TEXT NOT NULL, "
                "PRIMARY KEY (pilot_id, order_id))"
            )

    @staticmethod
    def pilot_id(credential):
        if not isinstance(credential, str) or not re.fullmatch(r"[a-fA-F0-9]{32}", credential):
            return None
        return hashlib.sha256(credential.lower().encode("ascii")).hexdigest()

    def _latest_dock(self, pilot):
        row = self.db.execute("SELECT pose FROM pilots WHERE id=?", (pilot,)).fetchone()
        if not row:
            return None
        pose = json.loads(row[0])
        if not isinstance(pose, dict):
            return None
        flight = pose.get("flight")
        return flight.get("dock") if isinstance(flight, dict) else None

    def handle_get(self, path, credential):
        pilot = self.pilot_id(credential)
        if not pilot:
            return 401, {"error": "pilot-credential"}
        if path != "/v1/lane/receipts":
            return 404, {"error": "unknown-path"}
        with self.lock:
            rows = self.db.execute(
                "SELECT payload_json, reward FROM freight_receipts WHERE pilot_id=? ORDER BY delivered_at, order_id",
                (pilot,),
            ).fetchall()
            receipts = [json.loads(r[0]) for r in rows]
            return 200, {"receipts": receipts, "count": len(receipts), "total_reward": sum(r[1] for r in rows)}

    def handle(self, path, body, credential):
        pilot = self.pilot_id(credential)
        if not pilot:
            return 401, {"error": "pilot-credential"}
        order_id = body.get("order_id")
        if not isinstance(order_id, str) or not self.order_re.fullmatch(order_id):
            return 400, {"error": "invalid-order-id"}

        with self.lock:
            if path == "/v1/lane/order/register":
                dest = body.get("destination")
                cargo = body.get("cargo_kind")
                reward = body.get("reward")
                if dest not in self.allowed_ports:
                    return 400, {"error": "invalid-destination"}
                if cargo not in self.allowed_cargo:
                    return 400, {"error": "invalid-cargo-kind"}
                if type(reward) is not int or not (1 <= reward <= 1_000_000):
                    return 400, {"error": "invalid-reward"}
                existing = self.db.execute(
                    "SELECT destination, cargo_kind, reward, status FROM freight_orders WHERE pilot_id=? AND order_id=?",
                    (pilot, order_id),
                ).fetchone()
                if existing:
                    if existing[:3] == (dest, cargo, reward):
                        return 200, {
                            "order_id": order_id,
                            "destination": dest,
                            "cargo_kind": cargo,
                            "reward": reward,
                            "status": existing[3],
                            "duplicate": True,
                        }
                    return 409, {"error": "order-terms-conflict"}
                now = int(time.time())
                with self.db:
                    self.db.execute(
                        "INSERT INTO freight_orders (pilot_id, order_id, destination, cargo_kind, reward, status, registered_at) "
                        "VALUES (?,?,?,?,?,?,?)",
                        (pilot, order_id, dest, cargo, reward, "registered", now),
                    )
                return 200, {
                    "order_id": order_id,
                    "destination": dest,
                    "cargo_kind": cargo,
                    "reward": reward,
                    "status": "registered",
                    "duplicate": False,
                }

            if path == "/v1/lane/order/load":
                row = self.db.execute(
                    "SELECT destination, cargo_kind, reward, status FROM freight_orders WHERE pilot_id=? AND order_id=?",
                    (pilot, order_id),
                ).fetchone()
                if not row:
                    return 404, {"error": "order-not-found"}
                dest, cargo, reward, status = row
                if status == "delivered":
                    return 409, {"error": "order-already-delivered"}
                if status == "loaded":
                    return 200, {
                        "order_id": order_id,
                        "destination": dest,
                        "cargo_kind": cargo,
                        "reward": reward,
                        "status": "loaded",
                        "duplicate": True,
                    }
                with self.db:
                    self.db.execute(
                        "UPDATE freight_orders SET status='loaded', loaded_at=? WHERE pilot_id=? AND order_id=?",
                        (int(time.time()), pilot, order_id),
                    )
                return 200, {
                    "order_id": order_id,
                    "destination": dest,
                    "cargo_kind": cargo,
                    "reward": reward,
                    "status": "loaded",
                    "duplicate": False,
                }

            if path == "/v1/lane/order/deliver":
                if "reward" in body:
                    return 400, {"error": "reward-server-owned"}
                prior = self.db.execute(
                    "SELECT payload_json FROM freight_receipts WHERE pilot_id=? AND order_id=?",
                    (pilot, order_id),
                ).fetchone()
                if prior:
                    return 200, {"receipt": json.loads(prior[0]), "duplicate": True}

                order = self.db.execute(
                    "SELECT destination, cargo_kind, reward, status FROM freight_orders WHERE pilot_id=? AND order_id=?",
                    (pilot, order_id),
                ).fetchone()
                if not order:
                    return 404, {"error": "order-not-found"}
                dest, cargo, reward, status = order
                if status != "loaded":
                    return 409, {"error": "order-not-loaded"}

                dock = self._latest_dock(pilot)
                if dock is None:
                    return 409, {"error": "arrival-unverified"}
                if dock != dest:
                    return 409, {"error": "wrong-destination-dock", "expected": dest, "actual": dock}

                receipt_id = "RCPT-" + hashlib.sha256(f"{pilot}:{order_id}".encode("ascii")).hexdigest()[:16].upper()
                delivered_at = int(time.time())
                receipt = {
                    "receipt_id": receipt_id,
                    "pilot": pilot[:20],
                    "order_id": order_id,
                    "destination": dest,
                    "cargo_kind": cargo,
                    "reward": reward,
                    "dock": dock,
                    "delivered_at": delivered_at,
                }
                encoded = json.dumps(receipt, separators=(",", ":"))
                with self.db:
                    self.db.execute(
                        "INSERT INTO freight_receipts "
                        "(pilot_id, order_id, receipt_id, destination, cargo_kind, reward, delivered_at, dock, payload_json) "
                        "VALUES (?,?,?,?,?,?,?,?,?)",
                        (pilot, order_id, receipt_id, dest, cargo, reward, delivered_at, dock, encoded),
                    )
                    self.db.execute(
                        "UPDATE freight_orders SET status='delivered' WHERE pilot_id=? AND order_id=?",
                        (pilot, order_id),
                    )
                return 200, {"receipt": receipt, "duplicate": False}

            if path == "/v1/lane/order/receipt":
                prior = self.db.execute(
                    "SELECT payload_json FROM freight_receipts WHERE pilot_id=? AND order_id=?",
                    (pilot, order_id),
                ).fetchone()
                if not prior:
                    return 404, {"error": "receipt-not-found"}
                return 200, {"receipt": json.loads(prior[0]), "status": "delivered"}

            return 404, {"error": "unknown-path"}
