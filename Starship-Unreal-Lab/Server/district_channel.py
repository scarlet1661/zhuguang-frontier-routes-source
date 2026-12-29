"""Haven traffic controller for the public sector, adapted from FRONTIER-PORT-24.

The ready grant, first undock, pilot checkpoint and Stone Ridge voyage change
share one transaction. A release is not an order, a cargo receipt or a peer
visibility mask. Coordinates here are catalogue metres, not system metres.
"""
import math
import secrets
import time
from lane_berths import PAD
from district_berths import DistrictBerths

HAVEN="haven"
WAIT=6
GRACE=15
RESTART=30
FILING=60
# At 55 m the C03 still has 16.85 m of body behind its origin. At 75 m
# even this hull is clear; reserve the opposing final before its ~125 m turn.
SEPARATION=75.
FINAL=160.
# The client waits 65 m out until the port has filed its arrival. A ship that
# left as the line broke has to be known again before that.
OUTSIDE=60.


def docked(pose):
    return bool(pose and pose["frame"]==HAVEN and pose["flight"]["dock"]==HAVEN
                and not pose["flight"].get("stellar_transfer"))


def local(pose):
    return bool(pose and pose["frame"]==HAVEN and not pose["flight"]["dock"]
                and not pose["flight"].get("stellar_transfer"))


class HavenExit:
    def __init__(self,db,clock):
        self.db,self.clock,self.boot=db,clock,clock()
        db.execute("""CREATE TABLE IF NOT EXISTS district_haven(
            line INTEGER PRIMARY KEY, pilot TEXT UNIQUE NOT NULL, session TEXT NOT NULL,
            request INTEGER NOT NULL, phase TEXT NOT NULL, hull TEXT NOT NULL,
            flight INTEGER NOT NULL, permit TEXT NOT NULL, seen REAL NOT NULL)""")
        # The calling transaction migrates a single-channel world in place.
        # Install the new constraints before removing the more restrictive
        # originals; a restart with three active finals must never rebuild them.
        if 'pier' not in {r[1] for r in db.execute("PRAGMA table_info(district_haven)")}:
            db.execute("ALTER TABLE district_haven ADD COLUMN pier INTEGER NOT NULL DEFAULT 1 CHECK(pier BETWEEN 1 AND 3)")
        columns={r[1] for r in db.execute("PRAGMA table_info(district_haven)")}
        for name,type_hint in (("wave","INTEGER"),("queued_at","REAL"),("passed","INTEGER NOT NULL DEFAULT 0")):
            if name not in columns:
                db.execute("ALTER TABLE district_haven ADD COLUMN "+name+" "+type_hint)
        db.execute("""CREATE TABLE IF NOT EXISTS district_address(
            pilot TEXT PRIMARY KEY, pier INTEGER NOT NULL CHECK(pier BETWEEN 1 AND 3))""")
        db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS district_mouth
          ON district_haven(pier) WHERE phase IN ('granted','clearing','final')""")
        db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS district_merge
          ON district_haven(pier) WHERE phase='joining'""")
        db.execute("CREATE INDEX IF NOT EXISTS district_line ON district_haven(pier,line)")
        for old in ('district_throat','district_gate_owner','district_outer_join'):
            db.execute("DROP INDEX IF EXISTS "+old)
        # The file outlives the gate reservation. Once the quantum path is
        # written a reconnect MUST NOT put that ship at another ship's fix.
        db.execute("""CREATE TABLE IF NOT EXISTS district_home_fix(
            pilot TEXT PRIMARY KEY, slot INTEGER UNIQUE NOT NULL CHECK(slot BETWEEN 1 AND 512),
            flight INTEGER NOT NULL,hull TEXT NOT NULL, expires REAL)""")
        # Earlier versions wrote the flight before sending any transfer
        # telemetry. NULL means the file is pinned, including on migration.
        if "expires" not in {r[1] for r in db.execute("PRAGMA table_info(district_home_fix)")}:
            db.execute("ALTER TABLE district_home_fix ADD COLUMN expires REAL")
        # Let go, and not seen in the berth since. Outlives session, permit and
        # gate entry, any of which may be gone before the first position arrives.
        db.execute("CREATE TABLE IF NOT EXISTS district_leave(pilot TEXT PRIMARY KEY,hull TEXT NOT NULL,flight INTEGER NOT NULL)")
        db.execute("INSERT OR IGNORE INTO district_leave SELECT pilot,hull,flight FROM district_haven WHERE phase='granted'")

    def address(self,pilot,enabled,active,timeout):
        """Return only the server's entrance. Once a checkpoint exists the
        saved local origin cannot be rotated to a more convenient exit."""
        row=self.db.execute("SELECT pier FROM district_address WHERE pilot=?",(pilot,)).fetchone()
        if row:return row[0]
        if not enabled:return 1
        assigned=1
        if not self.db.execute("""SELECT 1 FROM pilots WHERE id=?
                UNION ALL SELECT 1 FROM district_haven WHERE pilot=?
                UNION ALL SELECT 1 FROM district_home_fix WHERE pilot=? LIMIT 1""",
                (pilot,pilot,pilot)).fetchone():
            # Balance live seats, including clients that just negotiated the
            # protocol. Absent historical users do not monopolise a lane.
            count=[0,0,0]
            now=time.monotonic()
            for k,a in active.items():
                if k!=pilot and now-a["at"]<=timeout:count[a.get('pier',1)-1]+=1
            assigned=count.index(min(count))+1
        self.db.execute("INSERT INTO district_address VALUES(?,?)",(pilot,assigned))
        return assigned

    @staticmethod
    def relative(owner,other,pose):
        # Physical bay centres are at 0, -88 and -176 m along the port's
        # right vector (+system X). Never persist an observer-relative offset.
        dx=88*(owner.get('pier',1)-other.get('pier',1))
        if not dx or not pose or pose["frame"]!=HAVEN:return pose
        flight=pose["flight"]
        x,y,z=pose["pos"]
        u,v,w=flight["pos"]
        return {**pose,"pos":[x+dx,y,z],"flight":{**flight,"pos":[u+dx,v,w]}}

    def flow(self):
        # Appearance only. Do not broadcast grant, callsign or loaded goods.
        now=self.clock()
        flow=["idle"]*3
        for door,phase,seen in self.db.execute("""SELECT pier,phase,seen FROM district_haven
                WHERE phase IN ('granted','clearing','final')"""):
            if now-seen<=GRACE or now-self.boot<RESTART:
                flow[door-1]="in" if phase=="final" else "out"
        return flow

    def stay(self,crews,work):
        # Appearance only, like flow: one word per door for the berth behind
        # it. No callsign, hull, goods, head count or place in the queue.
        now=self.clock()
        leaving={pilot for pilot,phase,seen in self.db.execute("""SELECT pilot,phase,seen FROM district_haven
                WHERE phase IN ('queued','granted')""") if now-seen<=(WAIT if phase=="queued" else GRACE)}
        words=("empty","berth","load","ready")
        doors=[0]*3
        for pilot,crew in crews:
            if docked(crew["pose"]):
                i=crew.get('pier',1)-1
                doors[i]=max(doors[i],words.index("ready" if pilot in leaving else work(pilot)))
        return [words[n] for n in doors]

    def filing(self,pilot,leasing):
        rec=self.db.execute("SELECT slot,expires FROM district_home_fix WHERE pilot=?",(pilot,)).fetchone()
        if not rec:return None
        report=dict(slot=rec[0],phase="filed",queue=0)
        if leasing:report["locked"]=rec[1] is None
        return report

    # A lane number is permanent over a short reconnect. Only NEW requests
    # can join the preceding convoy, never at the expense of a clearance,
    # the first three, or a ship waiting longer than one assembly window.
    WINDOW = 24.
    MAX_PASS = 6
    DEPTH = 5
    FRONT = 3

    def _order(self,pier):
        return self.db.execute("""SELECT line,phase,COALESCE(wave,line),queued_at,passed
                FROM district_haven WHERE pier=? ORDER BY COALESCE(wave,line),line""",
                (pier,)).fetchall()

    def _book(self,pier,line,now):
        rows=self._order(pier)
        if not rows or rows[-1][0]!=line:raise RuntimeError('unexpected harbour order')
        stop=len(rows)-1
        if stop<self.DEPTH:return
        # All ships of one direction retain their filing order. This only
        # saves a change of direction behind an existing same-way group.
        incoming=rows[-1][1]=="holding"
        cut=stop
        while cut and (rows[cut-1][1] in ("holding","joining","final"))!=incoming:
            cut-=1
        if cut<self.FRONT or cut==stop:return
        movers=rows[cut:stop]
        if any(phase not in ("holding","queued") or arrived is None or
               not 0<=now-arrived<self.WINDOW or passed>=self.MAX_PASS
               for _,phase,_,arrived,passed in movers):return
        self.db.execute("UPDATE district_haven SET wave=? WHERE line=?",(rows[cut-1][2],line))
        self.db.executemany("UPDATE district_haven SET passed=passed+1 WHERE line=?",
                           [(other,)for other,*_ in movers])

    def _ahead(self,pier,line):
        return next(i for i,r in enumerate(self._order(pier)) if r[0]==line)

    def _band(self,pier,inbound,traffic,stop=None):
        """Time to the mouth, at normal speed, from the current manifest.
        No lease duration is used as a promise; turns, the first long row
        and the occupied stretch matter. Estimates never grant clearance."""
        plan=self.db.execute("""SELECT h.line,h.phase,h.session,f.slot,h.queued_at,h.passed FROM district_haven h
            LEFT JOIN district_home_fix f ON h.pilot=f.pilot
            WHERE h.pier=? ORDER BY COALESCE(h.wave,h.line),h.line""",(pier,))
        seconds=changes=0
        last=None
        reserve=0
        length=run=0
        for line,phase,session,slot,entered,passed in plan:
            if line==stop:
                # An open convoy immediately before our group can add up to
                # MAX_PASS - passed ships before its hard close. Only include
                # this on the high side while that order can still change.
                if (run>=self.FRONT and entered is not None
                        and 0<=self.clock()-entered<self.WINDOW):
                    reserve=(self.MAX_PASS-passed)*(4 if inbound else 10)
                break
            inc=phase in ('final','joining','holding')
            length+=1
            if inc!=inbound:run=length
            if last is not None and inc!=last:
                seconds+=4 if inc else 2
                changes+=1
            if inc:
                # The following ship has already closed to the 215 m stop.
                distance=215 if last or phase=="joining" else abs(self.fix(slot or 1)[2])+56
                speed=25
            else:
                distance,speed=SEPARATION,25
            if phase in ("clearing","final"):
                lead=next((v['pose'] for v in traffic if v["session"]==session),None)
                if local(lead):
                    x,y,z=lead['flight']['pos']
                    distance=abs(x)+abs(z) if inc else max(0,SEPARATION-abs(z))
            seconds+=max(2,2*math.ceil(distance/(speed*2)))
            last=inc
        if last is None:return {}
        if last!=inbound:
            seconds+=4 if inbound else 2
            changes+=1
        # One early report in each direction. On the late side allow a
        # missed update when pulling out, and one per traffic reversal.
        # The open-convoy tail is accounted separately on this side only.
        early=4+seconds*.05
        late=early+4+changes*2
        return dict(waitLow=int(max(0,seconds-early)//5)*5,
                    waitHigh=min(86400,5*math.ceil((seconds+late+reserve)/5)))

    def meter(self,pilot,owner,pose,body,traffic,updates):
        """A manual choice before pin, never a sideways warp at the threshold.
        Same transaction as the pose. Caller publishes the address on commit."""
        if not pose:return
        here=owner['pier']
        f=pose['flight']
        updates["homePier"]=here
        now=self.clock()
        for word in ("havenExit","havenReturn"):
            r=updates.get(word)
            if r and r.get("phase") in ("holding","queued") and r["queue"]:
                number=self.db.execute("SELECT line FROM district_haven WHERE pilot=?",(pilot,)).fetchone()
                if number:r.update(self._band(here,word=="havenReturn",traffic,number[0]))
        if (pose['frame']!='mine_surface' or f.get('stellar_transfer') or f.get('interstellar_transfer')
                or f['dock'] not in ('','mine_surface') or f['pos'][1]-PAD[1]>=119.98
                or body.get('havenReturn')=='pin'):return
        ticket=self.return_file(pilot)
        if ticket and self.filing(pilot,True)['locked']:return
        if self.db.execute("SELECT 1 FROM district_haven WHERE pilot=?",(pilot,)).fetchone():return
        self._prune(now,pilot)
        estimate=self._band(here,True,traffic)
        report=updates["havenPlan"]=dict(pier=here,**estimate)
        if not estimate:return
        # Do not advertise a door with a moving hull, a booked approach,
        # or any occupied centreline (including a manual, unqueued pilot).
        for other in sorted((g for g in (1,2,3) if g!=here),key=lambda g:abs(g-here)):
            if self.db.execute("SELECT 1 FROM district_haven WHERE pier=? LIMIT 1",(other,)).fetchone():continue
            if self.db.execute("""SELECT 1 FROM district_home_fix f JOIN district_address a
                ON a.pilot=f.pilot WHERE a.pier=? AND (f.expires IS NULL OR f.expires>?) LIMIT 1""",
                (other,now)).fetchone():continue
            if any(local(v["pose"]) and abs(v["pose"]["flight"]["pos"][0]+88*(other-v.get("pier",1)))<36
                   and abs(v["pose"]["flight"]["pos"][1])<36 for v in traffic):continue
            slot=self.next_fix(other)
            if not slot:continue
            report["alternate"]=other
            selected=body.get("divertPier")
            prior=owner.get('pose')
            if (type(selected)!=int or selected!=other or not prior or prior['frame']!='mine_surface'
                    or prior['serial']!=pose['serial'] or prior.get('vessel')!=pose.get('vessel')
                    or prior['flight'].get('stellar_transfer')):return
            if ticket:
                moved=self.db.execute("""UPDATE district_home_fix SET slot=? WHERE pilot=? AND slot=?
                     AND flight=? AND hull=? AND expires IS NOT NULL""",(slot,pilot,*ticket)).rowcount
                if not moved:return
                updates["havenReturn"]=self.filing(pilot,True)
            if self.db.execute("UPDATE district_address SET pier=? WHERE pilot=? AND pier=?",
                               (other,pilot,here)).rowcount!=1:
                raise sqlite3.IntegrityError("harbour address changed")
            updates.update(homePier=other,havenPlan=dict(pier=other))
            return

    def _prune(self,now,pilot):
        self.db.execute("""DELETE FROM district_haven
            WHERE phase IN ('queued','holding') AND seen<? AND pilot<>?""",(now-WAIT,pilot))
        if now-self.boot>=RESTART:
            self.db.execute("""DELETE FROM district_haven
                WHERE phase NOT IN ('queued','holding') AND seen<? AND pilot<>?""",
                (now-GRACE,pilot))

    @staticmethod
    def fix(slot):
        return (-56 if slot%2 else 56,0,-300-64*((slot-1)//2))

    def next_fix(self,pier):
        # Two opposed lateral fixes are fine behind a single lock. With 88 m
        # between locks, simultaneous turns can overlap by 24 m. Check the
        # whole transverse stroke against the other stroke in that 64 m row.
        taken=dict(self.db.execute("""SELECT r.slot,COALESCE(a.pier,1)
             FROM district_home_fix r LEFT JOIN district_address a ON a.pilot=r.pilot"""))
        def span(n,gate):
            x=-88*(gate-1)
            return sorted((x,x+self.fix(n)[0]))
        for slot in range(1,513):
            if slot in taken:continue
            mate=slot+1 if slot%2 else slot-1
            other=taken.get(mate)
            if other and other!=pier:
                a,b=span(slot,pier)
                l,r=span(mate,other)
                if max(a-r,l-b)<=36:continue
            return slot
        return None

    def return_file(self,pilot):
        return self.db.execute("SELECT slot,flight,hull FROM district_home_fix WHERE pilot=?",
                               (pilot,)).fetchone()

    def _release_return(self,pilot,*,done=False):
        self.db.execute("""DELETE FROM district_haven
            WHERE pilot=? AND phase IN ('holding','joining','final')""",(pilot,))
        if done:
            self.db.execute("DELETE FROM district_home_fix WHERE pilot=?",(pilot,))

    def _lead_inside(self,pilot,traffic):
        # A second approach may enter the long centre line only AFTER
        # the preceding stern has passed the braking hold at 215m.
        for other in traffic:
            p=other["pose"]
            if not local(p):continue
            x,y,z=p["flight"]["pos"]
            if (abs(x)<4 and abs(y)<6 and -155<=z<=0 and
                    self.db.execute("""SELECT 1 FROM district_haven
                    WHERE pilot=? AND session=? AND phase='final'""",
                    (pilot,other["session"])).fetchone()):
                return other
        return None

    def _parked_beside(self,other,pier,x,y,z):
        # Projected into our frame, the nearest adjacent shelf is 88-56=32 m
        # off axis, inside the 36 m *turning* margin. next_fix excludes an
        # overlapping sweep in that row. Only a live, stopped ship on its
        # exact assigned shelf may use the narrower straight-pass clearance.
        gate=other.get("pier",1)
        p=other["pose"]
        if abs(gate-pier)!=1 or abs(p.get("speed",math.inf))>.05:return False
        slot=self.db.execute("""SELECT f.slot FROM district_haven h
            JOIN district_home_fix f ON h.pilot=f.pilot
            WHERE h.pier=? AND h.session=? AND h.phase='holding'
              AND h.flight=f.flight AND h.hull=f.hull AND f.expires IS NULL
              AND f.flight=? AND f.hull=?""",
            (gate,other["session"],p["serial"],p.get("vessel","kestrel_k01"))).fetchone()
        return bool(slot and math.dist((x-88*(pier-gate),y,z),self.fix(slot[0]))<=.25)

    def _across(self,traffic,low,pier,ignore=None):
        for other in traffic:
            if other is ignore:continue
            p=other["pose"]
            if not local(p):continue
            x,y,z=p["flight"]["pos"]
            if abs(x)<36 and abs(y)<36 and low<=z<55:
                if not self._parked_beside(other,pier,x,y,z):return True
        return False

    def arrival(self,pilot,owner,pose,mode,traffic,updates):
        """Called in the same transaction as the new flight checkpoint.

        The pilot asks to follow the automatic route, never chooses a slot,
        a line number, or the permission to enter the common final.
        """
        if not pose:return
        db=self.db
        f=pose["flight"]
        home=pose["frame"]==HAVEN
        if docked(pose):
            self._release_return(pilot,done=True)
            return
        transfer=f.get("stellar_transfer")
        hull=pose.get("vessel","kestrel_k01")
        serial=pose["serial"]
        record=self.return_file(pilot)
        if record and record[1:]!=(serial,hull):
            self._release_return(pilot,done=True)
            record=None
        now=self.clock()
        leasing=owner.get("fixRev")==1
        if not home and not transfer:
            pin=leasing and mode=="pin" and not f["dock"] and f["pos"][1]-PAD[1]>=119.98
            if mode not in ("auto","manual","pin") or f["dock"]:
                # Rejoining pilots can send position before restoring autopilot.
                # A heartbeat has no instruction to cancel a sealed trajectory.
                if record and mode is None and not f["dock"] and db.execute(
                        "SELECT 1 FROM district_home_fix WHERE pilot=? AND expires IS NULL",
                        (pilot,)).fetchone():
                    updates["havenReturn"]=self.filing(pilot,leasing)
                    return
                if record:self._release_return(pilot,done=True)
                return
            expiry=now+FILING if leasing and not pin else None
            if not record:
                # Reap only tickets that cannot yet have been persisted in
                # a quantum trajectory. A short startup grace covers rejoin.
                if now-self.boot>=RESTART:
                    db.execute("DELETE FROM district_home_fix WHERE expires<=?",(now,))
                slot=self.next_fix(owner.get("pier",1))
                if not slot:
                    updates["havenReturn"]=dict(phase="full")
                    return
                db.execute("""INSERT INTO district_home_fix(pilot,slot,flight,hull,expires)
                    VALUES(?,?,?,?,?)""",(pilot,slot,serial,hull,expiry))
                record=(slot,serial,hull)
            else:
                # A delayed packet or downgrade must never unseal a flight.
                db.execute("""UPDATE district_home_fix SET expires=?
                    WHERE pilot=? AND expires IS NOT NULL""",(expiry,pilot))
        elif record:
            db.execute("UPDATE district_home_fix SET expires=NULL WHERE pilot=? AND expires IS NOT NULL",(pilot,))
        if not record:return
        slot=record[0]
        report=updates["havenReturn"]=self.filing(pilot,leasing)
        if not local(pose):return
        x,y,z=f["pos"]
        side,_,row=self.fix(slot)
        lateral=abs(z-row)<=2 and abs(y)<=2 and -1<=x*(1 if side>0 else -1)<=58
        straight=abs(x)<2 and abs(y)<2 and row-2<=z<=2
        # The follow stop is 215 m from the threshold. A pilot braking
        # there still physically occupies the approach.
        on_axis=abs(x)<34 and abs(y)<36 and -225<=z<=46
        # A reconnected client can restore its position one tick before
        # autopilot. Report its original place only while on the assigned
        # shelf; a position-only pulse can neither renew it nor clear entry.
        if (mode is None and leasing and lateral and abs(x-side)<=2 and pose["visible"]):
            previous=db.execute("""SELECT line,pier FROM district_haven
                WHERE pilot=? AND phase='holding' AND session<>? AND seen>=?
                AND hull=? AND flight=? AND pier=?""",
                (pilot,owner["session"],now-WAIT,hull,serial,owner.get('pier',1))).fetchone()
            if previous:
                self._prune(now,pilot)
                ahead=self._ahead(previous[1],previous[0])
                report.update(phase="holding",queue=ahead)
                return
        if (mode!="auto" or not (lateral or straight)) and not on_axis:
            # X or a manual turn away from the approach gives up the ticket.
            # A stopped hull on the actual centre line still blocks traffic.
            self._release_return(pilot)
            return
        if not pose["visible"]:return
        self._prune(now,pilot)
        item=db.execute("SELECT line,phase,seen FROM district_haven WHERE pilot=?",(pilot,)).fetchone()
        if item and item[1] not in ("holding","joining","final"):return
        if item and item[1]=="holding" and now-item[2]>WAIT:
            self._release_return(pilot)
            item=None
        if item:
            line,phase,_=item
            db.execute("UPDATE district_haven SET seen=?,session=? WHERE pilot=?",(now,owner["session"],pilot))
        else:
            line=db.execute("""INSERT INTO district_haven
                (pilot,session,request,phase,hull,flight,permit,seen,pier,queued_at)
                VALUES(?,?,0,'holding',?,?,'',?,?,?)""",(pilot,owner["session"],hull,serial,now,owner.get('pier',1),now)).lastrowid
            self._book(owner.get('pier',1),line,now)
            phase="holding"
        pier=owner.get('pier',1)
        ahead=self._ahead(pier,line)
        if phase!="final" and (mode=="auto" or on_axis):
            # Once merged, keep the same clearance around our stern but
            # do not include the section we have already vacated.
            low=(z if straight else min(z,row))-40
            if not ahead and not self._across(traffic,low,pier):
                phase="final"
            elif ahead==1 and phase in ("holding","joining"):
                lead=db.execute("SELECT pilot FROM district_haven WHERE pier=? AND line<? AND phase='final'",(pier,line)).fetchone()
                if lead:
                    inside=self._lead_inside(lead[0],traffic)
                    if inside:
                        if phase=="holding" and not self._across(traffic,row-40,pier,inside):
                            phase="joining"
                        # Shorter lifetime than traffic permission. Never measure a nearby
                        # departing hull, publish a pilot ID, or persist this sample.
                        if (phase=="joining" and inside["pose"]["visible"] and
                                0<=time.monotonic()-inside["at"]<=.8):
                            p=inside["pose"]["flight"]["pos"]
                            if p[2]>z:
                                report["leadMetres"]=max(1,round(math.dist(f["pos"],p)))
            if phase!="holding":
                db.execute("UPDATE district_haven SET phase=? WHERE line=?",(phase,line))
        report.update(phase=phase,queue=ahead)

    @staticmethod
    def outward(owner,pose,phase):
        if not local(pose):return False
        if phase=="clearing":return True
        old=owner.get("pose")
        if not owner.get("outward") or not local(old):return False
        d=abs(pose["flight"]["pos"][2])
        return d<FINAL and d>abs(old["flight"]["pos"][2])

    @staticmethod
    def busy(traffic):
        for other in traffic:
            p=other["pose"]
            if not local(p):continue
            x,y,z=p["flight"]["pos"]
            limit=SEPARATION if other.get("outward") else FINAL
            if abs(x)<36 and abs(y)<36 and abs(z)<limit:return True
        return False

    def _gone(self,pilot,pose):
        # An old permit never opens the door again: at the sill it is refused
        # as before. Well outside, a ship that was let go is simply a fact.
        return ((not local(pose) or pose["flight"]["pos"][2]<=-OUTSIDE) and
                self.db.execute("SELECT 1 FROM district_leave WHERE pilot=? AND hull=? AND flight=?",
                            (pilot,pose.get("vessel","kestrel_k01"),pose["serial"])).fetchone() is not None)

    def advance(self,pilot,owner,pose,msg,traffic,updates):
        # The protocol is negotiated at join. A switched session cannot replay
        # its predecessor's approval. An empty request at the gate is withdrawal.
        here=docked(pose)
        if not here and not owner.get('atGate') and not owner.get('usingGate'):
            return True
        if not pose:
            return True
        db=self.db
        now=self.clock()
        row=db.execute("SELECT line,session,request,phase,hull,flight,permit,seen "
                       "FROM district_haven WHERE pilot=?",(pilot,)).fetchone()
        hull=pose.get("vessel","kestrel_k01")
        serial=pose["serial"]
        if not here:
            # A rejoin probes the previous departure. It must not release
            # a return ticket stored in the same two-way queue.
            if row and row[3] not in ("queued","granted","clearing"):
                return not owner.get('atGate')
            if owner.get('atGate') and self._gone(pilot,pose):
                # Nobody saw it leave, so this is where its voyage begins.
                v=db.execute("SELECT contract,voyage,phase FROM lane_voyages WHERE pilot=? "
                             "AND phase!='released' ORDER BY rowid DESC LIMIT 1",(pilot,)).fetchone()
                if v and v[2]=="cleared" and DistrictBerths.matches(v[0],serial):
                    db.execute("UPDATE lane_voyages SET phase='departed' WHERE voyage=?",(v[1],))
            elif owner.get('atGate'):
                grant=msg.get("grant") if type(msg) is dict else None
                if (not row or row[3]!="granted" or row[1]!=owner["session"] or
                        row[4]!=hull or row[5]!=serial or row[6]!=grant or
                        now-row[7]>GRACE or not local(pose)):
                    return False
                # A departure permit is for this centreline, never the next
                # bay. The packet can arrive after a dropped uplink, so do
                # not use longitudinal distance as a time limit.
                if owner.get("pierRev") and (abs(pose["flight"]["pos"][0])>=36 or
                        abs(pose["flight"]["pos"][1])>=36):
                    return False
            if owner.get("atGate"):
                # The first position and the one-use departure record commit together.
                db.execute("DELETE FROM district_leave WHERE pilot=?",(pilot,))
            if row and local(pose) and math.dist(pose["flight"]["pos"],(0,0,0))<SEPARATION:
                db.execute("UPDATE district_haven SET phase='clearing',seen=? WHERE pilot=?",(now,pilot))
                updates["havenExit"]=dict(phase="clearing",queue=0)
            elif row:
                db.execute("DELETE FROM district_haven WHERE pilot=?",(pilot,))
            return True
        db.execute("DELETE FROM district_leave WHERE pilot=?",(pilot,))
        request=msg.get("request") if type(msg) is dict else None
        valid=(type(request) is int and 0<request<=2147483647 and
               math.dist(pose["flight"]["pos"],(0,0,0))<=1 and not pose["visible"])
        if row and (row[3] not in ("queued","granted") or (row[3]=="queued" and now-row[7]>WAIT)
                    or not valid or (row[1]!=owner["session"] and row[3]!="queued") or row[2]!=request or
                    row[4]!=hull or row[5]!=serial or row[3]=="clearing"):
            db.execute("DELETE FROM district_haven WHERE pilot=?",(pilot,))
            row=None
        if not valid:
            return True
        # Only current applicants can be promoted. During cold restart the
        # reservation of a ship already moving survives a missing first report.
        self._prune(now,pilot)
        if row:
            # Only an unexpired pending request may change sessions in place.
            # Never move a granted permit to another connection.
            db.execute("UPDATE district_haven SET seen=?,session=? WHERE pilot=?",(now,owner["session"],pilot))
            number=row[0]
        else:
            number=db.execute("""INSERT INTO district_haven
                (pilot,session,request,phase,hull,flight,permit,seen,pier,queued_at)
                VALUES(?,?,?,'queued',?,?,'',?,?,?)""",
                (pilot,owner["session"],request,hull,serial,now,owner.get('pier',1),now)).lastrowid
            self._book(owner.get('pier',1),number,now)
        ahead=self._ahead(owner.get('pier',1),number)
        if not ahead and not self.busy(traffic):
            if row and row[3]=="granted":
                grant=row[6]
            else:
                grant=secrets.token_hex(8)
                db.execute("UPDATE district_haven SET phase='granted',permit=? WHERE line=?",(grant,number))
            db.execute("INSERT INTO district_leave VALUES(?,?,?)",(pilot,hull,serial))
            updates["havenExit"]=dict(request=request,phase="granted",queue=0,grant=grant)
        else:
            if row and row[3]=="granted":
                db.execute("UPDATE district_haven SET phase='queued',permit='' WHERE line=?",(number,))
            updates["havenExit"]=dict(request=request,phase="queued",queue=ahead)
        return True
