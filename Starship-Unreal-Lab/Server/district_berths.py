"""Public arrival shelf, adapted from the FRONTIER-BERTH-14 replay.

Only the outer reservation expires. A positive server acknowledgement locks the
final approach before an automatic pilot may cross the inner 80 m boundary.
Berths is still authoritative for geometry, contact and takeoff. Called within
the same transaction as the position report, never from a background timer.
"""
import secrets

from lane_berths import Berths, OFFSETS, PAD
import quay_stock as qs

MINE = "mine_surface"
GRACE = 45
RESTART = 30
ACTIVE = 6


class DistrictBerths(Berths):
    def __init__(self, db, clock):
        super().__init__(db)
        self.clock = clock
        self.boot_at = clock()
        db.execute("""CREATE TABLE IF NOT EXISTS district_arrivals(
            serial INTEGER PRIMARY KEY, voyage TEXT UNIQUE NOT NULL,
            seen REAL NOT NULL, final INTEGER NOT NULL DEFAULT 0)""")
        # A recalled approach is history, never another reservation. The pilot
        # can learn which number they lost even after a restart.
        db.execute("""CREATE TABLE IF NOT EXISTS district_recalled(
            voyage TEXT PRIMARY KEY, berth TEXT NOT NULL CHECK(berth IN ('01','02')))""")
        # An unknown legacy reservation is never evidence of a clear approach.
        db.execute("""INSERT OR IGNORE INTO district_arrivals(voyage,seen,final)
            SELECT voyage,?,1 FROM lane_voyages WHERE phase='assigned'""",(self.boot_at,))

        db.execute("""CREATE TABLE IF NOT EXISTS district_tracks(
            voyage TEXT PRIMARY KEY, slot INTEGER NOT NULL UNIQUE CHECK(slot BETWEEN 1 AND 512))""")
        db.execute("""CREATE TABLE IF NOT EXISTS district_climb(
            voyage TEXT PRIMARY KEY, seen REAL NOT NULL)""")

    def free_pads(self,traffic):
        # A legacy surface save can have real landing gear on a pad and
        # no row in lane_voyages. It still occupies the same physical volume.
        traffic=tuple(traffic)
        pads=super().free_pads(traffic)
        for other in traffic:
            flight=other["flight"]
            if other["frame"]!=MINE or flight["dock"]!=MINE or flight.get("stellar_transfer"):continue
            x,y,z=(a-b for a,b in zip(flight["pos"],PAD))
            if -6<=y<=154 and abs(x)<34:
                pads=[k for k in pads if abs(z-OFFSETS[k])>=34]
        return pads

    # A flight owns one outer fix for the whole approach. Queue rank may
    # change; the fix must not. In local metres Y is up. Final and launch
    # share the middle line; waiting ships never use it.
    @staticmethod
    def fix(slot):
        if type(slot) is not int or not 1<=slot<=512:
            raise ValueError("stone-fix")
        return (-56 if slot%2 else 56,120,300+64*((slot-1)//2))

    def _file(self, v):
        if self._slot(v["voyage"]):return
        used={r[0] for r in self.db.execute("SELECT slot FROM district_tracks")}
        slot=next((i for i in range(1,513) if i not in used),None)
        if slot is not None:
            self.db.execute("INSERT INTO district_tracks VALUES(?,?)",(v["voyage"],slot))

    def _slot(self,voyage):
        r=self.db.execute("SELECT slot FROM district_tracks WHERE voyage=?",(voyage,)).fetchone()
        return r[0] if r else 0

    def _crossing(self, voyage, traffic, now):
        # A missed packet cannot release an approach. The descent record
        # proves the entire hull is below the shared 120 m centre line.
        if self.db.execute("""SELECT 1 FROM lane_voyages v WHERE phase='assigned'
                    AND voyage<>? AND NOT EXISTS(SELECT 1 FROM lane_descent d
                    WHERE d.voyage=v.voyage)""",(voyage,)).fetchone():return True
        if self.db.execute("""SELECT 1 FROM district_climb WHERE voyage<>? AND seen>=?""",
                           (voyage,now-ACTIVE)).fetchone():return True
        for other in traffic:
            f=other["flight"]
            if other["frame"]!=MINE or f["dock"] or f.get("stellar_transfer"):continue
            dx,dy,dz=(a-b for a,b in zip(f["pos"],PAD))
            if abs(dx)<36 and 78<=dy<=164 and -60<=dz<=16750:return True
        return False

    def _depart_in_transfer(self,v,pose):
        # A fast pilot can start the jump on the very frame that crosses
        # release height. Its initial local position is then frozen in both
        # the flight and the route, even though the ship moved in the world.
        # A bare transfer flag, or somebody else's pad, cannot free a berth.
        f=pose["flight"]
        hop=f.get("stellar_transfer")
        if (pose["frame"]!=MINE or f["dock"] or not isinstance(hop,dict)
                or hop.get("running") is not True or not v.get("launchReady")):return False
        path=hop.get("path")
        if not isinstance(path,dict):return False
        local=[a-b for a,b in zip(f["pos"],PAD)]
        x,y,z=local
        if abs(x)>.5 or abs(z-v["offsetZ"])>.5 or not 119.98<=y<=121:return False
        for rec in (hop,path.get("source")):
            if (not isinstance(rec,dict) or rec.get("kind")!="stellar-transfer" or
                    rec.get("origin")!=MINE or rec.get("destination")!="haven"):return False
            pt=rec.get("entry")
            if not isinstance(pt,list) or len(pt)!=3:return False
            if not all(type(a) in (float,int) and -1e6<=a<=1e6 and abs(a-b)<=.01 for a,b in zip(pt,local)):return False
        self.db.execute("UPDATE lane_voyages SET phase='released' WHERE voyage=? AND phase='docked'",(v["voyage"],))
        self._erase(v["voyage"])
        return True

    def _launch(self,v,pose,traffic):
        now=self.clock()
        uid=v["voyage"]
        f=pose["flight"]
        if pose["frame"]!=MINE or f.get("stellar_transfer") or f["dock"]:
            self.db.execute("DELETE FROM district_climb WHERE voyage=?",(uid,))
            return
        x,y,z=(a-b for a,b in zip(f["pos"],PAD))
        if abs(x)>2 or abs(z-v["offsetZ"])>2 or not -1<=y<=121:return
        self._sweep(now)
        self.db.execute("DELETE FROM district_climb WHERE seen<?",(now-ACTIVE,))
        if not self._crossing(uid,traffic,now):
            self.db.execute("""INSERT INTO district_climb VALUES(?,?)
                       ON CONFLICT(voyage) DO UPDATE SET seen=excluded.seen""",(uid,now))

    def _hold(self,v,pose,x,y,z):
        slot=self._slot(v["voyage"])
        if not slot:return False
        f=pose["flight"]
        if pose["frame"]!=MINE or f.get("stellar_transfer") or f["dock"]:return False
        sx,sy,sz=self.fix(slot)
        # Include only the swept lateral lane of this pilot. A stopped ship
        # may recapture it after the reservation expired, never another row.
        return -1<=x*(1 if sx>0 else -1)<=58 and abs(y-sy)<=2 and abs(z-sz)<=2

    def _erase(self,voyage):
        self.db.execute("DELETE FROM district_recalled WHERE voyage=?",(voyage,))
        self.db.execute("DELETE FROM district_tracks WHERE voyage=?",(voyage,))
        self.db.execute("DELETE FROM district_climb WHERE voyage=?",(voyage,))

    @staticmethod
    def matches(order,serial):
        return Berths.matches(order,serial) or order.startswith(f"BALLAST-{serial:03d}-")

    def cancel_unflown(self,pilot):
        # Only the unused empty passage can be superseded. A booked cargo
        # or a vessel already on its way remains owned by its original pilot.
        self.db.execute("""UPDATE lane_voyages SET phase='released' WHERE pilot=?
            AND phase='cleared' AND contract LIKE 'BALLAST-%'""",(pilot,))

    def request_passage(self,pilot,port,req,pose,quay):
        # FRONTIER-PASSAGE-17. Bind this request to the pose accepted in
        # this transaction, not the last packet of a previous connection.
        if port!="haven":raise qs.ForbiddenError("haven-only")
        if set(req)!={"port","kind","serial"}:raise qs.InvalidInputError("ballast-fields")
        serial=req["serial"]
        if type(serial) is not int or not 1<=serial<=999999999:raise qs.InvalidInputError("serial")
        if not pose or pose["serial"]!=serial or pose["stage"] not in ("available","settled"):
            raise qs.ConflictError("not-free")
        if self.db.execute("SELECT 1 FROM quay_cargo WHERE pilot=? AND phase!='done'",(pilot,)).fetchone():
            raise qs.ConflictError("active-cargo")
        if self.db.execute("SELECT 1 FROM freight_orders WHERE pilot_id=? AND status!='delivered'",(pilot,)).fetchone():
            raise qs.ConflictError("active-order")
        if quay.watch.is_helper(pilot):raise qs.ConflictError("on-watch")
        if self.current(pilot):raise qs.ConflictError("active-voyage")
        order=f"BALLAST-{serial:03d}-{secrets.token_hex(4)}"
        self.clear(pilot,order)
        return dict(cleared=True,order=order,serial=serial,target=MINE,
                    ballast=True,clearance=self.current(pilot))

    def current(self, pilot):
        v = super().current(pilot)
        if v and v["order"].startswith("BALLAST-"):
            v["ballast"]=True
            v["serial"]=int(v["order"].split("-")[1])
        if v:
            slot=self._slot(v["voyage"])
            if slot:v["approachSlot"]=slot
            if v["phase"]=="docked":
                # The flight deck can name a departing pad only while its
                # aircraft actually owns the common climb. Never publish IDs.
                active=self.db.execute("""SELECT c.voyage,l.berth FROM district_climb c
                         JOIN lane_voyages l ON c.voyage=l.voyage
                         WHERE c.seen>=? ORDER BY c.seen DESC,c.voyage""",
                         (self.clock()-ACTIVE,)).fetchall()
                v["launchReady"]=any(uid==v["voyage"] for uid,_ in active)
                if not v["launchReady"] and len(active)==1 and active[0][1]:
                    v["departingPad"]=active[0][1]
        if not v or v["phase"] not in ("approach","assigned"):return v
        if v["phase"]=="approach":
            old=self.db.execute("SELECT berth FROM district_recalled WHERE voyage=?",(v["voyage"],)).fetchone()
            if old:
                v["lostPad"]=old[0]
                v["taken"]=bool(self.db.execute("""SELECT 1 FROM lane_voyages
                    WHERE phase IN ('assigned','docked') AND berth=?""",old).fetchone())
        row=self.db.execute("SELECT serial,seen,final FROM district_arrivals WHERE voyage=?",
                            (v["voyage"],)).fetchone()
        if v["phase"]=="assigned":
            v["locked"]=bool(row and row[2])
        elif row and row[1]>=self.clock()-ACTIVE:
            v["queue"]=1+self.db.execute("""SELECT count(*) FROM district_arrivals a
                JOIN lane_voyages v ON v.voyage=a.voyage
                WHERE v.phase='approach' AND a.serial<? AND a.seen>=?""",
                (row[0],self.clock()-ACTIVE)).fetchone()[0]
        return v

    def _drop(self, voyage):
        self.db.execute("DELETE FROM district_arrivals WHERE voyage=?",(voyage,))

    def _release(self, voyage):
        self.db.execute("""UPDATE lane_voyages SET phase='approach',berth=NULL
                         WHERE voyage=? AND phase='assigned'""",(voyage,))
        self._drop(voyage)

    def _sweep(self, now):
        # The aircraft that were actually on final or already unloading retain
        # the physical pad, even when every process on the station is restarted.
        if now-self.boot_at<RESTART:return
        rows=self.db.execute("""SELECT a.voyage FROM district_arrivals a JOIN lane_voyages v
             ON v.voyage=a.voyage WHERE v.phase='assigned' AND a.final=0 AND a.seen<=?
             AND NOT EXISTS(SELECT 1 FROM lane_descent d WHERE d.voyage=a.voyage)""",
             (now-GRACE,)).fetchall()
        for (voyage,) in rows:
            self.db.execute("""INSERT OR REPLACE INTO district_recalled(voyage,berth)
                SELECT voyage,berth FROM lane_voyages
                WHERE voyage=? AND berth IN ('01','02')""",(voyage,))
            self._release(voyage)

    def advance(self, pilot, pose, traffic=()):
        v=super().current(pilot)
        if (v and v["phase"]=="cleared" and v["order"].startswith("BALLAST-")
                and pose and pose.get("cancel_passage") is True and pose["frame"]=="haven"
                and pose["flight"]["dock"]=="haven" and not pose["flight"].get("stellar_transfer")):
            self.cancel_unflown(pilot)
            return self.current(pilot)
        if not v or not pose:return self.current(pilot)
        traffic=tuple(traffic)
        marked=type(pose.get("approachRev")) is int and pose["approachRev"]==1
        # All physical departures occupy the climb. Only a negotiated
        # transfer with a matching route may also release its old pad.
        if v["phase"]=="docked":
            if marked and pose["flight"].get("stellar_transfer") and self._depart_in_transfer(self.current(pilot),pose):
                return None
            self._launch(v,pose,traffic)
        if (v["phase"] not in ("in-transit","approach","assigned")
                or not self.matches(v["order"],pose["serial"])):
            state=super().advance(pilot,pose,traffic)
            if state is None:
                self._erase(v["voyage"])
                return None
            # File before the client picks its transfer path. Saves which
            # already contain an old flight must keep the old canonical exit.
            if state["phase"]=="departed" and marked and pose["frame"]=="haven" and not pose["flight"].get("stellar_transfer"):
                self._file(state)
            return self.current(pilot)
        f=pose["flight"]
        mine=pose["frame"]==MINE and not f.get("stellar_transfer")
        x,y,z=(a-b for a,b in zip(f["pos"],PAD))
        voyage=v["voyage"]
        now=self.clock()
        if mine and marked and not f["dock"] and v["phase"]!="assigned":
            # Nobody saw it leave, so no shelf was filed. The middle line is no
            # place to wait: it shuts out everybody else.
            self._file(v)
        slot=self._slot(voyage)
        if v["phase"]=="assigned":
            # An older order or a reconnect packet cannot cancel a descent.
            away=not mine or (not f["dock"] and y>=114 and
                              (abs(x)>90 or z < -40 or z>(self.fix(slot)[2]+60 if slot else 420) or y>160))
            if away and not v["descent"]:
                self._release(voyage)
                return self.current(pilot)
        else:
            if not (self._hold(v,pose,x,y,z) if slot else self.corridor(f,mine,x,y,z)):
                if v["phase"]=="approach":self._drop(voyage)
                # The base record lacks the filing and the ballast signature.
                # Every pre-arrival packet reaches the flight computer too.
                return self.current(pilot)
            if v["phase"]=="in-transit":
                self.db.execute("UPDATE lane_voyages SET phase='approach' WHERE voyage=?",(voyage,))
            self._sweep(now)
            # Re-enter at the tail after abandoning the queue. A brief gap in
            # packets preserves the ticket. Serial is independent of poll rate.
            self.db.execute("DELETE FROM district_arrivals WHERE voyage=? AND seen<?",
                            (voyage,now-ACTIVE))
            self.db.execute("""INSERT INTO district_arrivals(voyage,seen) VALUES(?,?)
                ON CONFLICT(voyage) DO UPDATE SET seen=excluded.seen""",(voyage,now))
            waiting=self.current(pilot)
            pads=self.free_pads(traffic)
            if waiting["queue"]>len(pads):return waiting
            if slot:
                if waiting["queue"]!=1 or self._crossing(voyage,traffic,now):return waiting
                self.db.execute("""UPDATE lane_voyages SET phase='assigned',berth=?
                                   WHERE voyage=? AND phase='approach'""",(pads[0],voyage))
                return self.current(pilot)
        state=super().advance(pilot,pose,traffic)
        if state["phase"]=="assigned":
            # The lock is sticky, including the interval above the pad where
            # the older 60m landing sample does not yet exist.
            final=mine and (y<114 or abs(z-OFFSETS[state["berth"]])<=118 or (slot>0 and abs(x)<52))
            self.db.execute("UPDATE district_arrivals SET seen=?,final=max(final,?) WHERE voyage=?",
                            (now,int(bool(final)),voyage))
            return self.current(pilot)
        if state["phase"]!="approach":self._drop(voyage)
        if state["phase"]=="docked":
            self._erase(voyage)
            return self.current(pilot)
        return state
