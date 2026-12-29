"""T0075. Real district transactions under a disposable world, synthetic opening capital and clock."""
import unittest
import relief_world as rw
from relief_world import A,B,C,D,E,F,H,M,SHIFT,LEG


class Statements(unittest.TestCase):
    def world(self,kind,room):
        w=rw.World().start(depot=False)
        self.addCleanup(w.doCleanups)
        w.look(D)
        # Only the test float is larger. Stock, tickets, reserved space, price
        # and capacity all come from ordinary purchases and real settlement.
        with w.g.db:
            self.assertEqual(w.q.sql("UPDATE quay_accounts SET balance=3000 WHERE pilot=?",(w.id(D)+"@"+H,)).rowcount,1)
        input_units=4 if kind=="stock" else 0
        if input_units:w.take(D,"ore",input_units)
        if 8-room>input_units:w.take(D,"parts",8-room-input_units)
        w.build()
        w.wait(40)
        self.assertEqual(w.look(D)["ore"]["pilot_hold_free"],room)
        if kind=="stock":
            desk=w.look(D)["relief"]
            call=next(i for i in desk["calls"] if i["port"]==H)
            offer=next(p for p in desk["stockEstimates"] if p["units"]==4)
            payload=dict(units=4,batch=call["number"])
        else:
            w.ballast(D);w.leave(D,False);w.now+=LEG
            self.assertTrue(w.arrive(D))
            desk=w.sign(D)["relief"]
            offer=desk["haulEstimate"]
            payload=w.quote(desk["haul"])
            self.assertEqual((payload["units"],desk["haul"]["port"]),(12,H))
        return w,offer,payload

    def book(self,w,kind,fields):
        ack=w.call(D,"relief_"+kind,op="book-once",**fields)
        if kind=="haul":
            w.leave(D);w.now+=LEG
            self.assertTrue(w.arrive(D))
            self.assertEqual(w.unload(D)["net"],1827)
        return ack["lot"]

    @staticmethod
    def ledger(w):
        return [w.q.sql("SELECT * FROM "+table+" ORDER BY rowid").fetchall() for table in
             ("relief_estimate","relief_allocation","relief_lot","relief_shift","quay_accounts",
              "pilot_holdings","quay_basis","quay_sales","quay_requests","port_markets")]

    def scenario(self,kind,room,extra=0):
        w,offer,req=self.world(kind,room)
        space=room+(4 if kind=="stock" else 0)
        self.assertEqual(offer,dict(units=req["units"],free=room,room=space,keep=min(6,space),sell=max(0,6-space)))
        lot=self.book(w,kind,req)
        if extra:w.take(D,"parts",extra)
        initial=w.look(D)
        self.assertNotIn("statements",initial["relief"])
        self.assertEqual(initial["parts"]["pilot_hold_free"],space-extra)
        # Advance the world in this captain's absence. Someone else's request
        # must trigger the entire catch-up before this captain ever returns.
        w.g.db.close();w.g=None;w.now+=SHIFT*4;w.restart()
        self.assertNotIn("statements",w.look(E)["relief"])
        self.assertEqual(w.q.sql("SELECT phase FROM relief_lot WHERE no=?",(lot,)).fetchone(),("done",))
        board=w.look(D)
        bill,=board["relief"]["statements"]
        kept=min(space-extra,6);sold=6-kept
        self.assertEqual((bill["lot"],bill["port"],bill["kind"],bill["used"],bill["earned"],
                          bill["kept"],bill["sold"],bill["estimate"]),(lot,H,kind,req["units"],6,kept,sold,offer))
        self.assertEqual(board["parts"]["held"],initial["parts"]["held"]+kept)
        self.assertEqual(board["parts"]["pilot_balance"],initial["parts"]["pilot_balance"]+bill["paid"])
        self.assertEqual(board["parts"]["pilot_hold_free"],space-extra-kept)
        entries=bill["lines"]
        self.assertEqual(len(entries),6 if kind=="haul" else 2)
        self.assertEqual(len({v["number"] for v in entries}),len(entries))
        avail=space-extra
        proceeds=0
        # Use opening public inventory to independently reprice every sale.
        rack=initial["parts"]["available"]
        for i in entries:
            self.assertEqual(i["free"],avail)
            self.assertEqual(i["sold"]+i["kept"],1 if kind=="haul" else 3)
            self.assertEqual(i["kept"],min(avail,i["sold"]+i["kept"]))
            if i["sold"]:
                price=70+18-32*rack//initial["parts"]["capacity"]
                self.assertEqual((i["bid"],i["reason"],i["paid"]),(price,"hold-full",price*i["sold"]))
                proceeds+=i["paid"]
            else:
                self.assertTrue({"reason","paid","bid"}.isdisjoint(i))
            avail-=i["kept"]
            rack+=3-i["kept"]
        self.assertEqual(proceeds,bill["paid"])
        sales=w.q.sql("SELECT units,proceeds FROM quay_sales WHERE owner=? AND source=-2 ORDER BY rowid",(w.id(D)+"@"+H,)).fetchall()
        self.assertEqual(sales,[(x["sold"],x["paid"]) for x in entries if x["sold"]])
        w.ledger()
        before=self.ledger(w)
        w.restart()
        self.assertEqual(w.look(D)["relief"]["statements"],[bill])
        replay=w.call(D,"relief_"+kind,port=M if kind=="haul" else H,op="book-once",**req)
        self.assertTrue(replay["duplicate"])
        self.assertEqual(replay["lot"],lot)
        self.assertEqual(self.ledger(w),before)
        return bill

    def test_port_stock_and_incoming_freight_capacity(self):
        for kind in ("stock","haul"):
            for room in (0,1,3):
                with self.subTest(kind=kind,room=room):
                    bill=self.scenario(kind,room)
                    if kind=="haul":self.assertGreater(len({e["bid"] for e in bill["lines"] if e["sold"]}),1)

    def test_room_changes_during_absence(self):
        for n in (0,1,3):
            with self.subTest(room=n):
                bill=self.scenario("stock",3,7-n)
                self.assertEqual((bill["estimate"]["sell"],bill["kept"],bill["sold"]),(0,n,6-n))

    def test_insert_failure_rolls_back_work_and_payment(self):
        w,offer,req=self.world("stock",0)
        self.book(w,"stock",req)
        before=self.ledger(w)
        w.now+=SHIFT
        w.q.sql("CREATE TEMP TRIGGER fail BEFORE INSERT ON relief_allocation WHEN NEW.piece=2 BEGIN SELECT RAISE(ABORT,'disk'); END")
        w.board(D,expect=503)
        self.assertEqual(self.ledger(w),before)
        w.q.sql("DROP TRIGGER fail")
        row=w.look(D)["relief"]["statements"][0]
        self.assertEqual((row["kept"],row["sold"],len(row["lines"])),(4,2,2))

    def test_legacy_receipt_has_no_invented_unit_price(self):
        w,_,req=self.world("stock",0)
        self.book(w,"stock",req)
        before=w.wait(1)["relief"]["mine"]
        with w.g.db:
            for t in ("relief_estimate","relief_allocation"):w.q.sql("DROP TABLE "+t)
        w.restart()
        bill=w.look(D)["relief"]["statements"][0]
        self.assertNotIn("estimate",bill)
        self.assertEqual(bill["legacy"],{k:before[k] for k in ("kept","sold","paid")})
        self.assertEqual(bill["lines"],[])
        self.assertGreater(bill["paid"],0)

    def test_preview_includes_unposted_buys_and_does_not_activate_foreign_account(self):
        w,_,req=self.world("stock",3)
        rev=w.look(D)["parts"]["revision"]
        w.deal(D,"pending-buy",units=3,rev=rev)
        self.assertEqual(w.look(D)["relief"]["stockEstimates"][-1],dict(free=0,room=4,units=4,keep=4,sell=2))
        key=w.id(F)+"@"+M
        def exists():return w.q.sql("SELECT count(*) FROM quay_accounts WHERE pilot=?",(key,)).fetchone()[0]
        self.assertEqual(exists(),0)
        self.assertEqual(w.q.relief.estimate(w.id(F),M,"haul",8),dict(units=8,free=8,room=8,keep=8,sell=0))
        self.assertEqual(exists(),0)

if __name__=="__main__":unittest.main()
