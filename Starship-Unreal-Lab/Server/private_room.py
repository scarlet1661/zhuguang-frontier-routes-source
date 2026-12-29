"""Restricted two-pilot LAN transport. No listener is opened by import.

UE talks only to its local gateway. The visitor can reach precisely the same
freight API over an invited TLS connection. Nobody sends a save or a local key.
"""
from contextlib import contextmanager
import base64
import binascii
import hmac
from http.client import HTTPConnection, HTTPException
from http.server import ThreadingHTTPServer
from ipaddress import IPv4Address, IPv4Network
import json
import re
import secrets
import socket
import ssl
import struct
import threading
import time

from entry_gateway import EntryHandler
from freight_lane import FreightLane
from joint_market import PATHS

LAN = tuple(IPv4Network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))
HELLO = "/v1/bootstrap"
JOIN = "/v1/lane/join"
STORAGE = "/v1/sector/berth"
PILOT = "X-Wayfarer-Pilot"
PROTOCOL = "Wayfarer-Quay-1"
ID = re.compile("[0-9a-f]{32}")
WIRE = struct.Struct("!4sH24s")


class RoomError(Exception):
    """A fixed identifier for a localised launcher message."""


def address(value, local=False):
    try:
        addr = IPv4Address(value)
    except ValueError:
        raise RoomError("address") from None
    if local and str(addr) == "127.0.0.1":
        return str(addr)
    if not local and any(addr in block for block in LAN):
        return str(addr)
    raise RoomError("address")


def invitation(host, port, key):
    if not 0 < port < 65536 or len(key) != 24:
        raise RoomError("invite")
    payload = WIRE.pack(IPv4Address(host).packed, port, key)
    return "ZG1-" + base64.urlsafe_b64encode(payload).decode("ascii")


def decode(code, local=False):
    if not re.fullmatch(r"ZG1-[a-zA-Z0-9_\-]{40}", code):
        raise RoomError("invite")
    try:
        ip, port, key = WIRE.unpack(base64.urlsafe_b64decode(code[4:]))
    except (ValueError, binascii.Error, struct.error):
        raise RoomError("invite") from None
    if port < 1024:
        raise RoomError("invite")
    return address(ip, local), port, key


def context(key, server):
    if not getattr(ssl, "HAS_PSK", False) or not ssl.HAS_TLSv1_3:
        raise RoomError("runtime")
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER if server else ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    if server:
        ctx.num_tickets = 0
        ctx.set_psk_server_callback(lambda identity: key if identity == PROTOCOL else b"")
    else:
        # No trust store, certificate fallback or downgrade. A new high-entropy
        # invitation authenticates the two endpoints on each hosting session.
        ctx.set_psk_client_callback(lambda _: (PROTOCOL, key))
    return ctx


def surrogate(local_key, world):
    return hmac.digest(bytes.fromhex(local_key), b"Wayfarer/guest/" + bytes.fromhex(world),
                       "sha256")[:16].hex()


class GuestState:
    """The second pilot. A valid invitation by itself is not a joined game."""
    def __init__(self, clock=time.monotonic):
        self.clock=clock
        self.lock=threading.Lock()
        self.pinned=False
        self.claim=None
        self.last_dock=None
        self.checked=False
        self.last=None

    def note(self, what):
        with self.lock:
            if what=="linked":
                self.checked=True
            if what=="returning":
                self.pinned=True
            if what=="play":
                self.last=self.clock()
                self.pinned=True

    def read(self):
        with self.lock:
            if self.last is not None:
                return "ACTIVE" if self.clock()-self.last < 15 else "STALE"
            if self.checked:return "CHECKED"
            return "RETURNING" if self.pinned else "EMPTY"


class Seats:
    """Only the first invited pilot can resume the second berth in this world."""
    quay = True
    quay_paths = PATHS

    def __init__(self, lane, presence=None):
        self.lane = lane
        self.presence=presence
        self.lock = threading.Lock()
        with lane.lock, lane.db:
            lane.db.execute("""CREATE TABLE IF NOT EXISTS private_room(
                id INTEGER PRIMARY KEY CHECK(id=1), world TEXT NOT NULL, visitor TEXT)""")
            lane.db.execute("INSERT OR IGNORE INTO private_room VALUES(1,?,NULL)",
                            (secrets.token_hex(16),))
            self.world, self.guest = lane.db.execute("SELECT world,visitor FROM private_room").fetchone()
        if not ID.fullmatch(self.world):
            raise RoomError("world")
        if self.guest and self.presence:self.presence.note("returning")

    def allows(self, token):
        return bool(ID.fullmatch(token)) and (
            self.guest is None or hmac.compare_digest(self.guest, token))

    def handle(self, path, data, credential):
        with self.lock:
            if not self.allows(credential) or (self.guest is None and path != JOIN):
                return 403, {"error":"private-pilot"}
            # Domain separation also prevents a visitor from presenting
            # their role as the host, even if both copies share a seed.
            tag = hmac.digest(bytes.fromhex(credential), b"Wayfarer/second", "sha256")[:16].hex()
            status, result = self.lane.handle(path, data, tag)
            if self.guest is None and path == JOIN and status == 200:
                with self.lane.lock, self.lane.db:
                    self.lane.db.execute("UPDATE private_room SET visitor=? WHERE id=1", (credential,))
                self.guest = credential
            if self.presence and status==200:
                self.presence.note("play")
            return status, result


class Quiet(EntryHandler):
    timeout = 4

    def log_message(self, *args):
        # No request logs inside a player's save folder or the launcher pipe.
        pass


class Remote(Quiet):
    protocol_version = "HTTP/1.1"
    timeout = 9

    def do_GET(self):
        if self.path != HELLO:
            return self.reply(404, {"error":"unknown-path"})
        token = self.headers.get(PILOT)
        if token is not None and not self.server.lane.allows(token):
            return self.reply(403, {"error":"private-pilot"})
        if token is not None and self.server.lane.presence:
            self.server.lane.presence.note("linked")
        self.reply(200, {"world":self.server.lane.world, "revision":self.server.revision,
                         "pinned":self.server.lane.guest is not None,"protocol":PROTOCOL,
                         "district":getattr(self.server.lane,"district",False)})


class Host(ThreadingHTTPServer):
    allow_reuse_address = False
    daemon_threads = False
    request_queue_size = 4
    client_slots = 4

    def __init__(self, bind, seats, key, revision):
        self.lane = seats
        self.revision = revision
        self.tls = context(key, True)
        self.gate = threading.BoundedSemaphore(self.client_slots)
        self.connections = set()
        self.guard = threading.Lock()
        super().__init__((bind, 0), Remote)

    def verify_request(self, request, client_address):
        try:
            address(client_address[0], self.server_address[0] == "127.0.0.1")
        except RoomError:
            return False
        return self.gate.acquire(blocking=False)

    def process_request_thread(self, request, client_address):
        try:
            request.settimeout(3.)
            with self.tls.wrap_socket(request,server_side=True) as wire:
                with self.guard:
                    self.connections.add(wire)
                try:
                    self.finish_request(wire, client_address)
                finally:
                    with self.guard:
                        self.connections.discard(wire)
        except (ssl.SSLError, ConnectionError, TimeoutError):
            pass  # Handshake refused or an ordinary remote disconnect.
        finally:
            self.shutdown_request(request)
            self.gate.release()

    def stop_peers(self):
        with self.guard:
            for wire in tuple(self.connections):
                try:
                    wire.shutdown(socket.SHUT_RDWR)
                except OSError:
                    continue  # Allowed to have closed between the two calls.


class Secure(HTTPConnection):
    def __init__(self, ip, port, tls):
        super().__init__(ip, port, timeout=1.45)
        self.tls = tls

    def connect(self):
        raw = socket.create_connection((self.host,self.port),self.timeout)
        try:
            raw.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            self.sock = self.tls.wrap_socket(raw,server_hostname="wayfarer.invalid")
            if self.sock.getpeercert(binary_form=True) is not None:
                raise RoomError("invite")
        except BaseException:
            raw.close()
            self.close()
            raise


class Visitor:
    quay = True
    quay_paths = PATHS

    def __init__(self, code, revision, local=False, *, district=False):
        self.district=district
        ip, port, key = decode(code, local)
        self.tls = Secure(ip, port, context(key,False))
        self.lock = threading.Lock()
        self.world = ""
        self.revision = revision
        self.local = local
        self.link = "UP"
        self.token = ""
        self.last_reply = 0.0
        self.pinned=False
        self.claim=None
        self.last_dock=None

    def close(self):
        with self.lock:
            self.tls.close()

    def exchange(self, path, body):
        # No automatic POST replay. Only the game's original idempotent
        # operations can request a repeat after losing a reply.
        headers = {PILOT:self.token} if self.token else {}
        wire = None
        if body is not None:
            wire = json.dumps(body,allow_nan=False,separators=(",",":")).encode()
            headers["Content-Type"]="application/json"
        try:
            # A pilot can read the menu for longer than Remote's keep-alive.
            # Retire dormant sockets before the first action, never replay it.
            if time.monotonic() - self.last_reply >= Remote.timeout - 3:
                self.tls.close()
            self.tls.request("GET" if wire is None else "POST",path,body=wire,headers=headers)
            response = self.tls.getresponse()
            if response.length is None or not 0 < response.length <= 1024 * 1024:
                raise ValueError("room-response-size")
            data = json.loads(response.read())
            if not isinstance(data,dict):
                raise ValueError("room-response")
            self.last_reply = time.monotonic()
            return response.status,data
        except (OSError,HTTPException,ValueError,RecursionError):
            self.tls.close()
            return 503,{"error":"private-offline"}

    def hello(self, local_key=None):
        with self.lock:
            if local_key is not None:
                if not self.world:
                    raise RoomError("world")
                self.token = surrogate(local_key,self.world)
            status,reply = self.exchange(HELLO,None)
            if status == 403:
                raise RoomError("occupied")
            if status != 200:
                raise RoomError("connect")
            if reply.get('protocol') != PROTOCOL or reply.get('revision') != self.revision:
                raise RoomError("version")
            if reply.get("district",False) is not self.district:raise RoomError("world")
            world=reply.get("world")
            if not isinstance(world,str) or not ID.fullmatch(world) or (self.world and self.world!=world):
                raise RoomError("world")
            self.world = world
            self.pinned=reply.get('pinned') is True
            return world

    def inspect_pad(self):
        """Only the authenticated sector launcher sees its own stored berth."""
        if not self.district or not self.token:raise RoomError("profile")
        with self.lock:
            status,data=self.exchange(STORAGE,{"action":"inspect"})
        if status!=200:raise RoomError("connect")
        if data=={"state":"none"}:return None
        if (data.get("state") not in ("ready","busy","held","final","approach","taken","expired")
            or data.get("berth") not in ("01","02") or not isinstance(data.get("voyage"),str)
            or not ID.fullmatch(data["voyage"])):
            raise RoomError("connect")
        return data

    def before_play(self,expected=None):
        # New code never starts UE inside another visitor's ship. A private
        # room does not share any of this authority.
        if not self.district or not self.token:raise RoomError("profile")
        with self.lock:
            command=({"action":"resume"} if expected is None else
                     dict(action="claim",voyage=expected["voyage"],berth=expected["berth"]))
            status,data=self.exchange(STORAGE,command)
            if status==409 and data.get("error")=="pad-busy" and data.get("berth") in ("01","02"):
                raise RoomError("busy-"+data["berth"])
            if status!=200 or type(data.get("restored")) is not bool:raise RoomError("connect")
            if expected and (data.get("restored") is not True or data.get("berth")!=expected["berth"]):
                raise RoomError("connect")
            self.claim=data.get("token")
            if data["restored"] and (not isinstance(self.claim,str) or not ID.fullmatch(self.claim)):
                raise RoomError("connect")

    def after_play(self,clean):
        # Exit codes belong to the wrapper, never to an in-game menu button.
        # An ambiguous reply must not induce a second visit or another pilot.
        if not self.district:return None
        with self.lock:
            command=self.last_dock if clean else None
            if self.claim:command={"action":"cancel","token":self.claim}
            if not command:return None
            self.last_dock=self.claim=None
            status,result=self.exchange(STORAGE,command)
            if status!=200:return "UNKNOWN"
            if result.get("stored") is True and result.get("berth") in ("01","02"):
                return result["berth"]
            return "HELD"

    def reconnect(self, code):
        """Try an invitation on a separate connection. Keep the old gateway and pilot."""
        with self.lock:
            if self.link != "DOWN" or not self.token:
                return False
            previous = self.tls
        local=self.local
        if self.district:
            if not code.startswith("ZG2-"):raise RoomError("invite")
            code="ZG1-"+code[4:]
            try:decode(code,True);local=True
            except RoomError:local=False
        with visiting(code, self.revision, local, district=self.district) as other:
            # An unrelated host must never receive the returning pilot's identity.
            if other.world != self.world or (self.pinned and not other.pinned):
                raise RoomError("world")
            other.token = self.token
            other.hello()
            with self.lock:
                # While checking a new invitation the old host may have recovered.
                if self.link != "DOWN" or self.tls is not previous:
                    return False
                self.tls, other.tls = other.tls, previous
                self.last_reply = other.last_reply
                self.pinned = other.pinned
                self.link = "WAIT"
                return True

    def handle(self, path, body, credential):
        if not self.token or not hmac.compare_digest(self.token,surrogate(credential,self.world)):
            return 403,{"error":"profile"}
        with self.lock:
            status, data = self.exchange(path,body)
            if self.district and path in (JOIN,"/v1/lane/position"):
                self.last_dock=None
                if path==JOIN and status==200:self.claim=None
                if path!=JOIN and status==200 and data.get("seq")==body.get("seq"):
                    clearance=data.get("clearance") or {}
                    if clearance.get("phase")=="docked":
                        self.last_dock=dict(action="exit",session=body["session"],seq=data["seq"],
                                            voyage=clearance["voyage"])
            if status == 503 and data.get("error") == "private-offline":
                self.link = "DOWN"
            elif status == 200 and path == "/v1/lane/position":
                # Only the game can acknowledge its own session and actual position.
                self.link = "UP"
            elif status == 409 and data.get("error") == "session-replaced":
                self.link = "MOVED"
            elif status == 410 or (status == 200 and path == JOIN):
                # Pinned names the single visitor slot of a legacy private room.
                # District identity is per-world and never occupies that slot.
                if status == 200 and not self.district:
                    self.pinned = True
                self.link = "WAIT" if self.link != "UP" else "UP"
            return status, data

class LocalOnly:
    quay = True
    quay_paths = PATHS

    def __init__(self, backend, credential):
        self.backend = backend
        self.key = credential

    def handle(self,path,body,credential):
        if not re.fullmatch("[0-9a-fA-F]{32}",credential) or not hmac.compare_digest(credential.lower(),self.key):
            return 403,{"error":"local-pilot"}
        return self.backend.handle(path,body,self.key)


class Loopback(ThreadingHTTPServer):
    allow_reuse_address = False
    daemon_threads = False


@contextmanager
def service(endpoint):
    with endpoint:
        worker=threading.Thread(target=endpoint.serve_forever,args=(.1,),daemon=True)
        worker.start()
        try:
            yield endpoint.server_port
        finally:
            endpoint.shutdown()
            if isinstance(endpoint,Host):
                endpoint.stop_peers()
            worker.join()


@contextmanager
def hosting(database,ip,revision,local=False,*,presence=None):
    ip=address(ip,local)
    key=secrets.token_bytes(24)
    lane=FreightLane(database,joint=True)
    try:
        with service(Host(ip,Seats(lane,presence),key,revision)) as port:
            yield lane,invitation(ip,port,key)
    finally:
        lane.db.close()


@contextmanager
def visiting(code,revision,local=False,*,district=False):
    visitor=Visitor(code,revision,local,district=district)
    try:
        visitor.hello()
        yield visitor
    finally:
        visitor.close()


@contextmanager
def pilot(backend,key):
    loop=Loopback(("127.0.0.1",0), Quiet)
    loop.lane=LocalOnly(backend,key.lower())
    with service(loop) as port:
        yield port
