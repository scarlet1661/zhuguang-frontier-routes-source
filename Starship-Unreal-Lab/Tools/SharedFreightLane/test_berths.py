"""Persisted clearance must outlive a socket and a full apron must not double-assign."""
from pathlib import Path
from contextlib import ExitStack
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"Server"))
from lane_berths import Berths,PAD


class ApronTest(unittest.TestCase):
    def test_queue_touchdown_and_database_reopen(self):
        with TemporaryDirectory() as home, ExitStack() as cleanup:
            path=Path(home)/"test.sqlite"
            db=sqlite3.connect(path)
            cleanup.callback(db.close)
            ports=Berths(db)
            def report(p,frame,xyz,dock="",transit=False):
                flight=dict(pos=xyz,dock=dock)
                if transit:flight["stellar_transfer"]={"running":True}
                with db:
                    return ports.advance(p,dict(serial=1,frame=frame,flight=flight,speed=0))
            def at_pad(p,z,h,dock=""):
                return report(p,"mine_surface",(PAD[0],PAD[1]+h,PAD[2]+z),dock)
            for pilot in ("a","b","c"):
                with db:ports.clear(pilot,"BR-001")
                # A site label and the exact destination coordinates alone cannot validate a trip.
                self.assertEqual(at_pad(pilot,0,0,"mine_surface")["phase"],"cleared")
                report(pilot,"haven",(0,0,-40))
                report(pilot,"haven",(0,0,-100),transit=True)
                at_pad(pilot,300,120)
            self.assertEqual(ports.current("b")["berth"],"01")
            self.assertEqual(ports.current("c")["phase"],"approach")
            # Assigned B claims touchdown without descending and then on the other pad.
            self.assertEqual(at_pad("b",42,0,"mine_surface")["phase"],"assigned")
            at_pad("b",42,30)
            self.assertEqual(at_pad("b",0,0,"mine_surface")["phase"],"assigned")
            original=at_pad("b",42,0,"mine_surface")
            self.assertEqual(original["phase"],"docked")
            db.close()
            db=sqlite3.connect(path)
            cleanup.callback(db.close)
            ports=Berths(db)
            self.assertEqual(ports.current("b"),original)
            self.assertEqual(at_pad("c",300,120)["phase"],"approach")
            # C leaves the corridor before B releases berth 01.
            outside=at_pad("c",361,120)
            self.assertEqual((outside["phase"],outside["berth"]),("approach",""))
            at_pad("b",42,120)
            outside=at_pad("c",361,120)
            self.assertEqual((outside["phase"],outside["berth"]),("approach",""))
            returned=at_pad("c",360,120)
            self.assertEqual((returned["phase"],returned["berth"]),("assigned","01"))
            self.assertEqual(ports.current("a")["berth"],"02")

if __name__=="__main__":unittest.main()

