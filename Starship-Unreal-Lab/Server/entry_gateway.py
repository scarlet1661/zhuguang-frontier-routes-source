"""Protocol discovery for an isolated Wayfarer client. Run with Python, optionally --port."""
import argparse
import ipaddress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from freight_lane import FreightLane
from lane_order_api import PATHS


class EntryHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/v1/bootstrap":
            self.send_error(404)
            return
        result = {"service": "wayfarer-entry", "protocol": 1, "saveMode": "local"}
        if getattr(self.server, "lane", None):
            result["laneProtocol"] = 1
            result["freightReceiptProtocol"] = 1
        self.reply(200, result)

    def reply(self, status, value):
        body = json.dumps(value, allow_nan=False, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        lane = getattr(self.server, "lane", None)
        if not lane or (self.path not in ("/v1/lane/join", "/v1/lane/position") and self.path not in PATHS):
            self.reply(404, {"error": "unknown-path"})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 65536:
                self.reply(413, {"error": "request-size"})
                return
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict):
                raise ValueError("object required")
        except (ValueError, UnicodeError, RecursionError):
            self.reply(400, {"error": "invalid-json"})
            return
        self.reply(*lane.handle(self.path, body, self.headers.get("X-Wayfarer-Pilot", "")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=18746)
    parser.add_argument("--bind", default="127.0.0.1", help="Specific loopback or private LAN IPv4 address")
    parser.add_argument("--lane-state", help="SQLite checkpoint file for the isolated shared freight lane")
    args = parser.parse_args()
    addr = ipaddress.IPv4Address(args.bind)
    local = ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
    if not addr.is_loopback and not any(addr in ipaddress.IPv4Network(net) for net in local):
        parser.error("--bind requires the LAN address of this host")
    with ThreadingHTTPServer((str(addr), args.port), EntryHandler) as server:
        server.lane = FreightLane(args.lane_state) if args.lane_state else None
        print(f"Wayfarer entry gateway on {addr}:{server.server_port}", flush=True)
        server.serve_forever()

