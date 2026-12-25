"""An occupied three-door station, a fourth ship and another behind it."""
import unittest
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
import secrets
import test_haven_shelves
from test_joint import MarketCase,A,B,C,H
from district_channel import WAIT
from district_host import running
from private_room import visiting
D,E,F,G=("d4"*16,"e5"*16,"f6"*16,"f7"*16)


class BusyHarbour(MarketCase):
    restart=test_haven_shelves.Approaches.restart
    call=test_haven_shelves.Approaches.call
    depart=test_haven_shelves.Approaches.depart
    connect=test_haven_shelves.Approaches.connect
    inbound=test_haven_shelves.Approaches.inbound

    def send(self,k,path,**kw):
        if path=="position" and kw.get("pose"):
            p=kw["pose"]
            p.update(vessel="kestrel_k01",legDown=bool(p["flight"]["dock"]))
        return super().send(k,path,**kw)

    def pilots(self):
        for k,i in ((D,1),(E,2),(F,3),(G,1)):
            self.assertEqual(self.connect(k)["homePier"],i)
            self.pose(k)

    def line(self,k):
        return self.g.db.execute("SELECT line,phase,pier FROM district_haven WHERE pilot=?",(self.g.receipts.pilot_id(k),)).fetchone()

    def busy(self):
        permits={}
        for k in (A,B,C):
            p=self.call(k)
            self.assertEqual((p["phase"],p["queue"]),("granted",0))
            permits[k]=p["grant"]
        return permits

    def finish(self,permits):
        self.depart(A,permits[A],-10)
        self.assertEqual(self.call(G)["phase"],"queued")
        self.pose(A,"",(0,0,-85))

    def test_departure_rejoin_before_timeout_does_not_lose_order(self):
        self.pilots()
        gates=self.busy()
        self.assertEqual(self.call(D)["queue"],1)
        self.assertEqual(self.call(G)["queue"],2)
        old=self.session[D]
        row=self.line(D)
        self.now+=WAIT-1
        self.assertEqual(self.connect(D)["homePier"],1)
        self.send(D,"position",expect=409,session=old,seq=97,pose=None)
        held=self.call(D)
        self.assertNotIn("grant",held)
        self.assertEqual((self.line(D),held["queue"]),(row,1))
        self.finish(gates)
        grant=self.call(D)
        self.assertEqual(grant["phase"],"granted")
        self.assertNotIn(grant["grant"],gates.values())
        self.assertEqual(self.call(G)["queue"],1)
        self.assertEqual(self.call(D),grant)
        self.assertEqual(self.g.db.execute("SELECT COUNT(*) FROM district_haven WHERE phase='granted'").fetchone()[0],3)

    def test_queued_withdrawal_new_request_and_timeout_yield_priority(self):
        for mode in ("cancel","replace","late"):
            with self.subTest(mode=mode):
                self.pilots()
                self.busy()
                self.assertEqual(self.call(D)["queue"],1)
                self.assertEqual(self.call(G)["queue"],2)
                req=1
                if mode=="late":
                    self.now+=WAIT-1
                    self.call(G)
                    self.now+=2
                if mode=="cancel":
                    self.pose(D)
                    self.assertIsNone(self.line(D))
                if mode=="replace":req=2
                self.connect(D)
                self.assertEqual(self.call(D,req)["queue"],2)
                self.assertEqual(self.call(G)["queue"],1)
                for k in (D,G,A,B,C):self.pose(k)

    def test_return_pulse_during_short_rejoin_keeps_hold_not_permission(self):
        self.pilots()
        filing=self.inbound(D)
        stand=self.g.exit.fix(filing["slot"])
        gates=self.busy()
        def report(**extra):
            return self.pose(D,"",stand,H,**extra)["havenReturn"]
        held=report(havenReturn="auto")
        self.assertEqual((held["phase"],held["queue"]),("holding",1))
        row=self.line(D)
        self.assertEqual(row[1:],("holding",1))
        self.assertEqual(self.call(G)["queue"],2)
        self.now+=2
        re=self.connect(D)
        self.assertEqual((re["homePier"],re["havenReturn"]["slot"]),(1,filing["slot"]))
        pulse=report()
        self.assertEqual((pulse["phase"],pulse["queue"]),("holding",1))
        self.assertEqual(self.line(D),row)
        self.assertEqual(report(havenReturn="auto")["queue"],1)
        self.finish(gates)
        # The outgoing ship has given up the door, but still crosses
        # the arrival path. Line position alone does not give permission.
        near=report(havenReturn="auto")
        self.assertEqual((near["phase"],near["queue"]),("holding",0))
        self.pose(A,"",(0,0,-421))
        self.assertEqual(report(havenReturn="auto")["phase"],"final")
        self.assertEqual(self.call(G)["phase"],"queued")
        self.pose(D)
        self.assertEqual(self.call(G)["phase"],"granted")
        self.assertFalse(self.g.db.execute("SELECT COUNT(*) FROM district_home_fix").fetchone()[0])

    def test_idle_rejoin_neither_renews_nor_turns_a_hold_into_a_permit(self):
        self.pilots()
        stand=self.g.exit.fix(self.inbound(D)["slot"])
        self.busy()
        self.assertEqual(self.pose(D,"",stand,H,havenReturn="auto")["havenReturn"]["queue"],1)
        self.call(G)
        self.connect(D)
        self.now+=WAIT-1
        self.assertEqual(self.pose(D,"",stand,H)["havenReturn"]["phase"],"holding")
        self.call(G)
        self.now+=2
        self.assertEqual(self.pose(D,"",stand,H)["havenReturn"]["phase"],"filed")
        self.assertIsNone(self.line(D))
        self.assertEqual(self.pose(D,"",stand,H,havenReturn="auto")["havenReturn"]["queue"],2)
        self.pose(D,"",stand,H,havenReturn="manual")
        self.assertIsNone(self.line(D))

    def test_departure_grant_is_never_portable_between_sessions(self):
        self.pilots()
        gates=self.busy()
        self.call(D)
        self.connect(A)
        self.depart(A,gates[A],expect=422)
        self.assertEqual(self.call(A)["phase"],"queued")
        self.assertEqual(self.call(D)["phase"],"granted")
        self.assertNotEqual(self.call(D)["grant"],gates[A])

class LiveHarbour(unittest.TestCase):
    def test_fourth_of_seven_rejoins_real_local_world(self):
        # Actual independent loopback connections and one replaced session.
        # No UE, fabricated positions, real service and server clock.
        with TemporaryDirectory() as d, running(Path(d)/"sector.db","127.0.0.1",
                "harbour-busy",local=True) as (authority,invite), ExitStack() as stack:
            def pilot(k,pier):
                q=BusyHarbour()
                q.session,q.seq={},{}
                q.g=stack.enter_context(visiting(invite,"harbour-busy",local=True,district=True))
                q.g.hello(k)
                self.assertEqual(q.connect(k)["homePier"],pier)
                return q
            keys=[secrets.token_hex(16) for _ in range(7)]
            fleet=[pilot(k,n%3+1) for n,k in enumerate(keys)]
            for q,k in zip(fleet,keys):q.pose(k)
            gates=[q.call(k) for q,k in zip(fleet,keys)]
            self.assertEqual([row["queue"] for row in gates],[0,0,0,1,1,1,2])
            self.assertEqual(sum("grant" in row for row in gates),3)
            # The current owner's session wins without acquiring a new line.
            d=keys[3]
            back=pilot(d,1)
            self.assertEqual(back.call(d)["queue"],1)
            self.assertEqual(fleet[6].call(keys[6])["queue"],2)
            fleet[3].pose(d,expect=409,havenExit={"request":1})
            fleet[0].depart(keys[0],gates[0]["grant"],-11)
            self.assertEqual(back.call(d)["phase"],"queued")
            fleet[0].pose(keys[0],"",(0,0,-111))
            self.assertEqual(back.call(d)["phase"],"granted")
            self.assertEqual(fleet[6].call(keys[6])["queue"],1)
            with authority.lock:
                self.assertEqual(authority.db.execute(
                    "SELECT COUNT(DISTINCT pier),COUNT(*) FROM district_haven WHERE phase='granted'").fetchone(),(3,3))

