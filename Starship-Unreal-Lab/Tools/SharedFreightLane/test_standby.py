"""Production orders, loading and settlements at the two different time limits."""
from itertools import permutations
import unittest
import test_relief_release as original
from relief_world import A,B,D,H,M


class Standby(unittest.TestCase):
    def setUp(self):
        self.base=original.GiveWay()
        self.base.setUp()
        self.addCleanup(self.base.doCleanups)
        self.w=w=self.base.w
        self.give=self.base.quote()
        self.alt=w.quote(w.sign(B)["relief"]["haul"])
        self.assertEqual(self.alt["units"],12)

    def public(self):
        return next(c for c in self.w.look(D)["relief"]["calls"] if c["port"]==H)

    def check(self):
        w=self.w
        w.ledger()
        current=w.turn()
        self.assertEqual(w.q.sql("SELECT count(*) FROM relief_shift WHERE lot IS NULL AND turn<=?",(current-24,)).fetchone()[0],0)
        self.assertEqual(w.q.sql("SELECT count(*) FROM port_markets WHERE reserved_in<0").fetchone()[0],0)
        self.assertNotIn("freight",w.look(D)["relief"])

    def test_return_does_not_give_old_losses_a_new_clock(self):
        # 24th visible shift and 25th: only the oldest of six ages out.
        w=self.w
        first=w.q.sql("SELECT min(turn) FROM relief_shift WHERE port=?",(H,)).fetchone()[0]
        self.assertEqual(w.turn()-first,23)
        w.wait(1)
        self.assertEqual(w.turn()-first,24)
        before=self.public()
        w.call(A,"relief_release",op="return01",**self.give)
        after=self.public()
        self.assertEqual((before["short"],after["short"],after["due"]),(38,48,0))
        self.assertEqual(after["fades"],1)
        self.assertNotIn(first,[v[0] for v in w.q.sql("SELECT turn FROM relief_shift WHERE port=?",(H,))])
        self.check()

    def test_expired_rows_in_previous_save(self):
        w=self.w
        w.wait(10)
        w.call(A,"relief_release",op="return10",**self.give)
        # Reproduce a legacy same-turn save with a freed expired row.
        with w.g.db:
            w.q.sql("INSERT INTO relief_shift(port,turn,lot) VALUES(?,?,NULL)",(H,w.turn()-24))
        w.restart()
        self.assertEqual(self.public()["short"],48)
        self.assertEqual(w.look(A)["relief"]["freight"]["phase"],"released")
        self.check()

    def test_old_ticket_cannot_enrol_in_a_different_call(self):
        w=self.w
        w.wait(11)
        # Emulate another campaign at the same port with the same 48 U gap.
        with w.g.db:
            w.q.sql("UPDATE relief_call SET closed=? WHERE no=?",(w.turn(),self.give["batch"]))
            w.q.sql("INSERT INTO relief_call(port,opened) VALUES(?,?)",(H,w.turn()))
        self.assertNotEqual(self.public()["number"],self.give["batch"])
        self.assertEqual(w.look(A)["relief"]["freight"]["possible"],0)
        w.call(B,"relief_haul",expect=409,**self.alt)
        self.drop(A)
        self.assertEqual(self.public()["short"],48)
        self.assertEqual(w.look(A)["relief"]["mine"]["phase"],"missed")
        self.check()

    def drop(self,k):
        w=self.w
        w.leave(k)
        self.assertTrue(w.arrive(k))
        rec=w.unload(k)
        self.assertEqual(rec["net"],1827)
        for u in (12,4,8,12):
            self.assertEqual(w.stand(k,landed=dict(receipt=rec["receiptId"],upto=u))["landed"],12)
        return rec["receiptId"]

    def scenario(self,delay,order,trim=True):
        w=self.w
        w.wait(delay)
        terms=w.look(A)["relief"]
        status=terms["freight"]
        self.assertEqual((terms["holdTurns"],terms["lossTurns"]),(10,24))
        self.assertEqual((status["phase"],status["left"],status["booked"],status["possible"]),
                         ("due",1,12,0) if delay==10 else ("late",0,0,12))
        # Keep exactly one unclaimed 12 U load for the contested variant.
        # Do not alter the clock, protected slots, prices, cargo, or receipts.
        if trim:
            with w.g.db:
                w.q.sql("DELETE FROM relief_shift WHERE port=? AND lot IS NULL AND turn NOT IN "
                        "(SELECT turn FROM relief_shift WHERE port=? AND lot IS NULL ORDER BY turn DESC LIMIT 6)",(H,H))
        self.assertEqual(self.public()["short"],12 if trim else 48)
        self.check()
        gave=delay==10 and order.index("R")<order.index("L")
        booked=not trim or delay==10 or order.index("C")<order.index("L")
        for letter in order:
            if letter=="R":
                if "L" in order[:order.index("R")]:
                    # A delayed origin click after landing cannot release B.
                    w.call(A,"relief_release",expect=403,port=M,op="pass-last",**self.give)
                else:
                    w.call(A,"relief_release",expect=200 if gave else 409,op="pass-last",**self.give)
                    if gave:
                        self.assertEqual(w.look(A)["relief"]["freight"]["phase"],"released")
                        self.assertTrue(w.call(A,"relief_release",op="pass-last",**self.give)["duplicate"])
                        self.assertNotIn("haul",w.look(A)["relief"])
            elif letter=="C":
                ack=w.call(B,"relief_haul",expect=200 if booked else 409,op="backup01",**self.alt)
                if booked:
                    self.assertNotEqual(ack["lot"],self.give["lot"])
                    self.assertTrue(w.call(B,"relief_haul",op="backup01",**self.alt)["duplicate"])
                    if delay>10 and trim and "L" not in order[:order.index("C")]:
                        self.assertEqual(w.look(A)["relief"]["freight"]["possible"],0)
                else:self.assertNotIn("haul",w.look(B)["relief"])
            else:receipt=self.drop(A)
            self.check()
        other=self.drop(B)
        self.assertNotEqual(receipt,other)
        first=not gave and (delay==10 or not booked or not trim)
        self.assertEqual(self.public()["ready"],12*(first+booked))
        self.assertEqual(self.public()["due"],0)
        w.wait(3);w.restart()
        for k,uid,gets in ((A,receipt,first),(B,other,booked)):
            w.stand(k)
            self.assertEqual(w.ship(k,"deliver","mine_ore","BR-%03d"%w.serial[k])["receiptId"],uid)
            b=w.look(k)
            self.assertEqual(b["parts"]["held"],6 if gets else 0)
            self.assertEqual(sum(z["earned"]for z in b["relief"].get("statements",[])),6 if gets else 0)
        self.check()
        return dict(turn=delay,order=order,limited=trim,released=gave,backup=booked,firstShare=int(first)*6,secondShare=int(booked)*6)


def case(delay,order,trim):
    def exercise(self):self.scenario(delay,order,trim)
    return exercise

for turn in (10,11,24,25):
    for order in map("".join,permutations("RCL")):
        for limited in (True,False):
            setattr(Standby,"test_%02d_%s_%s"%(turn,order,"last" if limited else "full"),case(turn,order,limited))

if __name__=="__main__":unittest.main()
