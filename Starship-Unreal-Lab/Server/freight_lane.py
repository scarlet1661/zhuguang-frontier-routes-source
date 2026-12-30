"""Local two-pilot trial: live neighbours and durable per-pilot flight checkpoints."""
from contextlib import nullcontext
import hashlib
import json
import math
import re
import secrets
import sqlite3
import threading
import time
from freight_receipts import FreightReceipts
import lane_order_api
from lane_berths import Berths


class SharedSeat:
    """Transient crew, serialized by the lane lock. One helm feeds one host simulation.

    Commands are bare axes, never ledger, order, voyage or position replacements.
    The durable checkpoint for the visitor is always their own moored vessel.
    """
    lifetime = 2.25
    neutral = (0, 0, 0, 0, 0, 0)

    def __init__(self):
        self.pairs = {}

    @staticmethod
    def valid(frame):
        if type(frame) is not dict or not {"ready","ship","eye"} <= frame.keys() <= {
                "ready","ship","eye","act","ticket","controls","gauge"}:
            return False
        if "gauge" in frame:
            # Five display pairs of physical units and fitted capacity. No manifest or money.
            g=frame["gauge"]
            if not (type(g) is list and len(g)==10 and
                    all(type(n) is int and 0<=n<=128 for n in g) and
                    all(g[i]<=g[i+1] for i in range(0,10,2))):
                return False
        safe=frame.get("controls",list(SharedSeat.neutral))
        return (type(frame["ready"]) is bool and type(frame["ship"]) is str
                and bool(re.fullmatch(r"[a-zA-Z0-9._-]{1,64}",frame["ship"]))
                and FreightLane.vector(frame["eye"],3,1e9)
                and frame.get("act","") in ("","open","request","accept","give","take","return","leave")
                and type(frame.get("ticket","")) is str
                and bool(re.fullmatch(r"(?:[a-f0-9]{24})?",frame.get("ticket","")))
                and type(safe) is list and len(safe)==6
                and all(type(k) is int and -1<=k<=1 for k in safe))

    def release(self, pilot):
        item=self.pairs.get(pilot)
        if item:
            for who in (item["captain"],item.get("visitor")):
                if self.pairs.get(who) is item:self.pairs.pop(who)

    def expire(self, sessions, now):
        for pilot,item in list(self.pairs.items()):
            member=sessions.get(pilot)
            if not member or now-member.get("seatAt",-10.)>self.lifetime or (
                    item["phase"]=="request" and now-item["at"]>25.):
                self.release(pilot)

    def aboard(self, pilot):
        slot=self.pairs.get(pilot)
        return bool(slot and slot.get("visitor")==pilot and slot["phase"] in ("crew","pilot"))

    @staticmethod
    def phase(slot, step, now):
        slot.update(phase=step,ticket=secrets.token_hex(12),at=now,controls=None)

    def pulse(self, sessions, pilot, owner, frame, ready, now):
        self.expire(sessions,now)
        pose=owner["pose"] or {}
        port=pose.get("flight",{}).get("dock","")
        # An invitation is for the current vessel and this arrival, not the next
        # login on either account. A changed hull or a missed heartbeat ends it.
        own=(frame["ship"],pose.get("vessel","kestrel_k01"))
        slot=self.pairs.get(pilot)
        available=bool(ready and frame["ready"] and pose and pose.get("frame")=="haven")
        if slot and (not available or own!=owner.get("seatShip") or
                     (port!="haven" and (slot["captain"]!=pilot or slot["phase"] in ("open","request")))):
            self.release(pilot)
            slot=None
        owner.update(seatShip=own,seatAt=now,seatEye=frame["eye"][:],seatGauge=frame.get("gauge",[])[:])
        op,token=frame.get("act",""),frame.get("ticket","")
        if slot and slot["ticket"]==token:
            captain=slot["captain"]==pilot
            state=slot["phase"]
            if op=="leave":
                self.release(pilot)
                slot=None
            elif op=="accept" and captain and state=="request":
                self.phase(slot,"crew",now)
            elif op=="give" and captain and state=="crew":
                self.phase(slot,"pilot",now)
            elif state=="pilot" and ((op=="take" and captain) or (op=="return" and not captain)):
                self.phase(slot,"crew",now)
            elif not op and state=="pilot" and not captain and "controls" in frame:
                slot["controls"]=(owner["seq"],now,frame["controls"][:])
        elif slot is None and available and port=="haven":
            if op=="open" and token and token==owner.get("seatOffer"):
                slot={"captain":pilot,"ship":secrets.token_hex(8),"model":own[1]}
                self.phase(slot,"open",now)
                self.pairs[pilot]=slot
            elif op=="request" and token:
                for host,other in list(self.pairs.items()):
                    if (host!=pilot and other["phase"]=="open" and other["ticket"]==token
                            and other["model"]==own[1]):
                        slot=other
                        slot["visitor"]=pilot
                        self.phase(slot,"request",now)
                        self.pairs[pilot]=slot
                        break
        if not slot:
            offers=[]
            if available and port=="haven":
                for pair in self.pairs.values():
                    if pair["phase"]=="open" and pair["model"]==own[1]:
                        offers.append(dict(ship=pair["ship"],ticket=pair["ticket"]))
            if not available or port!="haven":owner.pop("seatOffer",None)
            elif not owner.get("seatOffer"):owner["seatOffer"]=secrets.token_hex(12)
            return dict(phase="alone",ticket=owner.get("seatOffer",""),offers=offers[:12])
        owner.pop("seatOffer",None)
        # No private identifier, currency, cargo or save fields leave their owner.
        captain=slot["captain"]==pilot
        remote=slot["phase"]=="pilot"
        info=dict(phase=slot["phase"],ticket=slot["ticket"],ship=slot["ship"],
                  captain=captain,steering=captain!=remote)
        if not captain and slot["phase"] in ("crew","pilot"):
            master=sessions[slot["captain"]]
            live=master["pose"]
            if master.get("seatGauge"):
                info["gauge"]=master["seatGauge"][:]
            info.update(eye=master["seatEye"],q=live["q"],speed=live["speed"],
                        berth=live["flight"]["dock"],angle=live["flight"]["yaw"])
        if remote and captain and slot["controls"]:
            seq,when,axes=slot["controls"]
            if now-when<.45:
                info.update(batch=seq,controls=axes)
        return info


class FreightLane:
    radius = 5_000  # system metres
    timeout = 4.0

    def __init__(self, database, *, joint=False, clock=time.time):
        self.lock = threading.Lock()
        self.sessions = {}
        self.seat = SharedSeat()
        self.receipts = FreightReceipts(database)
        self.db = self.receipts.db
        self.berths = Berths(self.db)
        self.quay, self.quay_paths = None, ()
        if joint:
            import joint_market
            self.quay = joint_market.Quay(self.db,clock)
            self.quay_paths = joint_market.PATHS
        self.db.execute("CREATE TABLE IF NOT EXISTS pilots (id TEXT PRIMARY KEY, pose TEXT NOT NULL)")

    @staticmethod
    def vector(value, size, limit):
        return (isinstance(value, list) and len(value) == size
                and all(type(v) in (float, int) and abs(v) <= limit and math.isfinite(v) for v in value))

    @staticmethod
    def valid_hull(p, enabled):
        # Presence is a rendering hint. Never read asset paths, cargo rights,
        # inventory or an ownership change from another pilot's packet.
        if "legDown" in p and (not enabled or p.get("vessel")!="kestrel_k01"
                                or type(p["legDown"]) is not bool):
            return False
        if "thrust" in p and (not enabled or p.get("vessel")!="kestrel_k01" or
                             type(p["thrust"]) not in (int,float) or not 0<=p["thrust"]<=1 or
                             p.get("flight",{}).get("dock")!=""):
            return False
        # These four normalized positions only drive the neighbouring hull.
        # Reuse the local linkage calculation. No remote transform or file path.
        if "apron" in p and (not enabled or p.get("vessel")!="kestrel_k01" or
                            not FreightLane.vector(p["apron"],4,1) or min(p["apron"])<0):
            return False
        if "vessel" not in p:
            return "motion" not in p and not enabled
        if not enabled:
            return False
        if p["vessel"]=="kestrel_k01":
            return "motion" not in p
        if p["vessel"]!="snowowl_c03":
            return False
        m=p.get("motion")
        if not FreightLane.vector(m,6,1) or min(m)<0:
            return False
        gear, stair, door, lift, deck, ground=m
        return not ((lift and door!=1) or (deck and lift!=0) or (ground and lift!=1))

    @staticmethod
    def valid_cart(sample):
        # A phase on the locally authored track, never a world position, file
        # name, manifest or action. One 8 U discharge or 8+4 U ore onload.
        if type(sample) is not list or len(sample)!=4 or any(type(v) is not int for v in sample):
            return False
        incoming,slot,phase,ms=sample
        if incoming not in (0,1) or not 0<=slot<=incoming or not 0<=ms<=120000:
            return False
        if incoming:return phase in (2,3)
        return phase in (0,1,2,3) or (phase==4 and not ms)

    def cart_at_pad(self,pilot,pose,clearance,sample):
        # Eligibility is read from the dock and signed consignment. Neither
        # unloading progress nor receipts are ever taken from this channel.
        if (not sample or not pose["visible"] or self.quay.dock(pose,clearance)!="mine_surface"
                or not 1<=pose["serial"]<=999999999):
            return None
        row=self.db.execute("SELECT good,units,phase FROM quay_cargo WHERE pilot=? AND job=?",
                            (pilot,"BR-%03d"%pose["serial"])).fetchone()
        if not row:return None
        good,units,state=row
        if sample[0]:
            ok=(good,units,state)==("ore",12,"aboard")
        else:
            ok=(good,units)==("parts",8) and (state=="paid" or (state=="done" and sample[2]>=3))
        return list(sample) if ok else None

    def handle(self, path, body, credential):
        if not re.fullmatch(r"[a-fA-F0-9]{32}", credential):
            return 401, {"error": "pilot-credential"}
        pilot = hashlib.sha256(credential.lower().encode("ascii")).hexdigest()
        with self.lock:
            if path == "/v1/lane/join":
                if self.quay and body.get("quay") != 1:
                    return 409, {"error":"quay-client-required"}
                hulls=bool(self.quay and type(body.get("hulls")) is int and body["hulls"]==1)
                carts=bool(hulls and type(body.get("carts")) is int and body["carts"]==1)
                due={}
                if self.quay and self.quay.relief is not None and type(body.get("dueRev")) is int and body["dueRev"]==1:
                    receipt=self.quay.relief.due_clock(pilot)
                    due["dueClock"]=receipt if receipt.get("seconds") else {}
                    if receipt and not receipt["seconds"]:due["dueEnded"]=receipt
                if self.quay:self.quay.watch.live.pop(pilot,None)
                prior = self.db.execute("SELECT pose FROM pilots WHERE id=?", (pilot,)).fetchone()
                session = secrets.token_hex(16)
                saved = prior[0] if prior else None
                self.seat.release(pilot)
                self.sessions[pilot] = dict(session=session, seq=0, at=time.monotonic(), pose=None, saved=saved, hulls=hulls,
                                            carts=carts,cart=None)
                checkpoint=json.loads(saved) if saved is not None else None
                if checkpoint and not hulls:
                    checkpoint.pop("legDown",None)
                    checkpoint.pop("apron",None)
                    if checkpoint.pop("vessel","kestrel_k01")!="kestrel_k01":
                        checkpoint=None
                return 200, dict(session=session, checkpoint=checkpoint, clearance=self.berths.current(pilot), **due,
                                 **({"quay":1} if self.quay else {}), **({"hulls":1} if hulls else {}),
                                 **({"carts":1} if carts else {}),
                                 **({"sector":1} if self.quay and self.quay.depot else {}))
            if path != "/v1/lane/position" and path not in lane_order_api.PATHS and path not in self.quay_paths:
                return 404, {"error": "unknown-path"}
            owner = self.sessions.get(pilot)
            if not owner:
                return 410, {"error": "session-expired"}
            if owner["session"] != body.get("session"):
                return 409, {"error": "session-replaced"}
            if self.quay and self.seat.pairs:
                self.seat.expire(self.sessions,time.monotonic())
                if self.seat.aboard(pilot) and path!="/v1/lane/position":
                    return 409, {"error":"guest-station-only"}
            if path in self.quay_paths:
                recent = owner["pose"] if time.monotonic()-owner["at"] <= self.timeout else None
                return self.quay.request(pilot, recent, self.berths.current(pilot), path, body)
            if path in lane_order_api.PATHS:
                if self.quay:
                    return self.quay.dispatch(self.receipts,owner,path,body,credential,self.berths,pilot)
                return lane_order_api.transact(self.receipts, owner, path, body, credential, self.berths)
            return self._position(pilot,owner,body)

    def _position(self,pilot,owner,body,*,grouped=False):
        seq = body.get("seq")
        if type(seq) is not int or seq <= owner["seq"]:
            return 409, {"error": "old-sequence"}
        if "helmSeat" in body and (grouped or not self.quay or not SharedSeat.valid(body["helmSeat"])):
            return 400,{"error":"invalid-helm-seat"}
        if self.seat.aboard(pilot) and ("helmSeat" not in body or
                any(k in body for k in ("quayOrder","landed","cart"))):
            return 409,{"error":"guest-station-only"}
        pose = body.get("pose")
        cart=None
        if (isinstance(pose,dict) and "cart" in pose) or ("cart" in body and
                (not owner["carts"] or not pose or not self.valid_cart(body["cart"]))):
            return 400, {"error":"invalid-cart"}
        if "pose" not in body or (pose is not None and not self.valid_pose(pose)):
            return 400, {"error": "invalid-pose"}
        if pose:
            if not self.valid_hull(pose,owner["hulls"]):
                return 400, {"error":"invalid-hull"}
            prior=owner["pose"]
            if prior and pose.get("vessel")!=prior.get("vessel") and not (
                    prior["flight"]["dock"]==pose["flight"]["dock"]=="haven"):
                return 400, {"error":"invalid-changeover"}
        if self.seat.aboard(pilot) and (not pose or pose["frame"]!="haven"
                or pose["flight"]["dock"]!="haven" or body.get("havenExit")
                or pose.get("vessel","kestrel_k01")!=owner["seatShip"][1]):
            return 409,{"error":"guest-station-only"}
        # Main drive is a transient visual signal, never a saved throttle setting.
        persistent=pose
        if pose and "thrust" in pose:
            persistent=pose.copy()
            del persistent["thrust"]
        encoded = json.dumps(persistent, separators=(",", ":"))
        # A failed landing must not advance either the session sequence or
        # the telemetry visible to the other pilot. Heartbeat replaces
        # this one entry and may also complete a durable handoff.
        previous = self.quay.watch.live.get(pilot) if self.quay else None
        try:
            with (nullcontext() if grouped else self.db):
                now=time.monotonic()
                others=[other for key,other in self.sessions.items()
                        if key!=pilot and other["pose"] and now-other["at"]<=self.timeout]
                updates={}
                if owner.get("exitRev"):
                    traffic=others
                    if pose and pose['frame']=='haven':
                        traffic=[{**o,'pose':self.exit.relative(owner,o,o['pose'])}
                                 if o.get('pier',1)!=owner.get('pier',1) else o for o in others]
                    if not self.exit.advance(pilot,owner,pose,body.get("havenExit"),traffic,updates):
                        return 422,{"error":"haven-authorization"}
                    if owner.get("returnRev"):
                        self.exit.arrival(pilot,owner,pose,body.get("havenReturn"),traffic,updates)
                    if owner.get("planRev"):
                        self.exit.meter(pilot,owner,pose,body,traffic,updates)
                    if owner.get('pierRev') and pose and pose["frame"]=="haven":
                        updates['pierFlow']=self.exit.flow()
                        updates['pierStay']=self.exit.stay(
                            [(key,other) for key,other in self.sessions.items() if now-other["at"]<=self.timeout],
                            self.quay.watch.berth if self.quay else lambda key:"berth")
                if "helmSeat" in body:
                    seated=not self.quay.watch.active(pilot)
                if encoded != owner["saved"]:
                    self.db.execute("INSERT OR REPLACE INTO pilots VALUES (?,?)", (pilot, encoded))
                clearance = self.berths.advance(pilot,pose,(other["pose"] for other in others))
                if self.quay:
                    self.quay.watch.heartbeat(pilot,self.quay.dock(pose,clearance),pose,body.get("work"),clearance)
                    if "cart" in body:
                        cart=self.cart_at_pad(pilot,pose,clearance,body["cart"])
                if self.quay and ("landed" in body or (body.get("board") is True and "quayOrder" not in body)):
                    dock=self.quay.dock(pose,clearance)
                    if dock:
                        turn=self.quay.advance()
                        if "landed" in body:
                            mark=self.quay.landed(pilot,dock,body["landed"])
                            if mark is not None:
                                updates["receipt"]=body["landed"]["receipt"]
                                updates["landed"]=mark
                        if body.get("board") is True:
                            updates["board"]=self.quay.snapshot(pilot,dock,turn,body.get("arrivals"))
                if self.quay and self.quay.depot and pose and "quayOrder" not in body:
                    # The active frame owns the scene. A legacy boolean asks for
                    # the quarry only. No cross-port query or client rack data.
                    site,view=pose["frame"],body.get("apronView")
                    if ((site=="mine_surface" and view is True) or
                            (site=="haven" and view=="haven")):
                        updates["apronView"]=self.quay.depot.apron(pilot,self.quay.advance(),site)
                        if site == "haven" and body.get("pressView") is True:
                            hall = updates["apronView"]
                            if hall["depot"]["online"]:
                                hall["press"] = self.quay.relief.press(hall["shift"])
        except sqlite3.Error:
            if grouped:
                raise
            if self.quay:
                if previous is None:
                    self.quay.watch.live.pop(pilot, None)
                else:
                    self.quay.watch.live[pilot] = previous
            return 503, {"error": "quay-storage" if self.quay else "lane-storage"}
        if self.quay and isinstance(body.get("quayOrder"),dict):
            payload=body["quayOrder"]
            code,ack=self.quay.request(pilot,pose,clearance,"/v1/lane/quay/order",payload)
            if "board" in ack:
                updates["board"]=ack.pop("board")
            if code<500:
                updates["quayAck"]=dict(ack,op=payload.get("op"))
        if "homePier" in updates:owner["pier"]=updates["homePier"]
        owner["saved"] = encoded
        now = time.monotonic()
        if owner.get("exitRev") and pose:
            phase=updates.get("havenExit",{}).get("phase")
            at_haven=pose["frame"]=="haven" and pose["flight"]["dock"]=="haven"
            owner["outward"]=self.exit.outward(owner,pose,phase)
            owner.update(atGate=at_haven,usingGate=phase=="clearing")
        owner.update(seq=seq, at=now, pose=pose, cart=cart)
        # Paired seats use the existing, ungrouped ordered lane only. Never
        # expose control changes until position acceptance and commit.
        if "helmSeat" in body:
            updates["helmSeat"]=self.seat.pulse(self.sessions,pilot,owner,body["helmSeat"],
                                               seated, time.monotonic())
        # Berths see all real traffic. Rendering only gets nearby ships in
        # this coordinate frame, never a coincident point in another system.
        candidates=[]
        # A pilot looking through their own closed bay can see the public
        # throat. Other docked crews are in their own berths, never peers.
        window=bool(owner.get("exitRev") and pose and pose["frame"]=="haven" and pose["flight"]["dock"]=="haven")
        for key, other in list(self.sessions.items()):
            if key==pilot:continue
            age=now-other["at"]
            if age>300 and not grouped:
                if self.quay:self.quay.watch.live.pop(key,None)
                del self.sessions[key]
                continue
            remote=other["pose"]
            if (not remote or not pose or age>self.timeout or
                not remote["visible"] or not (pose["visible"] or window) or remote["frame"]!=pose["frame"]):
                continue
            if pose["frame"]=="haven" and (owner.get("pierRev") or other.get("pierRev")):
                remote=self.exit.relative(owner,other,remote)
            dist=math.dist(remote["pos"],pose["pos"])
            if dist>self.radius or (window and (dist<34 or remote["flight"]["dock"])):continue
            hull=remote.get("vessel","kestrel_k01")
            if hull!="kestrel_k01" and not owner["hulls"]:continue
            candidates.append((dist,key,other,remote,hull))
        if self.quay and self.quay.depot:
            candidates=self.quay.depot.visible(owner,pose,candidates)
        peers=[]
        for dist,key,other,remote,hull in candidates:
            peer={**{k: remote[k] for k in ("pos", "q", "frame", "speed")}, "id": key[:20]}
            # Only the age of this visible pose, measured by one monotonic clock.
            # Do not use a sender's timestamp or alter the pose, priority or range.
            if (type(body.get("sightRev")) is int and body["sightRev"]==1
                    and not pose["flight"]["dock"] and not remote["flight"]["dock"]
                    and 0. <= now-other["at"] <= .42 and remote["speed"] <= 240.):
                peer["seenMs426"]=round((now-other["at"])*1000)
            if owner["hulls"]:
                peer["vessel"]=hull
                if hull=="kestrel_k01" and type(remote.get("legDown")) is bool:
                    # Same close-range actuator command as the pilot's hull.
                    # It never grants clearance, custody or permission to load.
                    peer["legDown"]=remote["legDown"]
                if hull=="kestrel_k01" and "apron" in remote:
                    peer["apron"]=remote["apron"]
                if hull=="kestrel_k01" and "thrust" in remote and now-other["at"]<=1.0:
                    peer["thrust"]=remote["thrust"]
                if hull=="snowowl_c03":
                    peer["motion"]=remote["motion"]
                if (owner["carts"] and other["cart"] and pose["frame"]==remote["frame"]=="mine_surface"
                        and dist<=120):
                    peer["cart"]=list(other["cart"])
            peers.append(peer)
        return 200, dict(seq=seq, peers=peers, clearance=clearance, **updates)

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
