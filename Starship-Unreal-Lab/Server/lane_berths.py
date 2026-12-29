"""Haven–Stone Ridge clearance. All writes run under FreightLane's database lock."""
import math
import uuid

PAD = (4200., -650., -4200.)
# From the mine yard's measured X centres relative to pad 02; ship X = -flight Z.
OFFSETS = {"02": 0., "01": 42.}

class Berths:
    def __init__(self, db):
        self.db = db
        db.execute("""CREATE TABLE IF NOT EXISTS lane_voyages(
            pilot TEXT NOT NULL, contract TEXT NOT NULL, voyage TEXT NOT NULL UNIQUE,
            phase TEXT NOT NULL, berth TEXT, PRIMARY KEY(pilot,contract))""")
        db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS lane_occupied ON lane_voyages(berth)
            WHERE phase IN ('assigned','docked')""")
        db.execute("""CREATE TABLE IF NOT EXISTS lane_descent(
            voyage TEXT PRIMARY KEY, height REAL NOT NULL)""")

    def clear(self, pilot, order):
        self.db.execute("INSERT OR IGNORE INTO lane_voyages VALUES(?,?,?,'cleared',NULL)",
                        (pilot, order, uuid.uuid4().hex))

    def current(self, pilot):
        row = self.db.execute("SELECT contract,voyage,phase,berth FROM lane_voyages WHERE pilot=? "
                              "AND phase!='released' ORDER BY rowid DESC LIMIT 1", (pilot,)).fetchone()
        if row:
            contract,voyage,phase,berth = row
            status=dict(order=contract, voyage=voyage, phase=phase, berth=berth or "",
                        offsetZ=OFFSETS.get(berth,0.))
            if phase=="assigned":
                # The approach controller can hold above a berth when an outage
                # covers the whole descent. Never infer authority from touching down.
                status["descent"]=self.descent_seen(voyage)
            return status

    @staticmethod
    def corridor(f, mine, x, y, z):
        return mine and not f["dock"] and abs(x)<=60 and abs(y-120)<=6 and -5<=z<=360

    def free_pads(self, traffic):
        occupied={r[0] for r in self.db.execute("SELECT berth FROM lane_voyages WHERE phase IN ('assigned','docked')")}
        # Departure releases the surface at 120 m. Its flight volume
        # still occupies the descent gate until the actual hull clears.
        # Both hulls fit within 29 m, with 5 m separation at the gate.
        for nearby in traffic:
            other=nearby["flight"]
            if nearby["frame"]!="mine_surface" or other["dock"] or other.get("stellar_transfer"):
                continue
            dx,dy,dz=(a-b for a,b in zip(other["pos"],PAD))
            if -6<=dy<=154 and abs(dx)<34:
                occupied.update(k for k,offset in OFFSETS.items() if abs(dz-offset)<34)
        return [k for k in OFFSETS if k not in occupied]

    @staticmethod
    def matches(order, serial):
        return order == f"BR-{serial:03d}"

    def advance(self, pilot, pose, traffic=()):
        v = self.current(pilot)
        if not v or not pose:
            return v
        phase, berth = v["phase"], v["berth"] or None
        f = pose["flight"]
        x,y,z = (a-b for a,b in zip(f["pos"],PAD))
        mine = pose["frame"]=="mine_surface" and not f.get("stellar_transfer")
        in_approach_corridor = self.corridor(f,mine,x,y,z)
        if phase=="docked" and mine and not f["dock"] and y>=119.98:
            phase="released"
        elif not self.matches(v["order"],pose["serial"]):
            return v
        elif phase=="cleared" and pose["frame"]=="haven" and not f["dock"] and math.dist(f["pos"],(0,0,0))<500:
            phase="departed"
        elif phase=="departed" and not f["dock"] and (f.get("stellar_transfer") or mine):
            # The line may be down for the whole jump. It is the only way here.
            phase="in-transit"
        elif phase=="in-transit" and in_approach_corridor:
            phase="approach"
        elif phase=="assigned" and mine:
            centered = math.hypot(x,z-OFFSETS[berth])<=.5
            if centered and not f["dock"] and 0<y<=60:
                if not self.descent_seen(v["voyage"]):
                    self.db.execute("INSERT INTO lane_descent VALUES(?,?)",(v["voyage"],y))
            elif (centered and f["dock"]=="mine_surface" and abs(y)<=.1 and pose["speed"]<.5
                  and self.descent_seen(v["voyage"])):
                phase="docked"
        if phase=="approach" and in_approach_corridor:
            berth=next(iter(self.free_pads(traffic)),None)
            if berth: phase="assigned"
        if phase!=v["phase"]:
            self.db.execute("UPDATE lane_voyages SET phase=?,berth=? WHERE voyage=?",(phase,berth,v["voyage"]))
        return self.current(pilot)

    def descent_seen(self, voyage):
        return self.db.execute("SELECT 1 FROM lane_descent WHERE voyage=?",(voyage,)).fetchone() is not None

