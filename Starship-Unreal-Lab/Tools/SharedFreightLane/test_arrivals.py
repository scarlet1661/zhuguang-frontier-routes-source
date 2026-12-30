"""Local databases only. Drive live Quay and FreightLane, never an installed save."""
import json
import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import test_joint as flow

H, M = flow.H, flow.M
P, Q = 'pilot-internal-01', 'pilot-internal-02'


def paid(q, pilot=P, job="BR-001", token="private_receipt", n=8):
    route=(M,H,None,n,None)
    for phase in ("register","load","pay"):
        q.freight(pilot,job,route,phase,token if phase=="pay" else None)


class Receipts(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"book.sqlite"
        self.clock=240
        self.db=None
        self.open()
        self.addCleanup(lambda:self.db.close())

    def open(self):
        if self.db:self.db.close()
        self.db=sqlite3.connect(self.path)
        self.q=flow.market.Quay(self.db,lambda:self.clock)

    def post(self, n, token="private_receipt", pilot=P, dock=H):
        return self.q.landed(pilot,dock,dict(receipt=token,upto=n))

    def page(self, pilot=P, port=H, before=0, mine=False):
        return self.q.snapshot(pilot,port,0,dict(before=before,mine=mine))["arrivals"]

    def test_payment_is_not_stock_partial_and_reconnect(self):
        with self.db:
            paid(self.q)
            self.assertEqual(self.page()["entries"],[])
            self.assertEqual(self.q.row(H,"ore")[:2],(12,8))
            for value in (True,1,-4,12,4.0):self.post(value)
            self.post(4,dock=M)
            self.post(4,pilot=Q)
            self.assertEqual(self.page()["entries"],[])
            self.assertEqual(self.post(4),4)
            self.assertEqual(self.post(4),4)
        self.open()
        with self.db:
            self.assertEqual(self.post(8),8)
            self.assertEqual(self.post(4),8)
            self.assertEqual(self.post(8),8)
            self.assertEqual(self.q.row(H,"ore")[:2],(20,0))
            mine=self.page(mine=True)["entries"]
            self.assertEqual([(x["ticket"],x["qty"],x["upto"],x["total"],x["before"],x["after"])
                              for x in mine],[(1,4,8,8,16,20),(1,4,4,8,12,16)])
            self.assertFalse(self.page(Q,mine=True)["entries"])
            peer=self.page(Q)
            self.assertTrue(all(not x["mine"] for x in peer["entries"]))
            for secret in (P,Q,"private_receipt","BR-001"):self.assertNotIn(secret,json.dumps(peer))
            self.assertFalse(self.page(port=M)["entries"])

    def test_rollback_then_exact_retry(self):
        with self.db:paid(self.q)
        self.db.execute("""CREATE TRIGGER trouble BEFORE INSERT ON quay_arrivals
                           BEGIN SELECT RAISE(ABORT,'full'); END""")
        with self.assertRaises(sqlite3.IntegrityError), self.db:self.post(8)
        self.assertEqual(self.q.row(H,"ore")[:2],(12,8))
        self.assertEqual(self.q.rack_mark(P,"private_receipt"),0)
        self.db.execute("DROP TRIGGER trouble")
        with self.db:self.post(8)
        self.open()
        self.assertEqual(self.page()["entries"][0]["qty"],8)

    def test_history_cursor_sorted_and_no_cross_owner_injection(self):
        with self.db:
            for index in range(5):
                pilot=(P,Q)[index%2]
                ref="dock-"+str(index)
                paid(self.q,pilot,ref,ref,4)
                self.post(4,ref,pilot)
            a=self.page()
            self.assertEqual([r['seq'] for r in a['entries']],[5,4,3])
            paid(self.q,Q,'late','late',4)
            self.post(4,'late',Q)
            b=self.page(before=a["earlier"])
            self.assertEqual([r['seq'] for r in b['entries']],[2,1])
            self.assertEqual(b["earlier"],0)
            self.assertEqual([r['seq'] for r in self.page(mine=True)['entries']],[5,3,1])
            for bad in [True,[],dict(before=0,mine=True,owner=Q),dict(before=-1,mine=True),
                        dict(before=2**100,mine=False),dict(before=False,mine=True),dict(before=0,mine=1)]:
                self.assertNotIn("arrivals",self.q.snapshot(P,H,0,bad))
            self.assertNotIn("arrivals",self.q.snapshot(P,H,0))

    def test_partial_pre_upgrade_receipt_remains_unknown(self):
        with self.db:
            paid(self.q)
            self.post(4)
            self.db.execute("DROP TABLE quay_arrivals")
        self.open()
        with self.db:self.post(8)
        self.open()
        part,old=self.page()["entries"]
        self.assertTrue(old["legacy"])
        self.assertNotIn("before",old)
        self.assertNotIn("filled",old)
        self.assertEqual((old["qty"],part["before"],part["total"],part["ticket"]),(4,16,8,old["ticket"]))

    def test_no_second_material_first_in_the_same_turn(self):
        with self.db:
            self.q.change(H,"ore",-12)
            paid(self.q)
            self.post(4)
            self.q.change(H,"ore",-4)
            self.post(8)
            newest,oldest=self.page()["entries"]
            self.assertTrue(oldest["filled"])
            self.assertFalse(newest["filled"])
            self.q.change(H,"ore",-4)
            self.q._tick(1)
            paid(self.q,Q,"again","new",4)
            self.post(4,"new",Q)
            self.assertTrue(self.page()["entries"][0]["filled"])

    def test_relief_split_excludes_workshop(self):
        # The live relief saga is covered by test_relief. Pin the split at this seam.
        class Hopper:
            @staticmethod
            def receive(who,ticket,start,end):
                return min(end,3)-min(start,3)
        with self.db:
            self.q.change(H,"ore",-12)
            paid(self.q)
            self.q.relief=Hopper()
            self.post(4)
            self.post(8)
            self.q.relief=None
            b,a=self.page()["entries"]
            self.assertEqual((a["before"],a["after"],a["workshop"],a["filled"]),(0,1,3,False))
            self.assertEqual((b["before"],b["after"],b["workshop"],b["filled"]),(1,5,0,True))

    def test_docked_lane_reads_server_report_only_on_request(self):
        p=flow.MarketCase()
        self.addCleanup(p.doCleanups)
        p.setUp()
        p.freight_leg(1,140)
        packet=p.drop(flow.A,0,0,M,1,board=True,arrivals={"mine":True,"before":0})
        rows=packet["board"]["arrivals"]["entries"]
        self.assertEqual([row["qty"] for row in rows],[4,4])
        self.assertEqual(len({row["ticket"] for row in rows}),1)
        self.assertEqual(rows[0]["total"],8)
        self.assertNotIn("arrivals",p.board(flow.A,M))

    def test_wharf_trade_not_booked_before_unload(self):
        p=flow.MarketCase()
        self.addCleanup(p.doCleanups)
        p.setUp()
        p.deal(flow.A,"buy-0001")
        p.now+=16
        b=p.board(flow.A)
        p.deal(flow.A,"sell-0001","sell",2,b["parts"]["revision"])
        def entries():
            return p.send(flow.A,"quay/board",port=H,arrivals=dict(mine=True,before=0))["arrivals"]["entries"]
        self.assertEqual(entries(),[])
        p.now+=16
        item,=entries()
        self.assertEqual((item["qty"],item["kind"],item["after"]-item["before"]),(2,"sale",2))

    def test_real_relief_unloads_enter_the_bench_not_the_shelf(self):
        from test_relief import Relief, A, E, LEG
        case=Relief()
        self.addCleanup(case.doCleanups)
        w=case.dry_haven()
        case.at_mine(w,A)
        case.ore(w,A)
        w.leave(A)
        w.now+=LEG
        w.arrive(A)
        ref=w.unload(A,4)["receiptId"]
        for mark in (4,8,8,4,12,12,8):
            w.restart()
            w.stand(A,landed=dict(receipt=ref,upto=mark))
        query=dict(mine=True,before=0)
        report=w.stand(A,board=True,arrivals=query)["board"]["arrivals"]["entries"]
        self.assertEqual([x["upto"] for x in report],[12,8,4])
        self.assertEqual(sum(x["workshop"] for x in report),12)
        self.assertTrue(all(x["before"]==x["after"] and not x["filled"] and x["mine"]for x in report))
        self.assertEqual(len({x["ticket"] for x in report}),1)
        theirs=w.stand(E,board=True,arrivals=query)["board"]["arrivals"]["entries"]
        self.assertFalse(any(x["ticket"]==report[0]["ticket"] for x in theirs))
        w.ledger()
