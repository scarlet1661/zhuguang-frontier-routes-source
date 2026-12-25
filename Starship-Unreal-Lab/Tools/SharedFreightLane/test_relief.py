"""Make-up shifts through the server's real entry point, on throwaway data. python -B tests/test_relief.py"""
from concurrent.futures import ThreadPoolExecutor
import random
import unittest

import relief_world as live
from relief_world import A,B,C,D,E,F,H,M,SHIFT,LEG


class Relief(unittest.TestCase):
    def world(self,**kw):
        w=live.World().start(**kw)
        self.addCleanup(w.doCleanups)
        return w

    def one(self,w,text,*args):return w.q.sql(text,args).fetchone()
    def lots(self,w):return w.q.sql("SELECT pilot,port,units,landed,used,kept,sold,phase FROM relief_lot ORDER BY no").fetchall()
    def tables(self,w):
        return [w.q.sql("SELECT * FROM "+t+" ORDER BY 1,2").fetchall() for t in
                ("relief_call","relief_lot","relief_shift","relief_line","port_markets","pilot_holdings","quay_accounts","quay_counters")]
    def called(self,w,port):return next((c for c in w.look(D)["relief"]["calls"] if c["port"]==port),None)

    def dry_haven(self,**kw):
        w=self.world(**kw);w.wait(40)
        self.assertEqual((self.called(w,H)["short"],self.called(w,M)),(48,None))
        return w

    def at_mine(self,w,*crew):
        for k in crew:
            w.ballast(k);w.leave(k,False)
        w.now+=LEG
        for k in crew:self.assertTrue(w.arrive(k))

    def ore(self,w,k):
        """Sign ore at Stone Ridge and promise it. The other pad user may still be parked."""
        offer=w.sign(k)["relief"]["haul"]
        return w.call(k,"relief_haul",**w.quote(offer))

    # -- ten cycles and different shortages ------------------------------------

    def test_shortages_come_and_go_from_an_empty_world(self):
        w=self.world(depot=False)
        self.assertEqual(w.look(D)["relief"],{})
        w.wait(60)                                  # nothing is recorded before the depot exists
        self.assertEqual(self.one(w,"SELECT count(*) FROM relief_shift"),(0,))
        w=self.world()
        total=w.ledger();seen=[];log=[]
        def phase(shifts,*plans):
            w.fly([p for p in plans],w.now+shifts*SHIFT)
            self.assertEqual(w.ledger(),total)
            seen.extend(c for c in w.q.sql("SELECT no,port FROM relief_call").fetchall() if c not in seen)
        phase(40)                                                       # nobody flies: Haven runs out of ore
        phase(14,*(w.freighter(k,i*30,log=log,trips=4) for i,k in enumerate((A,E,F))))
        self.assertGreater(self.one(w,"SELECT made FROM relief_call WHERE port=?",H)[0],18)
        phase(60,*(w.freighter(k,i*30,log=log,ore_only=True) for i,k in enumerate((A,B,C))))   # all chase ore: Stone Ridge runs out of parts
        self.assertEqual(w.q.row(M,"parts")[0],0)
        self.assertTrue(self.called(w,M))
        phase(30,*(w.freighter(k,i*30,log=log) for i,k in enumerate((D,E,F))))
        self.assertGreater(self.one(w,"SELECT max(made) FROM relief_call WHERE port=?",M)[0],12)
        phase(140)                                                      # everyone leaves again, both ports run down
        ports=[p for _,p in seen]
        self.assertGreaterEqual(len(ports),3);self.assertEqual(set(ports),{H,M})
        self.assertGreater(w.turn(),10);self.assertGreater(len(log),10)

    # -- division of labour ------------------------------------------------------

    def test_reserved_is_not_flying_and_unloaded_is_not_in_transit(self):
        w=self.dry_haven()
        self.at_mine(w,A,E)
        self.ore(w,A)
        self.ore(w,E)
        def check(held,away,arrived,ready):
            c=self.called(w,H)
            self.assertEqual((c["awaiting"],c["flying"],c["receiving"],c["ready"]),
                             (held,away,arrived,ready))
            self.assertEqual(c["due"],held+away+arrived)
            self.assertEqual(c["short"],24)
        check(24,0,0,0)
        self.assertEqual(w.look(E)["relief"]["mine"]["dispatch"],"booked")
        w.ship(A,"load",*w.route(A))
        check(24,0,0,0)
        self.assertEqual(w.look(A)["relief"]["mine"]["dispatch"],"apron")
        w.leave(A,load=False)
        check(12,12,0,0)
        w.restart()
        check(12,12,0,0)
        w.arrive(A)
        check(12,0,12,0)
        w.unload(A,upto=4)
        check(12,0,8,4)
        self.assertEqual(w.look(A)["relief"]["mine"]["dispatch"],"receiving")
        w.unload(A)
        check(12,0,0,12)
        w.leave(E)
        check(0,12,0,12)
        w.ledger()

    def test_three_ships_old_and_new_each_earn_their_own_part(self):
        w=self.dry_haven();goods=w.goods()
        before={k:w.look(k)["parts"] for k in (A,E,F)}
        self.at_mine(w,A,E)
        for k in (A,E):
            got=self.ore(w,k);self.assertEqual((got["site"],got["count"]),(H,12))
        self.assertEqual(self.called(w,H)["due"],24);w.ledger()
        for k in (A,E):w.leave(k)
        self.at_mine(w,F);self.ore(w,F);w.leave(F)
        w.now+=LEG
        for k in (A,E,F):
            w.arrive(k)
            self.assertEqual(w.unload(k)["net"],1827)      # the freight contract itself is unchanged
        ready=self.called(w,H)
        self.assertEqual((ready["due"],ready["ready"],ready["crew"]),(0,36,3))
        for k in (A,E,F):self.assertEqual(w.look(k)["parts"]["held"],0)    # landed is not yet made
        w.wait(3)
        for k in (A,E,F):
            desk=w.look(k)
            self.assertEqual((desk["parts"]["held"],desk["parts"]["pilot_balance"]),(6,before[k]["pilot_balance"]))
            self.assertEqual(desk["relief"]["mine"]["phase"],"done")
            self.assertEqual(desk["parts"]["costs"],[])                   # a share has no invented purchase price
        sent=self.one(w,"SELECT sent FROM relief_line WHERE port=?",H)[0]
        self.assertEqual(w.q.row(H,"parts")[0]+sent,before[A]["available"]+36)
        self.assertEqual(w.ledger(),goods)
        self.assertNotIn(w.id(A)[:12],str(w.look(D)["relief"]))

    def test_partial_landing_timeout_replacement_and_late_remainder(self):
        # Two arrivals, one disconnected crane, then another independent pilot.
        # Advance public time via the bystander's board, not the absent ship.
        w=self.dry_haven()
        original=w.goods()
        self.at_mine(w,A,E)
        for k in A,E:
            self.ore(w,k)
            w.leave(k)
        w.now+=LEG
        for k in A,E:self.assertTrue(w.arrive(k))
        first=w.unload(A,4)
        self.assertEqual((first["net"],w.unload(E)["net"]),(1827,1827))
        at_door=self.called(w,H)
        self.assertEqual((at_door["due"],at_door["ready"],at_door["crew"]),(8,16,2))
        self.assertEqual(w.ledger(),original)
        w.restart()
        w.wait(11)
        expired=self.called(w,H)
        self.assertEqual((expired["made"],expired["due"],expired["toPilots"],expired["toPort"]),(8,0,8,16))
        self.at_mine(w,F)
        self.assertEqual(self.ore(w,F)["count"],12)
        w.leave(F)
        w.now+=LEG
        self.assertTrue(w.arrive(F))
        self.assertEqual(w.unload(F)["net"],1827)
        w.wait(3)
        end=w.look(D)["relief"]["last"]
        self.assertEqual((end["crew"],end["made"],end["number"]),(3,14,at_door["number"]))
        self.assertNotIn("share",end)
        self.assertEqual(w.ledger(),original)
        self.assertEqual(w.look(A)["ore"]["reserved_in"],8)
        self.assertEqual(w.look(A)["relief"]["last"]["share"]["landed"],4)
        before=[w.look(k)["parts"]["pilot_balance"] for k in (A,E,F,D)]
        for n in (4,8,8,12,12):
            self.assertEqual(w.stand(A,landed=dict(receipt=first["receiptId"],upto=n))["landed"],n)
        self.assertEqual(w.look(A)["ore"]["reserved_in"],0)
        w.restart()
        self.assertEqual(w.look(D)["relief"]["last"],end)
        self.assertEqual([w.look(k)["parts"]["held"] for k in (A,E,F,D)],[2,6,6,0])
        self.assertEqual([w.look(k)["parts"]["pilot_balance"] for k in (A,E,F,D)],before)
        self.assertEqual(w.ledger(),original)

    def test_local_stock_has_a_cost_and_a_use(self):
        w=self.world(depot=False);w.take(D,"ore",4);w.build()      # bought early, before the port ran out
        paid=w.look(D)["ore"]["costs"][-1]
        w.wait(40);goods=w.goods()
        view=w.look(D);self.assertEqual(view["relief"]["stock"],dict(good="ore",units=4,step=2))
        batch=self.called(w,H)["number"]
        for bad,code in ((1,400),(True,400),(0,400),(10,400),(8,409)):w.call(D,"relief_stock",code,units=bad,batch=batch)
        w.call(D,"relief_stock",400,units=2,batch=batch,total=999);w.call(E,"relief_stock",409,units=2,batch=batch)
        w.call(D,"offer",good="ore",units=2,revision=view["ore"]["revision"])
        w.call(D,"relief_stock",409,units=4,batch=batch)            # listed goods stay promised to the buyer
        got=w.call(D,"relief_stock",units=2,batch=batch)
        self.assertEqual(got["cost"],view["ore"]["costs"][3]-view["ore"]["costs"][1])
        self.assertEqual(w.ledger(),goods)
        w.wait(1);desk=w.look(D)
        self.assertEqual((desk["parts"]["held"],desk["ore"]["held"]),(3,2))
        self.assertEqual(desk["parts"]["costs"][-1],got["cost"])          # every credit of the cost follows the output
        self.assertLess(got["cost"],paid);self.assertEqual(w.ledger(),goods)

    def test_two_lots_aggregate_by_caller_and_call_across_restart(self):
        w=self.world(depot=False)
        w.take(D,"ore",4);w.build();w.wait(40)
        batch=self.called(w,H)["number"]
        for _ in range(2):w.call(D,"relief_stock",units=2,batch=batch)
        def here(k):return next(x for x in w.look(k)["relief"]["calls"] if x["port"]==H)
        own=here(D)["share"]
        self.assertEqual((own["units"],own["landed"],own["used"],own["phase"]),(4,4,0,"in"))
        self.assertEqual(own["call"],here(D)["number"])
        self.assertEqual(w.look(D)["relief"]["mine"]["units"],2)
        self.assertNotIn("share",here(E))
        w.restart()
        self.assertEqual(here(D)["share"],own)
        w.wait(1)
        own=here(D)["share"]
        self.assertEqual((own["used"],own["kept"],own["phase"]),(4,6,"done"))
        self.assertEqual(w.look(D)["parts"]["held"],6)
        self.assertNotIn("share",here(E))

    def test_second_shortage_needs_room_as_well_as_parts(self):
        """One part becomes three ore, so Stone Ridge also needs ships that clear its rack."""
        w=self.world()
        w.fly([w.freighter(k,i*30,ore_only=True) for i,k in enumerate((A,B,C))],w.now+70*SHIFT)
        call=self.called(w,M);self.assertEqual((call["good"],call["short"],call["load"]),("parts",24,8))
        fresh=(D,E)
        for k in fresh:
            offer=w.sign(k)["relief"]["haul"];self.assertEqual((offer["port"],offer["units"]),(M,8))
            w.call(k,"relief_haul",**w.quote(offer));w.leave(k)
        w.now+=LEG
        parked=[k for k in (A,B,C) if w.where[k][0]==M]
        for k in parked:w.ballast_home(k)
        for k in fresh:self.assertTrue(w.arrive(k));self.assertEqual(w.unload(k)["net"],1540)
        w.wait(1);self.assertGreater(self.one(w,"SELECT sum(used) FROM relief_lot WHERE port=?",M)[0],0)
        w.wait(8);self.assertEqual(w.look(D)["ore"]["held"],8)
        self.assertGreater(w.q.row(M,"ore")[0],24)

        # With the rack nearly full the feed waits without being lost, and a ship that takes ore speeds it up.
        w=self.world()
        w.fly([w.freighter(k,i*30,ore_only=True) for i,k in enumerate((A,B,C))],w.now+70*SHIFT)
        for k in (A,B,C):
            if w.where[k][0]==M:w.ballast_home(k)
        w.q.change(M,"ore",46-w.q.row(M,"ore")[0])
        offer=w.sign(D)["relief"]["haul"];w.call(D,"relief_haul",**w.quote(offer));w.leave(D);w.now+=LEG
        w.arrive(D);w.unload(D);w.wait(3)
        ready=self.called(w,M)["ready"];self.assertGreaterEqual(ready,6)
        w.sign(D);w.wait(1);self.assertLessEqual(self.called(w,M)["ready"],ready-4)

    # -- a world that neither clogs nor dies -----------------------------------------

    def test_steady_freight_never_jams_the_racks(self):
        for sink in (False,True):
            w=self.world();log=[]
            if not sink:w.q.relief.outbound=lambda port:0          # today's economy, for contrast
            total=w.goods()
            w.fly([w.freighter(k,i*30,log=log) for i,k in enumerate((A,B,C))],w.now+240*SHIFT)
            late=[t for t,_,_ in log if t>w.turn()-80]
            self.assertEqual(w.goods(),total)
            if sink:self.assertGreater(len(late),12)
            else:self.assertEqual(late,[])

    def test_an_abandoned_world_can_always_be_revived(self):
        w=self.world();w.wait(600)
        self.assertEqual({p:self.called(w,p)["short"] for p in (H,M)},{H:48,M:24})
        self.assertGreaterEqual(w.q.row(H,"parts")[0],24);self.assertEqual(w.q.row(M,"ore")[0],36)   # three loads each way remain
        total=w.goods();w.wait(60);self.assertEqual(w.goods(),total)
        w.fly([w.freighter(k,i*30) for i,k in enumerate((D,E,F))],w.now+25*SHIFT)
        made=dict(w.q.sql("SELECT port,sum(made) FROM relief_call GROUP BY port"))
        self.assertGreater(made[H],12);self.assertGreater(made[M],12)
        for port,(feed,need,_) in live.FEED.items():self.assertGreaterEqual(w.q.row(port,feed)[0],need)
        w.ledger()

    # -- alone, absent, abusive -------------------------------------------------

    def test_a_lone_hauler_keeps_the_same_living(self):
        result=[]
        for helps in (False,True):
            w=self.dry_haven();log=[]
            w.fly([w.freighter(A,0,helps,log)],w.now+60*SHIFT)
            result.append((len(log),self.one(w,"SELECT count(*),sum(reward) FROM freight_receipts WHERE pilot_id=?",w.id(A))))
            w.ledger()
        self.assertEqual(result[0],result[1])

    def test_keeping_a_port_dry_does_not_pay_twice(self):
        w=self.dry_haven()
        w.fly([w.freighter(A)],w.now+30*SHIFT)
        made=self.one(w,"SELECT sum(made) FROM relief_call")[0]
        self.assertLessEqual(made,28)
        w.q.sql("UPDATE port_markets SET qty=0 WHERE port=? AND good='ore'",(H,))
        w.q.sql("UPDATE relief_line SET fed=0 WHERE port=?",(H,))
        w.wait(60)
        self.assertEqual(self.one(w,"SELECT count(*) FROM relief_shift WHERE port=?",H),(0,))
        self.assertIsNone(self.called(w,H))
        w.q.change(H,"ore",2);w.wait(40)        # the town ran again by itself, so later losses are real ones
        self.assertEqual(self.called(w,H)["short"],48)

    def test_nobody_gets_credit_for_a_natural_recovery(self):
        w=self.dry_haven()
        w.fly([w.freighter(k,i*30,False) for i,k in enumerate((A,B,C))],w.now+40*SHIFT)
        last=w.look(D)["relief"]["last"]
        self.assertEqual((last["port"],last["made"],last["crew"]),(H,0,0));self.assertGreater(last["faded"],0)
        self.assertEqual(self.lots(w),[])
        self.assertEqual(self.one(w,"SELECT count(*) FROM quay_sales WHERE source=-2"),(0,))

    def test_broken_promise_frees_the_place_and_keeps_the_contract(self):
        for crowded in (False,True):
            w=self.dry_haven();self.at_mine(w,A);self.ore(w,A);w.leave(A)
            self.assertEqual(self.called(w,H)["short"],36)
            w.wait(11);self.assertEqual((self.called(w,H)["due"],self.called(w,H)["short"]),(0,48))
            self.assertEqual(self.lots(w)[0][-1],"late")
            if crowded:
                w.take(D,"parts",2)                        # any trade; the call itself is filled below
                w.q.sql("UPDATE relief_shift SET lot=1 WHERE port=?",(H,))
                self.assertEqual(self.called(w,H)["short"],0)
            w.arrive(A);rack=w.q.row(H,"ore");ack=w.unload(A);self.assertEqual(ack["net"],1827)
            if crowded:
                self.assertEqual(self.lots(w)[0][-1],"missed")
                self.assertEqual(w.q.row(H,"ore")[:2],(rack[0]+12,rack[1]-12))    # all of it feeds the town
            else:
                self.assertEqual(self.lots(w)[0][-1],"in");w.wait(1)
                self.assertEqual(w.look(A)["parts"]["held"],6);w.ledger()

    # -- one claim, one landing, one share ------------------------------------------

    def test_quote_never_shrinks_after_other_pilot_claims_or_restart(self):
        w=self.world(depot=False);w.take(E,"ore",4);w.build();w.wait(40)
        self.at_mine(w,A);w.look(E)
        w.q.sql("DELETE FROM relief_shift WHERE port=? AND turn NOT IN "
                "(SELECT turn FROM relief_shift WHERE port=? ORDER BY turn DESC LIMIT 6)",(H,H))
        quote=w.quote(w.sign(A)["relief"]["haul"])
        self.assertEqual(quote["units"],12)
        w.stand(E)
        w.call(E,"relief_stock",units=4,batch=quote["batch"])
        w.restart();w.stand(A)
        before=self.tables(w)
        w.call(A,"relief_haul",409,**quote)
        w.call(A,"relief_haul",400,job=quote["job"])
        for wrong in (dict(units=True),dict(batch=True),dict(batch=0)):
            w.call(A,"relief_haul",400,**dict(quote,**wrong))
        self.assertEqual(before,self.tables(w))
        new=w.quote(w.look(A)["relief"]["haul"])
        self.assertEqual(new,dict(quote,units=8))
        self.assertEqual(w.call(A,"relief_haul",**new)["count"],8)
        w.leave(A);w.now+=LEG;w.arrive(A)
        self.assertEqual(w.unload(A)["net"],1827)
        self.assertEqual(w.look(A)["relief"]["mine"]["landed"],8)
        w.ledger()

    def test_stale_call_number_does_not_consume_personal_stock(self):
        w=self.world(depot=False);w.take(E,"ore",4);w.build();w.wait(40)
        batch=self.called(w,H)["number"];w.stand(E)
        before=self.tables(w)
        w.call(E,"relief_stock",409,batch=batch+1,units=4)
        w.call(E,"relief_stock",400,batch=True,units=4)
        w.call(E,"relief_stock",400,units=4)
        self.assertEqual(self.tables(w),before)
        self.assertEqual(w.look(E)["ore"]["held"],4)
        self.assertEqual(w.call(E,"relief_stock",units=4,batch=batch)["count"],4)
        self.assertEqual(w.look(E)["ore"]["held"],0)
        w.ledger()

    def test_last_places_go_to_one_request_order(self):
        w=self.world(depot=False);w.take(D,"ore",4);w.take(E,"ore",4);w.build();w.wait(40)
        w.q.sql("DELETE FROM relief_shift WHERE turn NOT IN (SELECT turn FROM relief_shift ORDER BY turn DESC LIMIT 3)")
        self.assertEqual(self.called(w,H)["short"],6)
        batch=self.called(w,H)["number"]
        def give(k):return w.g.handle("/v1/lane/quay/order",dict(session=w.session[k],port=H,kind="relief_stock",op="same-moment",units=4,batch=batch),k)[0]
        w.stand(D);w.stand(E)
        with ThreadPoolExecutor(2) as pool:codes=list(pool.map(give,(D,E)))
        self.assertEqual(sorted(codes),[200,409]);self.assertEqual(self.called(w,H)["short"],2);w.ledger()

    def test_repeats_and_restarts_change_nothing(self):
        books=[]
        for rough in (False,True):
            w=self.dry_haven();self.at_mine(w,A)
            offer=w.sign(A)["relief"]["haul"]
            w.call(A,"relief_haul",op="promise-it",**w.quote(offer))
            if rough:
                w.restart();w.stand(A)
                self.assertTrue(w.call(A,"relief_haul",op="promise-it",**w.quote(offer))["duplicate"])
                w.call(A,"relief_haul",409,op="promise-it",**dict(w.quote(offer),job="BR-999"))
                w.call(A,"relief_haul",409,**w.quote(offer));w.stand(E);w.call(E,"relief_haul",409,**w.quote(offer))
            w.leave(A);w.now+=LEG;w.arrive(A)
            receipt=w.unload(A,4)["receiptId"]
            for n in ((4,8,8,4,12,12,8) if rough else (8,12)):
                if rough:w.restart()
                w.stand(A,landed=dict(receipt=receipt,upto=n))
                if rough:self.assertEqual(w.ship(A,"deliver",*("mine_ore","BR-%03d"%w.serial[A]))["receiptId"],receipt)
            w.wait(2)
            if rough:w.restart()
            w.wait(2);w.ledger();books.append(self.tables(w))
            self.assertEqual(w.look(A)["parts"]["held"],6)
        self.assertEqual(books[0],books[1])

    def test_failed_writes_leave_the_books_as_they_were(self):
        w=self.dry_haven();self.at_mine(w,A);self.ore(w,A);w.leave(A);w.now+=LEG;w.arrive(A)
        receipt=w.unload(A,4)["receiptId"]
        def land(code):
            pose=w.g.sessions[w.id(A)]["pose"]
            w.send(A,"position",code,pose=pose,seq=w.seq[A]+1,landed=dict(receipt=receipt,upto=8))
        def work(code):w.board(A,expect=code)
        for table,event,step in (("relief_lot","UPDATE",land),("pilot_holdings","INSERT",work)):
            if step is work:w.now+=SHIFT
            old=self.tables(w)
            w.q.sql("CREATE TEMP TRIGGER fault BEFORE %s ON %s BEGIN SELECT RAISE(ABORT,'disk'); END"%(event,table))
            step(503);self.assertEqual(self.tables(w),old)
            w.q.sql("DROP TRIGGER fault");step(200);self.assertNotEqual(self.tables(w),old)
            if step is land:w.seq[A]+=1
        w.ledger()

    def test_skipping_idle_time_equals_stepping_it(self):
        for promise in (False,True):
            books=[]
            for steps in ((1,)*70,(70,),(9,61)):
                w=self.world()
                if promise:w.wait(20);self.at_mine(w,A);self.ore(w,A);w.leave(A)
                for n in steps:w.wait(n)
                books.append(self.tables(w)[:5])
            self.assertEqual(books[0],books[1]);self.assertEqual(books[0],books[2])

    # -- old contracts and old modes ---------------------------------------------------

    def test_own_goods_aboard_are_still_paid_once(self):
        w=self.world();w.take(E,"parts",2)
        w.fly([w.freighter(k,i*30,ore_only=True) for i,k in enumerate((A,B,C))],w.now+70*SHIFT)
        for k in (A,B,C):
            if w.where[k][0]==M:w.ballast_home(k)
        view=w.sign(E);job=view["relief"]["haul"]["job"];w.call(E,"relief_haul",**w.quote(view["relief"]["haul"]))
        w.stand(E,stage="loading",work=dict(boat=job,step=0,busy=False,bins=[0]*5))
        paid=w.act(E,"own-two-units","supply",port=H,job=job,units=2,basis=view["supply"]["costs"][1])["total"]
        cash=self.one(w,"SELECT balance FROM quay_accounts WHERE pilot=?",w.id(E)+"@"+H)[0]
        w.leave(E);w.now+=LEG;w.arrive(E);w.unload(E);w.wait(3)
        self.assertEqual(self.one(w,"SELECT balance FROM quay_accounts WHERE pilot=?",w.id(E)+"@"+H)[0],cash+paid);w.ledger()

    def test_private_and_unfinished_worlds_are_unchanged(self):
        lane=live.td.FreightLane(":memory:",joint=True);self.addCleanup(lane.db.close)
        self.assertIsNone(lane.quay.relief)
        self.assertEqual(lane.db.execute("SELECT count(*) FROM sqlite_master WHERE name LIKE 'relief%'").fetchone(),(0,))
        with self.assertRaises(live.td.qs.ForbiddenError):lane.quay.order(A,H,dict(port=H,op="not-enabled",kind="relief_stock",units=2),0)
        w=self.world(depot=False);w.wait(40);w.call(A,"relief_stock",403,units=2);w.call(A,"relief_haul",403,job="BR-001")

    def test_trade_alone_does_not_require_three_builders(self):
        w=self.world(depot=False)
        before=w.ledger();log=[];turn=w.turn()
        w.fly([w.freighter(A,log=log)],w.now+240*SHIFT)
        desk=w.look(D)
        self.assertFalse(desk["depot"]["online"])
        self.assertEqual(desk["depot"]["pilots"],0)
        self.assertFalse(desk["relief"])
        self.assertGreater(len([e for e in log if e[0]>turn+160]),12)
        self.assertEqual({k for _,k,_ in log},{A})
        self.assertEqual(w.ledger(),before)
        self.assertGreater(desk["localUse"]["units"],0)
        w.restart()
        w.stand(D)
        self.assertEqual(w.look(D)["localUse"],desk["localUse"])
        self.assertEqual(w.ledger(),before)

    def test_civic_pickups_respect_shelf_and_bookings(self):
        w=self.world(depot=False)
        desk=w.look(D)
        cash=desk["parts"]["pilot_balance"]
        for port,out,limit in ((H,"parts",2),(M,"ore",1)):
            q=w.q
            n,booked,cap,*_=q.row(port,out)
            base=cap*3//4
            self.assertEqual(booked,0)
            q.change(port,out,base-n,1)
            self.assertEqual(q.relief.outbound(port),0)
            self.assertEqual(q.row(port,out)[:2],(base,1))
            q.change(port,out,1)
            self.assertEqual(q.relief.outbound(port),1)
            self.assertEqual(q.row(port,out)[:2],(base,1))
            q.change(port,out,5)
            self.assertEqual(q.relief.outbound(port),limit)
            self.assertEqual(q.row(port,out)[:2],(base+5-limit,1))
            self.assertEqual(q.relief.consumption(port),dict(item=out,units=1+limit,reserve=base))
            q.change(port,out,0,-1)
        self.assertEqual(w.look(D)["parts"]["pilot_balance"],cash)

    def test_full_and_out_of_feed_does_not_sell_a_shift(self):
        # The yard cannot make a 3 U batch if it has only 2 U left after
        # bookings. Do not invent lost production or reset eligibility.
        w=self.world()
        q=w.q
        n,_,_,*_=q.row(H,"ore")
        q.change(H,"ore",-n)
        n,res,cap,*_=q.row(H,"parts")
        q.change(H,"parts",cap-res-n-2)
        before=self.one(w,"SELECT count(*) FROM relief_shift WHERE port=?",H)
        w.wait(1)
        self.assertEqual(self.one(w,"SELECT count(*) FROM relief_shift WHERE port=?",H),before)
        w.wait(1)
        self.assertEqual(self.one(w,"SELECT count(*) FROM relief_shift WHERE port=?",H)[0],before[0]+1)
        q.sql("UPDATE relief_line SET fed=0 WHERE port=?",(H,))
        n,res,cap,*_=q.row(H,"parts")
        q.change(H,"parts",cap-res-n)
        w.wait(4)
        self.assertEqual(self.one(w,"SELECT fed FROM relief_line WHERE port=?",H)[0],0)
        q.change(H,"ore",2)
        w.wait(1)
        self.assertEqual(self.one(w,"SELECT fed FROM relief_line WHERE port=?",H)[0],1)

    # -- disorder ------------------------------------------------------------------------

    def test_random_traffic_keeps_every_unit_and_credit(self):
        calls=made=0
        for seed in range(6):
            r=random.Random(seed);w=self.world();total=w.goods();w.wait(r.randrange(10,45))
            def meddler(k):
                while True:
                    view=w.look(k);port=w.where[k][0];good=r.choice(("parts","ore"));desk=view[good]
                    body=r.choice((dict(kind="relief_stock",units=r.randrange(1,9)),dict(kind="buy",good=good,units=r.randrange(1,5),revision=desk["revision"]),
                                   dict(kind="sell",good=good,units=r.randrange(1,5),revision=desk["revision"]),dict(kind="relief_haul",job="BR-001"),
                                   dict(kind="sponsor",shift=view["shift"],revision=view["works"]["revision"])))
                    if body["kind"]=="relief_stock":body["batch"]=next((c["number"] for c in view["relief"]["calls"] if c["port"]==port),1)
                    if body["kind"]=="relief_haul":body.update(batch=1,units=12)
                    w.op+=1;code,_=w.g.handle("/v1/lane/quay/order",dict(body,session=w.session[k],port=port,op="op-%06d"%w.op),k)
                    odd=body["kind"]=="relief_stock" and port==H and body["units"]%2
                    self.assertIn(code,(400,) if odd else (200,409));yield r.randrange(5,200)
            def auditor():
                while True:
                    self.assertEqual(w.ledger(),total)
                    if r.random()<.08:w.restart()
                    yield r.randrange(60,400)
            plans=[w.freighter(k,r.randrange(900),r.random()<.8,leg=r.randrange(150,700),ore_only=r.random()<.5) for k in (A,B,C)]
            w.fly(plans+[meddler(E),meddler(F),auditor()],w.now+150*SHIFT)
            self.assertEqual(w.ledger(),total)
            self.assertEqual(self.one(w,"SELECT coalesce(sum(proceeds),0) FROM quay_sales WHERE source=-2"),self.one(w,"SELECT coalesce(sum(paid),0) FROM relief_lot"))
            calls+=self.one(w,"SELECT count(*) FROM relief_call")[0];made+=self.one(w,"SELECT coalesce(sum(made),0) FROM relief_call")[0]
        self.assertGreaterEqual(calls,6);self.assertGreater(made,60)      # the disorder did reach the feature


if __name__=="__main__":unittest.main()
