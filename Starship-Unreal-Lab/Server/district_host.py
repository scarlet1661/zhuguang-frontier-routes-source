"""Persistent invited star system. Independent of any particular pilot or UE process.
The private pair and offline profiles stay separate. No network on module import.
"""
from concurrent.futures import ThreadPoolExecutor, wait
from contextlib import contextmanager
import hmac
import math
import secrets
import sqlite3
import threading
import time

from district import Depot
from district_berths import DistrictBerths
from district_channel import HavenExit, docked
from relief import Relief
from baton import Baton
from freight_lane import FreightLane
from private_room import Host, RoomError, ID, address, invitation, service, PATHS, JOIN, STORAGE


class DistrictLane(FreightLane):
    _pulse_fields=frozenset(("session","seq","pose","work","havenExit","havenReturn","hail","divertPier","sightRev"))

    # Position and its accompanying views share the same transaction.
    _line_fields=_pulse_fields|{"apronView","pressView","board"}
    patience=1.1  # client TLS timeout remains 1.45 s

    def __init__(self, database, *, clock=time.time):
        super().__init__(database, joint=True, clock=clock)
        self.lock=threading.RLock()
        self.returning={}
        self._pending_lock=threading.Lock()
        self._arrivals=[]
        try:
            if self.db.execute("SELECT 1 FROM sqlite_master WHERE name='private_room'").fetchone():
                raise RoomError("private-world")
            mode=self.db.execute("PRAGMA journal_mode=WAL").fetchone()[0]
            if mode!="wal" and not (mode=="memory" and str(database)==":memory:"):
                raise RoomError("world-journal")
            self.db.execute("PRAGMA synchronous=FULL")
            with self.db:
                self.db.execute("CREATE INDEX IF NOT EXISTS district_voyages_active ON lane_voyages(pilot) WHERE phase!='released'")
                self.db.execute("CREATE INDEX IF NOT EXISTS district_voyages_assigned ON lane_voyages(voyage) WHERE phase='assigned'")
                self.db.execute("CREATE TABLE IF NOT EXISTS district_world(id INTEGER PRIMARY KEY CHECK(id=1),"
                                " world TEXT NOT NULL, salt BLOB NOT NULL)")
                self.db.execute("INSERT OR IGNORE INTO district_world VALUES(1,?,?)",
                                (secrets.token_hex(16),secrets.token_bytes(32)))
                self.world, self._salt = self.db.execute("SELECT world,salt FROM district_world WHERE id=1").fetchone()
                if not ID.fullmatch(self.world) or not isinstance(self._salt,bytes) or len(self._salt)!=32:
                    raise RoomError("world")
                self.quay.depot=Depot(self.quay,self)
                self.quay.relief=Relief(self.quay)
                self.quay.baton=Baton(self.quay,self)
                self.exit=HavenExit(self.db,clock)
                self.berths=DistrictBerths(self.db,clock)
                self.quay.passage=self.berths
        except BaseException:
            self.db.close()
            raise
        self._writer=ThreadPoolExecutor(max_workers=1,thread_name_prefix="district")
        self._line_lock=threading.Lock()
        self._limit=4*DistrictHost.client_slots
        self._queued=0
        self._closing=False
        self._tail=None

    def ask(self,path,data,credential):
        """One ordered writer. Never report success before FULL commit."""
        pilot=self.receipts.pilot_id(credential)
        grouped=(pilot and path=="/v1/lane/position" and isinstance(data,dict)
                 and {"session","seq","pose"}<=data.keys()<=self._line_fields)
        with self._line_lock:
            # A saving reply leaves work pending. Bound the backlog even if
            # every open connection tries again during a long disk stall.
            if self._queued>=self._limit or self._closing:
                return 503,{"error":"quay-busy"}
            if grouped:
                ticket=[pilot,data,None]
                if self._tail is None:
                    batch=[ticket]
                    job=self._writer.submit(self._write,batch,None)
                    self._tail=(batch,job)
                else:
                    batch,job=self._tail
                    batch.append(ticket)
            else:
                # An order, login or crew action always separates two batches.
                # Later positions cannot pass it while the writer is blocked.
                self._tail=None
                job=self._writer.submit(self._write,None,(path,data,credential))
            self._queued+=1
        # A wait timeout says nothing about the outcome. Do not catch a
        # TimeoutError raised by the operation itself as an in-progress save.
        if not wait((job,),timeout=self.patience).done:
            return 503,{"error":"quay-saving"}
        result=job.result()
        return ticket[2] if grouped else result

    def _write(self,batch,call):
        try:
            if batch is None:
                return self.handle(*call)
            with self.lock:
                with self._line_lock:
                    if self._tail is not None and self._tail[0] is batch:
                        self._tail=None
                self._checkpoint(batch)
        finally:
            with self._line_lock:
                self._queued-=1 if batch is None else len(batch)

    def close(self):
        # The last caller may have disconnected with a write still in progress.
        with self._line_lock:
            self._closing=True
        self._writer.shutdown(wait=True)
        self.db.close()

    def _position(self,pilot,owner,body,*,grouped=False):
        # Ephemeral running lights. A wave never changes right of way, the
        # other ship, the saved pose or any payment. Session keys stay local.
        if "hail" in body and (body["hail"] is not True or not owner.get("lampRev")):
            return 400,{"error":"bad-hail"}
        status,reply=super()._position(pilot,owner,body,grouped=grouped)
        if status!=200 or not owner.get("lampRev"):return status,reply
        now=owner["at"]
        def airborne(p):
            return (p and p["visible"] and p["flight"]["dock"]==""
                    and p.get("vessel")=="kestrel_k01"
                    and p["frame"] in ("haven","mine_surface"))
        pose=owner["pose"]
        if not airborne(pose):
            owner.pop("beam",None)
            return status,reply
        here=pose["frame"]
        if owner.get("beam") and owner["beam"][0]!=here:owner.pop("beam")
        wanted={p["id"]:p for p in reply["peers"]}
        listeners=set()
        if wanted:
            for key,other in self.sessions.items():
                peer=wanted.get(key[:20])
                if (peer is None or not other.get("lampRev") or now-other["at"]>1.
                        or not airborne(other["pose"]) or other["pose"]["frame"]!=here
                        or math.dist(pose["pos"],peer["pos"])>300.):continue
                listeners.add(other["session"])
                peer["canHail"]=True
                signal=other.get("beam")
                if signal and signal[0]==here and owner["session"] in signal[2]:
                    age=now-signal[1]
                    if 0<=age<1.7:
                        peer["lampMs"]=int(age*1000)
        if listeners:
            if body.get("hail") and now>=owner.get("nextHail",-1.):
                owner["beam"]=(here,now,frozenset(listeners))
                owner["nextHail"]=now+8.
            reply["lampReadyMs"]=max(0,math.ceil((owner.get("nextHail",now)-now)*1000))
        return status,reply

    def _arrive(self,pilot,data):
        # Drain only those reports which have already queued for the writer.
        # We never sleep to fill a batch or wait on the next network read.
        ticket=[pilot,data,None]
        with self._pending_lock:
            self._arrivals.append(ticket)
        with self.lock:
            if ticket[2] is None:
                with self._pending_lock:
                    batch,self._arrivals=self._arrivals,[]
                self._checkpoint(batch)
            return ticket[2]

    def _checkpoint(self,batch):
        # Replies stay behind the lane lock until FULL commit. _position updates
        # only its own session (replacing contacts), and replaces one live tuple.
        # Berth assignments and cargo handoff writes share the same SQL tx.
        if self.seat.pairs:self.seat.expire(self.sessions,time.monotonic())
        before={}
        live=self.quay.watch.live
        try:
            with self.db:
                for ticket in batch:
                    pilot,data,_=ticket
                    owner=self.sessions.get(pilot)
                    if not owner:
                        ticket[2]=(410,{"error":"session-expired"})
                    elif owner["session"]!=data["session"]:
                        ticket[2]=(409,{"error":"session-replaced"})
                    else:
                        if pilot not in before:
                            before[pilot]=(owner.copy(),live.get(pilot))
                        ticket[2]=self._position(pilot,owner,data,grouped=True)
        except BaseException as failure:
            for pilot,(snapshot,reading) in before.items():
                self.sessions[pilot]=snapshot
                if reading is None:
                    live.pop(pilot,None)
                else:
                    live[pilot]=reading
            for ticket in batch:
                ticket[2]=(503,{"error":"quay-storage"})
            if not isinstance(failure,sqlite3.Error):
                raise
            return
        # Expiry must not evict unrelated pilots if the transaction rolled back.
        cutoff=time.monotonic()-300
        for key in [k for k,v in self.sessions.items() if v["at"]<cutoff]:
            live.pop(key,None)
            del self.sessions[key]

    def handle(self,path,data,credential):
        if (path=="/v1/lane/position" and isinstance(data,dict)
                and {"session","seq","pose"}<=data.keys()<=self._pulse_fields):
            pilot=self.receipts.pilot_id(credential)
            if not pilot:return 401,{"error":"pilot-credential"}
            return self._arrive(pilot,data)
        if path not in (STORAGE,JOIN):
            return super().handle(path,data,credential)
        pilot=self.receipts.pilot_id(credential)
        if not pilot:return 401,{"error":"pilot-credential"}
        if not isinstance(data,dict):return 400,{"error":"invalid-visit"}
        # The same lock covers arrivals, orders, a second login and the instant
        # the departing pilot ceases to be visible to the other ships.
        with self.lock:
            try:
                v=self.berths.current(pilot)
                if path==STORAGE:
                    return self._stay(pilot,v,data)
                if v and v["phase"]=="stowed":
                    return 409,{"error":"reclaim-first"}
                if data.get("quay")!=1:
                    return 409,{"error":"quay-client-required"}
                if "pierRev" in data and not all(type(data.get(k)) is int and data[k]==1
                        for k in ("pierRev","exitRev","returnRev","fixRev","hulls")):
                    return 400,{"error":"invalid-pier-version"}
                multi="pierRev" in data
                with self.db:
                    pier=self.exit.address(pilot,multi,self.sessions,self.timeout)
                # Never replace the existing pilot's session with a client
                # unable to reconstruct its saved local axes.
                if not multi and pier!=1:
                    return 409,{"error":"pier-client-required"}
                reply=super().handle(path,data,credential)
                if reply[0]==200:
                    self.returning.pop(pilot,None)
                    if multi:
                        self.sessions[pilot].update(pierRev=1,pier=pier)
                        reply[1].update(pierRev=1,homePier=pier)
                        if type(data.get('planRev')) is int and data['planRev']==1:
                            self.sessions[pilot]["planRev"]=reply[1]["planRev"]=1
                    if type(data.get("lampRev")) is int and data["lampRev"]==1 and self.sessions[pilot]["hulls"]:
                        self.sessions[pilot]["lampRev"]=reply[1]["lampRev"]=1
                    if type(data.get('exitRev')) is int and data['exitRev']==1:
                        owner=self.sessions[pilot]
                        previous=reply[1].get('checkpoint')
                        owner.update(exitRev=1,atGate=docked(previous),usingGate=True)
                        reply[1]["exitRev"]=1
                        if type(data.get("returnRev")) is int and data["returnRev"]==1:
                            owner["returnRev"]=1
                            reply[1]["returnRev"]=1
                            leasing=type(data.get("fixRev")) is int and data["fixRev"]==1
                            if leasing:
                                owner["fixRev"]=reply[1]["fixRev"]=1
                            elif self.exit.return_file(pilot):
                                # 281 may sign the returned fix straight from
                                # join, before the first position arrives.
                                with self.db:
                                    self.db.execute("UPDATE district_home_fix SET expires=NULL WHERE pilot=?",(pilot,))
                            ticket=self.exit.filing(pilot,leasing)
                            if ticket:reply[1]["havenReturn"]=ticket
                return reply
            except sqlite3.Error:
                return 503,{"error":"lane-storage"}

    def _can_store(self,pilot,v,session):
        pose=session["pose"]
        if (self.quay.dock(pose,v)!="mine_surface" or pose.get("parkable") is not True
                or pose.get("stage") not in ("available","settled")
                # PublicStroke preserves this stationary 8 U tray for late
                # arrivals after the truck has returned. Phase 3 still moves.
                or session["cart"] not in (None,[0,0,4,0])
                or self.quay.watch.active(pilot) or v.get("launchReady")):
            return False
        # The inbound order may already have paid out while its cart is still
        # unloading. The money receipt alone cannot close a physical visit.
        for table in ("quay_cargo WHERE pilot=? AND phase!='done'",
                      "freight_orders WHERE pilot_id=? AND status!='delivered'"):
            if self.db.execute("SELECT 1 FROM "+table,(pilot,)).fetchone():return False
        return not self.db.execute("""SELECT 1 FROM tickets JOIN quay_moving USING(ticket)
            WHERE pilot IN (?,?)""",(pilot+"@mine_surface",pilot+"@haven")).fetchone()

    def _stay(self,pilot,v,data):
        # Only the sector launcher uses this endpoint. It is absent from the UE
        # gateway, private pair and offline game. A timeout is never a checkout.
        def clear(pad):
            now=time.monotonic()
            traffic=(s["pose"] for k,s in self.sessions.items() if k!=pilot and s["pose"]
                     and now-s["at"]<=self.timeout)
            return pad in self.berths.free_pads(traffic)
        if data=={"action":"inspect"}:
            # No heartbeat, lease extension or queue change on the start screen.
            if not v:return 200,{"state":"none"}
            phase=v["phase"]
            if phase=="approach" and v.get("lostPad"):
                return 200,dict(state="taken" if v["taken"] else "expired",
                                berth=v["lostPad"],voyage=v["voyage"])
            if phase not in ("stowed","docked","assigned"):return 200,{"state":"none"}
            pad=v["berth"]
            if phase=="stowed":state="ready" if clear(pad) else "busy"
            elif phase=="docked":state="held"
            else:state="final" if v.get("locked") or v.get("descent") else "approach"
            return 200,dict(state=state,berth=pad,voyage=v["voyage"])
        claim=data.get("action")=="claim" and set(data)=={"action","voyage","berth"}
        if claim and (not v or v["phase"]!="stowed" or v["voyage"]!=data["voyage"]
                      or v["berth"]!=data["berth"]):
            return 409,{"error":"visit-replaced"}
        if claim or data=={"action":"resume"}:
            if not v or v["phase"]!="stowed":return 200,{"restored":False}
            pad=v["berth"]
            if not clear(pad):
                return 409,{"error":"pad-busy","berth":pad}
            # Keep the old transform, voyage, ledger, cargo and avatar. Never
            # amend a local save to fit a different pad, even if that pad is free.
            token=secrets.token_hex(16)
            with self.db:
                self.db.execute("UPDATE lane_voyages SET phase='docked' WHERE voyage=? AND phase='stowed'",
                                (v["voyage"],))
            self.returning[pilot]=token
            return 200,{"restored":True,"berth":pad,"token":token}
        abort=data.get("action")=="cancel" and set(data)=={"action","token"}
        leave=data.get("action")=="exit" and set(data)=={"action","seq","session","voyage"}
        if not (abort or leave):return 400,{"error":"invalid-visit"}
        owner=self.sessions.get(pilot)
        if abort:
            # A failure before the first UE join may give back only the claim
            # made by this launch. Joining consumes the temporary claim.
            if (owner or not isinstance(data["token"],str) or not ID.fullmatch(data["token"])
                    or self.returning.get(pilot)!=data["token"]):
                return 409,{"error":"visit-replaced"}
        elif (not owner or owner["session"]!=data["session"]
              or type(data["seq"]) is not int or data["seq"]!=owner["seq"]
              or not v or v["voyage"]!=data["voyage"]):
            return 409,{"error":"visit-replaced"}
        if not v or v["phase"]!="docked" or not v["berth"]:
            return 409,{"error":"not-on-pad"}
        if leave and not self._can_store(pilot,v,owner):
            return 200,{"stored":False,"berth":v["berth"]}
        uid=v["voyage"]
        with self.db:
            # Preserve berth as the home address. Only 'assigned' and 'docked'
            # own a physical slot under the existing uniqueness constraint.
            self.db.execute("UPDATE lane_voyages SET phase='stowed' WHERE voyage=? AND phase='docked'",(uid,))
            self.berths._drop(uid)
            self.berths._erase(uid)
        self.returning.pop(pilot,None)
        self.sessions.pop(pilot,None)
        self.quay.watch.live.pop(pilot,None)
        return 200,{"stored":True,"berth":v["berth"]}

    def actor(self, credential):
        return hmac.digest(self._salt, b"Wayfarer/district/"+bytes.fromhex(credential), "sha256")[:16].hex()


class Residents:
    """All clients, including the operator's game, come through the same gateway."""
    quay = True
    quay_paths = PATHS | {STORAGE}
    guest = presence = None
    district = True

    def __init__(self,lane):
        self.lane, self.world = lane, lane.world

    @staticmethod
    def allows(key):
        return isinstance(key,str) and bool(ID.fullmatch(key))

    def handle(self,path,data,credential):
        if not self.allows(credential):return 403,{"error":"district-pilot"}
        return self.lane.ask(path,data,self.lane.actor(credential))


class DistrictHost(Host):
    request_queue_size = 24
    client_slots = 72   # TLS sockets, not a promise of game capacity


@contextmanager
def running(database,ip,revision,*,local=False):
    ip=address(ip,local)
    key=secrets.token_bytes(24)
    lane=DistrictLane(database)
    try:
        with service(DistrictHost(ip,Residents(lane),key,revision)) as port:
            yield lane,invitation(ip,port,key)
    finally:
        lane.close()
