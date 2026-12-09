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
            return dict(order=contract, voyage=voyage, phase=phase, berth=berth or "",
                        offsetZ=OFFSETS.get(berth,0.))

    def advance(self, pilot, pose):
        v = self.current(pilot)
        if not v or not pose:
            return v
        phase, berth = v["phase"], v["berth"] or None
        f = pose["flight"]
        x,y,z = (a-b for a,b in zip(f["pos"],PAD))
        mine = pose["frame"]=="mine_surface" and not f.get("stellar_transfer")
        in_approach_corridor = mine and not f["dock"] and abs(x)<=60 and abs(y-120)<=6 and -5<=z<=360
        if phase=="docked" and mine and not f["dock"] and y>=119.98:
            phase="released"
        elif v["order"]!=f"BR-{pose['serial']:03}":
            return v
        elif phase=="cleared" and pose["frame"]=="haven" and not f["dock"] and math.dist(f["pos"],(0,0,0))<500:
            phase="departed"
        elif phase=="departed" and not f["dock"] and f.get("stellar_transfer"):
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
            occupied={r[0] for r in self.db.execute("SELECT berth FROM lane_voyages WHERE phase IN ('assigned','docked')")}
            berth=next((k for k in OFFSETS if k not in occupied),None)
            if berth: phase="assigned"
        if phase!=v["phase"]:
            self.db.execute("UPDATE lane_voyages SET phase=?,berth=? WHERE voyage=?",(phase,berth,v["voyage"]))
        return self.current(pilot)

    def descent_seen(self, voyage):
        return self.db.execute("SELECT 1 FROM lane_descent WHERE voyage=?",(voyage,)).fetchone() is not None

