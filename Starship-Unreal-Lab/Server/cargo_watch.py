"""Dock work shared by two independent pilots. Freight receipts own the goods;
this seat grants control of the dock machinery, never flight or the other wallet.
All mutators run in the enclosing quay transaction under the lane's session lock.
"""
import time
import quay_stock as qs


class CargoWatch:
    def __init__(self, quay):
        self.q, self.sql = quay, quay.sql
        self.live = {}
        self.sql("""CREATE TABLE IF NOT EXISTS dock_watch(
            no INTEGER PRIMARY KEY AUTOINCREMENT, captain TEXT NOT NULL, job TEXT NOT NULL, origin TEXT NOT NULL,
            partner TEXT, fee INTEGER NOT NULL, phase TEXT NOT NULL, revision INTEGER DEFAULT 1,
            hold INTEGER NOT NULL DEFAULT 0 CHECK(hold IN (0,1)), CHECK(captain!=partner),
            FOREIGN KEY(captain,job) REFERENCES quay_cargo(pilot,job))""")
        self.sql("CREATE INDEX IF NOT EXISTS dock_watch_port ON dock_watch(origin,phase)")
        self.sql("""CREATE UNIQUE INDEX IF NOT EXISTS dock_watch_one ON dock_watch(captain,job)
                    WHERE phase IN ('open','called','working')""")
        self.sql("""CREATE UNIQUE INDEX IF NOT EXISTS dock_watch_shift ON dock_watch(partner)
                    WHERE phase IN ('called','working')""")
        # An optional second half of the same engagement. No schema change to
        # existing load-only jobs. All money stays on the departure ledger.
        self.sql("""CREATE TABLE IF NOT EXISTS dock_handoff(
            no INTEGER PRIMARY KEY REFERENCES dock_watch(no), sailing INTEGER DEFAULT 0,
            state TEXT NOT NULL DEFAULT 'held' CHECK(state IN ('held','cleared','returned','paid')))""")
        self.sql("""CREATE TABLE IF NOT EXISTS dock_recall(
            no INTEGER PRIMARY KEY REFERENCES dock_watch(no),
            prior INTEGER NOT NULL REFERENCES dock_watch(no) CHECK(prior<no))""")

    def fresh(self, pilot, port):
        data=self.live.get(pilot)
        if data and data[1]==port and time.monotonic()-data[0]<4:
            return data[2]
        return {}

    @staticmethod
    def movement(pose,relay,port,job,clearance):
        # No raw coordinates, arbitrary captions or other trip IDs leave the ship.
        # Clearance, approach gate and height belong to the server trajectory.
        from lane_berths import PAD, OFFSETS
        f=pose["flight"]
        if port:
            view={"stage":"docked"}
        elif f.get("stellar_transfer"):
            stage=relay.get("transit")
            return {"stage":stage if stage in ("charge","cruise","exit","orbital_arrive","orbital_depart") else "travel"}
        else:
            view={"stage":"local","frame":pose["frame"]}
        if (not clearance or clearance["order"]!=job or pose["frame"]!="mine_surface"):
            return view
        if clearance["phase"]=="approach" and not port:
            x,y,z=(a-b for a,b in zip(f["pos"],PAD))
            if abs(x)<=60 and abs(y-120)<=6 and -5<=z<=360:
                return {"stage":"queue"}
        berth=clearance["berth"]
        if berth not in OFFSETS:return view
        if clearance["phase"]=="assigned" and not f["dock"]:
            x,y,z=(a-b for a,b in zip(f["pos"],PAD))
            if abs(x)<=60 and abs(z-OFFSETS[berth])<=410 and 0<=y<=180:
                return {"stage":"approach","berth":berth,"metres":round(y)}
        if clearance["phase"]=="docked" and port=="mine_surface":
            view["berth"]=berth
        return view

    @staticmethod
    def travel(sample):
        # A mechanical phase and local elapsed time, never a camera, account,
        # arbitrary mesh, world-space transform, or a copy of the owner's save.
        if not isinstance(sample,list) or len(sample)!=7 or any(type(x) is not int for x in sample):
            return None
        legs,step,ticks,origin,left,stored,off=sample
        if (not 1<=legs<=2 or not 0<=step<=3 or not 0<=ticks<=30_000_000
                or origin not in (0,1) or off not in (0,1) or (origin and ticks)
                or left not in (0,4,8,12) or stored not in (0,4,8,12)
                or (not off and (step<2 or stored))):
            return None
        return dict(legs=legs,step=step,us=ticks,origin=bool(origin),left=left,stored=stored,outbound=bool(off))

    def sight(self,master,phase,cargo,qty,origin,target,cleared=True):
        if phase!="working" or not master.get("hasDeck") or cargo not in ("aboard","paid"):
            return None
        off=cargo=="paid"
        here=master["deckPort"]
        view=dict(away=off,units=qty)
        if qty not in (8,12) or (target=="mine_surface")!=(qty==8):
            return None
        if cargo=="aboard" and master["step"]==6 and not master.get("moving"):
            # Once the ship is away, the only transferable image is the booked
            # load stowed on its assigned trays. Do not imply empty personal bays.
            if master.get("carrying",0)>0:return None
            expected=[8,qty-8]
            if any(n<h for n,h in zip(master["bins"],expected)):return None
            return view
        if master["step"]==6:return None
        mark=master.get("travel")
        if not mark or mark["outbound"]!=off or here!=(target if off else origin):
            return None
        if off and not cleared and (not mark["origin"] or mark["stored"]>0):
            return None
        if mark["legs"]>1+(qty==12) or mark["left"]+mark["stored"]>qty:
            return None
        # The K01 forks carry one complete tray. 'left' includes the load
        # on the forks. A 12 U job travels as 8 then 4, never as 4 then 8.
        trays=(8,) if qty==8 else (8,4)
        index=len(trays)-mark["legs"]
        returning=mark["step"]==3
        done=index+int(returning)
        put=sum(trays[:done])
        if mark["left"]!=qty-put or mark["stored"]!=(put if off else 0):
            return None
        if mark["step"]==2 and mark["us"]>=(12_900_000 if off else 10_900_000):
            return None
        if mark["step"]==1 and mark["us"]>=650_000:
            return None
        if master.get("carrying",0) not in (0,trays[index]) or (
                master.get("carrying",0) and mark["step"]!=2):
            return None
        for slot,units in enumerate(trays):
            on_board=slot>=index+int(mark["step"]>=2) if off else slot<done
            if on_board and master["bins"][slot]<units:
                return None
            if not on_board and master["bins"][slot]>master["limits"][slot]-units:
                return None
        return dict(view,arm=mark)

    def heartbeat(self, pilot, port, pose, relay, clearance=None):
        if not pose or type(relay) is not dict:
            self.live.pop(pilot,None)
            return
        # Only the captain's display telemetry goes to the joined colleague.
        # No player names, credentials, arbitrary state or positions are relayed.
        data=dict(serial=pose["serial"],available=bool(port) and pose["stage"] in ("available","settled"))
        self.live[pilot]=(time.monotonic(),port,data)
        if relay.get("busy") is True:data["unavailable"]=True
        # Never relayed. It only turns this berth's public word into "load".
        if relay.get("handling") is True:data["handling"]=True
        if type(relay.get("boat")) is not str:return
        serial="BR-%03d"%pose["serial"]
        if relay["boat"]!=serial:return
        bins=relay.get("bins")
        mode=relay.get("step")
        if type(mode) is not int or not 0<=mode<=6:return
        # Telemetry only. A restricted or expanded hold can end mid-bay.
        # Never trust arbitrary indices, hidden overflow, or a bool as 1 U.
        capacity=relay.get("capacity")
        trolley=relay.get("carrying")
        lc=(8,8,4,8,4)
        if "vessel" in pose and "limits" not in relay:return
        if "limits" in relay:
            layout=relay["limits"]
            if not (type(layout) is list and len(layout)==5 and
                    all(type(n) is int and 0<=n<=8 for n in layout) and
                    type(capacity) is int and 0<capacity<=32 and sum(layout)==capacity):return
            # Flatten in each ship's actual loading order, then trim to
            # the fitted capacity. No slot may reappear past the cutoff.
            def slots(widths,order):
                left=capacity
                result=[0]*5
                for i in order:
                    result[i]=min(left,widths[i])
                    left-=result[i]
                return result
            layouts={"kestrel_k01":slots(lc,(0,1,3,2,4)),"snowowl_c03":slots((8,8,8,8,0),range(4))}
            if "vessel" in pose:
                if layout!=layouts.get(pose["vessel"]):return
            elif layout not in layouts.values():return
            lc=layout
            data["limits"]=layout
            data["capacity"]=capacity
        elif "capacity" in relay:
            if type(capacity) is not int or capacity not in (24,28,32):return
            lc=(8,8,4 if capacity>=28 else 0,8,4 if capacity==32 else 0)
            data["capacity"]=capacity
        if not (type(bins) is list and len(bins)==5 and
                all(type(u) is int and 0<=u<=cap for u,cap in zip(bins,lc))):return
        if type(trolley) is int and 0<=trolley<=8:data["carrying"]=trolley
        data.update(boat=serial,bins=bins,step=mode,movement=self.movement(pose,relay,port,serial,clearance))
        if (pose.get("vessel")=="kestrel_k01" and relay.get("deck") is True
                and "limits" in data):
            data.update(hasDeck=True,deckPort=port,moving="travel" in relay)
            travel=self.travel(relay.get("travel"))
            if travel:data["travel"]=travel
        if pose["stage"] not in ("loading","available"):
            # A packet can be lost exactly when the last trolley leaves.
            # Use a real undock/arrival, not a stale clearance or speed wobble
            # at a dock. Never mark a load or pay a fee from this path.
            if mode==6 or not pose["flight"]["dock"]:
                self.finished_loading(pilot,serial)
            elif port and self.sql("SELECT 1 FROM quay_cargo WHERE pilot=? AND job=? AND "
                                   "target=? AND phase='aboard'",(pilot,serial,port)).fetchone():
                self.finished_loading(pilot,serial)

    def berth(self,pilot):
        """The public word for a ship docked at Haven. No goods, no job number."""
        seen=self.fresh(pilot,"haven")
        if "handling" in seen:return "load"
        # Ready takes both the signed load and the captain's report that the
        # machinery is at rest. The signature alone comes before the first tray.
        if seen.get("step")==6 and self.sql("SELECT origin,phase FROM quay_cargo WHERE pilot=? AND job=?",
                                            (pilot,seen["boat"])).fetchone()==("haven","aboard"):
            return "ready"
        return "berth"

    def active(self,pilot):
        return self.sql("SELECT no FROM dock_watch WHERE (captain=? OR partner=?) "
                        "AND phase IN ('open','called','working')",(pilot,pilot)).fetchone()

    def is_helper(self,pilot):
        return self.sql("SELECT 1 FROM dock_watch WHERE partner=? AND phase IN ('called','working')",
                        (pilot,)).fetchone()

    def finish(self,captain,job):
        self.sql("UPDATE dock_watch SET phase='done',hold=0,revision=revision+1 "
                 "WHERE captain=? AND job=? AND phase='working'",(captain,job))

    def transfer(self,captain,job):
        return self.sql("""SELECT w.no,w.origin,w.partner,w.fee,r.state,r.sailing,c.phase
            FROM dock_watch w JOIN dock_handoff r ON r.no=w.no
            JOIN quay_cargo c ON c.pilot=w.captain AND c.job=w.job
            WHERE w.captain=? AND w.job=? AND w.phase='working'""",(captain,job)).fetchone()

    def finished_loading(self,captain,job):
        trip=self.transfer(captain,job)
        if not trip:
            self.finish(captain,job)
        elif trip[6]=="aboard" and not trip[5]:
            self.sql("UPDATE dock_handoff SET sailing=1 WHERE no=?",(trip[0],))
            self.sql("UPDATE dock_watch SET hold=0,revision=revision+1 WHERE no=?",(trip[0],))

    def receiving(self,captain,job):
        # Called in the signed delivery transaction. A missed departure
        # heartbeat must never silently release a second forklift or a fee.
        trip=self.transfer(captain,job)
        if not trip:
            self.finish(captain,job)
            return
        self.sql("UPDATE dock_handoff SET sailing=1 WHERE no=?",(trip[0],))
        self.sql("UPDATE dock_watch SET hold=?,revision=revision+1 WHERE no=?",
                 (int(trip[4]!="cleared"),trip[0]))

    def close(self,captain,job):
        trip=self.transfer(captain,job)
        if trip:
            no,origin,worker,fee,state,_,_=trip
            if state=="held":
                self.settle_extra(no,captain,worker,origin,fee)
        self.finish(captain,job)

    def settle_extra(self,no,captain,worker,origin,fee,paid=False):
        if self.sql("UPDATE dock_handoff SET state=? WHERE no=? AND state IN ('held','cleared')",
                    ("paid" if paid else "returned",no)).rowcount:
            self.refund(worker if paid else captain,origin,fee)

    def stocked(self,captain,receipt):
        # A released seat may have completed its clearance before the captain
        # took over. Look up the accepted task by the server receipt, never job
        # numbers supplied by a helper or a client's visual progress.
        row=self.sql("""SELECT w.no,w.origin,w.partner,w.fee,c.job,r.state
            FROM quay_cargo c JOIN dock_watch w ON w.captain=c.pilot AND w.job=c.job
            JOIN dock_handoff r ON r.no=w.no
            WHERE c.pilot=? AND c.receipt=? AND c.phase='done' AND c.posted=c.units
            AND r.state IN ('held','cleared')""",(captain,receipt)).fetchone()
        if not row:return
        no,origin,worker,fee,job,state=row
        self.settle_extra(no,captain,worker,origin,fee,state=="cleared")
        self.finish(captain,job)

    def loaded(self, captain, job):
        # A signed server load, never telemetry or a UI click, releases exactly one fee.
        row=self.sql("SELECT no,partner,origin,fee FROM dock_watch WHERE captain=? AND job=? "
                     "AND phase IN ('open','called')",(captain,job)).fetchone()
        if not row:return
        no,partner,port,fee=row
        self.refund(partner or captain,port,fee)
        if not partner:self.settle_extra(no,captain,None,port,fee)
        self.sql("UPDATE dock_watch SET phase=?,revision=revision+1 WHERE no=?",
                 ("working" if partner else "cancelled",no))

    def refund(self,pilot,port,fee):
        account=self.q._account(pilot,port)
        self.sql("UPDATE quay_accounts SET balance=balance+? WHERE pilot=?",(fee,account))

    def return_crew(self, captain, origin, target):
        # Bind a private offer to the last actual partnership, not to a name,
        # a supplied pilot id or an unaccepted application. A closed seat or
        # a one-port shift alone is never evidence of a completed round trip.
        prior=self.sql("""SELECT w.no,w.partner,c.target,c.origin,c.phase,r.state
            FROM dock_watch w JOIN quay_cargo c ON c.pilot=w.captain AND c.job=w.job
            LEFT JOIN dock_handoff r ON r.no=w.no
            WHERE w.captain=? AND w.phase='done'
            ORDER BY w.no DESC LIMIT 1""",(captain,)).fetchone()
        if prior and prior[1] and prior[2:]==(origin,target,"done","paid"):
            return prior[:2]
        return None

    def change(self,pilot,port,req):
        action=req["kind"]
        live=self.fresh(pilot,port)
        if action in ("hire","through","reteam"):
            job=req.get("job")
            fields={"port","kind","job"}
            if action=="reteam":fields.add("prior")
            if set(req)!=fields or not job or live.get("boat")!=job or live.get("step")!=0:
                raise qs.ForbiddenError("not-loading")
            row=self.sql("SELECT units,target FROM quay_cargo WHERE pilot=? AND job=? AND origin=? AND phase='booked'",
                         (pilot,job,port)).fetchone()
            if not row or self.active(pilot) or live.get('unavailable'):raise qs.ConflictError("no-seat")
            fee=5*row[0]
            if action=="reteam":
                prev=self.return_crew(pilot,port,row[1])
                if type(req["prior"]) is not int or not prev or req["prior"]!=prev[0]:
                    raise qs.RevisionConflictError("outdated")
            total=fee*(1 if action=="hire" else 2)
            account=self.q._account(pilot,port)
            if not self.sql("UPDATE quay_accounts SET balance=balance-? WHERE pilot=? AND balance>=?",
                            (total,account,total)).rowcount:raise qs.InsufficientFundsError("watch-fee")
            n=self.sql("INSERT INTO dock_watch(captain,job,origin,phase,fee) VALUES(?,?,?,'open',?)",
                       (pilot,job,port,fee)).lastrowid
            if action!="hire":self.sql("INSERT INTO dock_handoff(no) VALUES(?)",(n,))
            if action=="reteam":
                self.sql("INSERT INTO dock_recall(no,prior) VALUES(?,?)",(n,prev[0]))
            return dict(number=n,total=total)
        n,rev=req.get("number"),req.get("revision")
        fields={"port","kind","number","revision"}
        # Old clients bind only seat revision. New quotes also bind the
        # warehouse watermark: a partial receipt need not change the seat.
        if action in ("release","cancel") and "seenPosted" in req:
            if type(req["seenPosted"]) is not int or req["seenPosted"]<0:
                raise qs.InvalidInputError("seat")
            fields.add("seenPosted")
        if (set(req)!=fields or type(n) is not int or type(rev) is not int
                or not 0<n<2**31 or not 0<rev<2**31):
            raise qs.InvalidInputError("seat")
        entry=self.sql("""SELECT w.captain,w.job,w.partner,w.phase,w.fee,w.hold,w.origin,c.target,c.phase,r.state,r.sailing,prior.partner,c.posted
                    FROM dock_watch w JOIN quay_cargo c ON c.pilot=w.captain AND c.job=w.job
                    LEFT JOIN dock_handoff r ON r.no=w.no
                    LEFT JOIN dock_recall i ON i.no=w.no LEFT JOIN dock_watch prior ON prior.no=i.prior
                    WHERE w.no=? AND w.revision=? AND w.phase IN ('open','called','working')""",(n,rev)).fetchone()
        if not entry:raise qs.RevisionConflictError("outdated")
        host,job,worker,phase,fee,hold,origin,target,cargo,extra,sailing,invitee,posted=entry
        invited=phase=="open" and invitee==pilot
        if phase=="open" and invitee and pilot not in (host,invitee):
            raise qs.RevisionConflictError("outdated")
        remote=extra and phase=="working" and pilot in (host,worker)
        # Either participant may give the seat back at the other endpoint.
        # Only a through engagement grants machinery controls there.
        handback=action=="release" and phase in ("called","working") and pilot in (host,worker)
        across=invitee==pilot and (invited or phase=="called")
        if port!=origin and not (port==target and (remote or handback or across)):
            raise qs.RevisionConflictError("outdated")
        if pilot in (host,worker) and req.get("seenPosted",posted)!=posted:
            raise qs.RevisionConflictError("outdated")
        if action=="join":
            master=self.fresh(host,origin)
            if (pilot==host or phase!="open" or not live.get("available") or live.get("unavailable")
                    or master.get("boat")!=job or master.get("step")!=0 or master.get("unavailable")
                    or self.active(pilot)
                    or self.sql("SELECT 1 FROM quay_cargo WHERE pilot=? AND phase!='done'",(pilot,)).fetchone()):
                raise qs.ConflictError("occupied")
            if not across:self.q._account(pilot,origin)
            self.sql("UPDATE dock_watch SET partner=?,phase='called',revision=revision+1 WHERE no=?",(pilot,n))
        elif ((action=="cancel" and phase=="open" and pilot==host)
              or (action=="decline" and invited)):
            self.refund(host,origin,fee)
            self.settle_extra(n,host,None,origin,fee)
            self.sql("UPDATE dock_watch SET phase='cancelled',revision=revision+1 WHERE no=?",(n,))
        elif pilot not in (host,worker):
            raise qs.ForbiddenError("crew")
        elif action=="clear" and remote and pilot==worker and sailing and extra=="held" and cargo in ("aboard","paid"):
            self.sql("UPDATE dock_handoff SET state='cleared' WHERE no=?",(n,))
            self.sql("UPDATE dock_watch SET hold=0,revision=revision+1 WHERE no=?",(n,))
        elif action=="defer" and remote and pilot==worker and sailing and extra=="cleared" and cargo=="aboard":
            # Delivery closes this window under the same lock. Never cancel
            # a live unloading stroke or debit a second fee.
            self.sql("UPDATE dock_handoff SET state='held' WHERE no=?",(n,))
            self.sql("UPDATE dock_watch SET revision=revision+1 WHERE no=?",(n,))
        elif action in ("stop","run") and phase=="working" and bool(hold)==(action=="run"):
            if sailing and (cargo!="paid" or extra!="cleared"):raise qs.ConflictError("not-at-rack")
            if self.fresh(host,target if cargo=="paid" else origin).get("boat")!=job:
                raise qs.ConflictError("remote")
            self.sql("UPDATE dock_watch SET hold=?,revision=revision+1 WHERE no=?",(int(not hold),n))
        elif action=="release" and phase=="working":
            self.close(host,job)
        elif action=="release" and phase=="called":
            # The signed load commits the fee and increments the revision.
            # Up to that point a helper may leave, even if the captain is idle.
            self.refund(host,origin,fee)
            self.settle_extra(n,host,worker,origin,fee)
            self.sql("UPDATE dock_watch SET phase='cancelled',revision=revision+1 WHERE no=?",(n,))
        else:
            raise qs.ConflictError("stale-watch")
        return dict(number=n)

    def handover(self,captain,job,units,origin,target,phase,posted,cleared=True):
        """Read-only bill for its owner / contracted operator, never a public listing.

        Payment and physical receipt have different clocks. Only the loading
        split can use a validated fork sample. It never changes the signed
        balance, the returned fee, or the right to cancel a booking.
        """
        bill=dict(job=job,units=units,posted=posted,
                  settled=units if phase in ("paid","done") else 0)
        waiting=units if phase=="booked" else 0
        if phase=="aboard":
            master=self.fresh(captain,origin)
            if master and master.get("boat")==job:
                view=self.sight(master,"working",phase,units,origin,target,cleared)
                mark=(view or {}).get("arm")
                if mark:
                    waiting=max(0,mark["left"]-master.get("carrying",0))
                    bill["cart"]=master.get("carrying",0)
                elif master.get("step")!=6:
                    # The signed batch is secured. With no verified tray split
                    # neither operator can infer it from unrelated bay contents.
                    bill["unsplit"]=True
            elif not self.fresh(captain,target) and not self.fresh(captain,None):
                bill["unsplit"]=True
        bill.update(waiting=waiting,moving=units-posted-waiting)
        return bill

    def snapshot(self,pilot,port):
        # Operators may inspect the hold only after taking the job.
        live=self.fresh(pilot,port)
        deck={"jobs":[]}
        # A position reply sent before the delivery may cross its HTTP reply.
        # Only a board containing this captain's latest rack can release motion.
        rack=self.sql("SELECT receipt FROM quay_cargo WHERE pilot=? AND target=? AND "
                      "phase IN ('paid','done') ORDER BY rowid DESC LIMIT 1",(pilot,port)).fetchone()
        if rack:deck["rack"]=rack[0]
        own=self.sql("SELECT job,units,target FROM quay_cargo WHERE pilot=? AND origin=? AND phase='booked'",
                     (pilot,port)).fetchone()
        if own and live.get("boat")==own[0] and live.get("step")==0:
            deck.update(job=own[0],units=own[1],target=own[2],fee=own[1]*5)
            prev=self.return_crew(pilot,port,own[2])
            if prev:deck["prior"]=prev[0]
        deck["available"]=bool(live.get("available") and not live.get("unavailable")
                               and not self.active(pilot) and not self.sql(
                                "SELECT 1 FROM quay_cargo WHERE pilot=? AND phase!='done'",(pilot,)).fetchone())
        rows=self.sql("""SELECT w.no,w.captain,w.partner,w.job,w.phase,w.fee,w.revision,w.hold,c.units,c.target,
            w.origin,c.phase,c.posted,r.state,r.sailing,i.prior
            FROM dock_watch w JOIN quay_cargo c ON w.job=c.job AND w.captain=c.pilot
            LEFT JOIN dock_handoff r ON r.no=w.no
            LEFT JOIN dock_recall i ON i.no=w.no LEFT JOIN dock_watch prior ON prior.no=i.prior
            WHERE (w.phase='open' AND ((w.origin=? AND i.no IS NULL)
              OR (w.origin=? AND w.captain=?) OR ((w.origin=? OR c.target=?) AND prior.partner=?))) OR
            ((w.origin=? OR c.target=?) AND w.phase IN ('called','working')
             AND (w.captain=? OR w.partner=?)) ORDER BY w.no""",
            (port,port,pilot,port,port,pilot,port,port,pilot,pilot)).fetchall()
        for n,host,worker,job,phase,fee,rev,hold,qty,target,origin,cargo,posted,extra,sailing,prior in rows:
            master=self.fresh(host,origin)
            if extra and phase=="working":
                master=master or self.fresh(host,target) or self.fresh(host,None)
            entry=dict(number=n,phase=phase,fee=fee,revision=rev,units=qty,target=target)
            if extra:entry.update(through=True)
            if prior:entry.update(returning=True,origin=origin)
            connected=master.get("boat")==job
            if pilot in (host,worker):
                online=bool(self.fresh(worker,origin) or self.fresh(worker,target)) if pilot==host else connected
                entry.update(master=host==pilot,job=job,stop=bool(hold),online=online,origin=origin)
                if not extra and port!=origin:entry["returnOnly"]=True
                if phase=="called" and pilot==worker:entry["mayWithdraw"]=True
                if extra:
                    entry.update(sailing=bool(sailing),cleared=extra=="cleared",
                                 unloading=cargo=="paid",posted=posted,
                                 leg="route" if connected and self.fresh(host,None) else "port",
                                 arrived=connected and bool(self.fresh(host,target)))
                if connected:
                    if extra and sailing and cargo=="aboard":
                        view=dict(master["movement"])
                        if view["stage"]=="local":
                            frame=view.pop("frame")
                            view["stage"]="approach" if frame==target else "outbound"
                        if view["stage"]=="docked":
                            view["stage"]="arrived" if entry["arrived"] else "ready"
                        entry["motion"]=view
                    entry.update(step=master["step"],bins=master["bins"])
                    if pilot==worker:
                        picture=self.sight(master,phase,cargo,qty,origin,target,extra=="cleared")
                        if picture:entry["holdView"]=picture
                    for tag in ("capacity","carrying","limits"):
                        if tag in master:entry[tag]=master[tag]
                bill=self.handover(host,job,qty,origin,target,cargo,posted,extra=="cleared")
                original=fee*(2 if extra else 1)
                refund=original if phase!="working" else fee if extra=="held" else 0
                bill.update(refund=refund,retained=original-refund)
                entry["handover"]=bill
                deck.update(active=entry)
            elif connected and master["step"]==0 and not master.get("unavailable"):
                deck["jobs"].append(entry)
        if "active" not in deck:
            last=self.sql("""SELECT w.no,w.fee,w.partner,r.state,w.origin,
                            c.target,c.good,c.units,c.posted,c.phase FROM dock_watch w
                      JOIN quay_cargo c ON c.pilot=w.captain AND c.job=w.job
                      LEFT JOIN dock_handoff r ON r.no=w.no
                      WHERE (w.origin=? OR c.target=?) AND (w.captain=? OR w.partner=?)
                      AND w.phase='done' ORDER BY w.no DESC LIMIT 1""",(port,port,pilot,pilot)).fetchone()
            if last:
                no,fee,partner,status,origin,target,good,units,posted,stage=last
                signed=fee if partner==pilot else -fee
                deck.update(past=no,paid=signed*(2 if status=="paid" else 1),paidAt=origin)
                # Never project a completed watch onto cargo state. The carrier
                # can take over long before the first pallet reaches the rack.
                deck["last"]=dict(origin=origin,target=target,good=good,units=units,
                                  posted=posted,stage=stage,load=signed,
                                  unload=signed if status=="paid" else 0)
                if origin!=port:
                    # Never seed a fresh wallet merely to show a receipt.
                    wallet=self.sql("SELECT balance FROM quay_accounts WHERE pilot=?",
                                    (pilot+"@"+origin,)).fetchone()
                    if wallet:deck["originBalance"]=wallet[0]
                if status=="cleared":deck["pending"]=signed
        return deck
