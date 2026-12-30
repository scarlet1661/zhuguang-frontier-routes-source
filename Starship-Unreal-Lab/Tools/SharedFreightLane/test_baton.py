"""The three stage project through the server's real entry point, on throwaway data. python -B test_baton.py"""
from concurrent.futures import ThreadPoolExecutor
import json
import random
import sqlite3
import unittest

import relief_world as live
from relief_world import A,B,C,D,E,F,H,M,SHIFT,LEG
import baton
from baton import NEED,QUOTA,RATE,BUDGET,HOLD,GRADE,EXTRA


class World(live.World):
    def start(self,**kw):
        super().start(**kw)
        self.look(D)
        return self

    def view(self,k):return self.look(k).get("baton",{})
    def money(self,k,port):
        row=self.q.sql("SELECT balance FROM quay_accounts WHERE pilot=?",(self.id(k)+"@"+port,)).fetchone()
        return row[0] if row else 600
    def gone(self,*crew):
        """The line is dead. No goodbye, no release."""
        for k in crew:self.g.sessions.pop(self.id(k),None)
    def back(self,k):
        self.connect(k)
        self.stand(k)
    def fly_empty(self,*crew):
        """Stone Ridge has two pads, so two ships at most."""
        for k in crew:
            if self.where[k][0]==H:self.ballast(k);self.leave(k,False)
        self.now+=LEG
        for k in crew:self.assertTrue(self.arrive(k))

    def good_bores(self,site=None):
        """What a pilot could learn by drilling everything. Best first."""
        face=self.q.sql("SELECT face FROM baton_project").fetchone()[0]
        used=set(self.q.sql("SELECT site,line FROM baton_core").fetchall())
        rows=[(baton.face(r,face,n)[0],r,n) for r in range(4) for n in range(1,8)
              if (r,n) not in used and baton.face(r,face,n)[1]>=GRADE and site in (None,r)]
        return sorted(rows,reverse=True)
    def drill(self,k,site,line,expect=200,wait=True,**kw):
        out=self.call(k,"baton_drill",expect,M,site=site,line=line,**kw)
        if expect==200 and wait:self.now+=out["seconds"]
        return out
    def pick(self,k,units):
        """Drill good bores until this pilot has brought up so much."""
        first=self.view(k)["mine"]["pick"]
        while self.view(k)["mine"]["pick"]-first<units and self.view(k)["picked"]<NEED:
            _,site,line=self.good_bores()[0]
            self.drill(k,site,line)
        return self.view(k)["mine"]["pick"]-first
    def claim_ore(self,k,expect=200):
        offer=self.sign(k)["baton"]["haul"]
        self.call(k,"baton_haul",expect,job=offer["job"],units=offer["units"])
        return offer["units"]
    def haul(self,k):
        units=self.claim_ore(k)
        self.leave(k);self.now+=LEG
        self.assertTrue(self.arrive(k))
        self.unload(k)
        return units
    def stay(self,shifts,*crew):
        """Time passes one shift at a time with these pilots on the line."""
        for _ in range(shifts):
            self.now+=SHIFT
            for k in crew:self.stand(k)
            self.look(crew[0] if crew else D)
    def mill(self,k,units,expect=200):return self.call(k,"baton_mill",expect,H,units=units)
    def totals(self):return self.q.sql("SELECT picked,hauled,milled,budget,opened FROM baton_project").fetchone()
    def tables(self):
        return [self.q.sql("SELECT * FROM "+t+" ORDER BY 1,2").fetchall() for t in
                ("baton_project","baton_claim","baton_core","baton_work","port_markets","quay_accounts","pilot_holdings","quay_cargo")]


class Baton(unittest.TestCase):
    def world(self,**kw):
        w=World().start(**kw)
        self.addCleanup(w.doCleanups)
        return w

    # -- the acceptance run ----------------------------------------------------

    def test_three_crews_one_leaves_and_a_fourth_carries_on(self):
        w=self.world();goods=w.goods()
        feed={M:w.q.row(M,"parts")[2],H:w.q.row(H,"ore")[2]}
        cash={k:{p:w.money(k,p) for p in (H,M)} for k in w.crew}
        w.fly_empty(A,B)
        # A surveys, B carries, C stands at the benches.
        self.assertEqual(w.pick(A,NEED),NEED)
        self.assertEqual(w.claim_ore(B),12)
        w.leave(B);w.now+=LEG;w.arrive(B)
        ticket=w.unload(B,4)
        self.assertEqual(w.totals()[:3],(24,4,0))
        w.mill(C,4)
        w.stay(1,C)
        self.assertEqual(w.totals()[:3],(24,4,4))
        # B's line goes dead with 8 U still on the ship. Nobody can have them yet, nothing is lost.
        w.gone(B)
        w.fly_empty(D)
        self.assertEqual(w.view(D)["coming"],8)
        self.assertEqual(w.claim_ore(D),12)              # the other 8 U are still promised
        w.stay(HOLD["haul"]+1,D)
        self.assertEqual(w.totals()[:3],(24,4,4))
        w.leave(D);w.now+=LEG;w.arrive(D);w.unload(D)
        seen=w.view(D)
        self.assertEqual((seen["hauled"],seen["coming"]),(16,0))     # B's place has run out by now
        self.assertEqual(seen["mine"]["haul"],12)
        w.ballast(D);w.leave(D,False);w.now+=LEG;w.arrive(D)
        self.assertEqual(w.haul(D),8)                    # the fourth pilot takes exactly what B left
        self.assertEqual(w.totals()[:3],(24,24,4))
        for _ in range(2):
            w.mill(C,min(12,w.view(C)["bench"]))
            w.stay(3,C)
        picked,hauled,milled,budget,opened=w.totals()
        self.assertEqual((picked,hauled,milled,budget),(NEED,NEED,NEED,0))
        self.assertIsNotNone(opened)
        self.assertEqual(w.ledger(),goods)
        # Everyone is paid for what got through. B's 4 U count although B never came back.
        due={A:(M,NEED*RATE["pick"]),B:(H,4*RATE["haul"]),C:(H,NEED*RATE["mill"]),D:(H,20*RATE["haul"])}
        for k,(port,cr) in due.items():self.assertEqual(w.money(k,port)-cash[k][port],cr)
        self.assertEqual(sum(cr for _,cr in due.values()),BUDGET)
        self.assertEqual({M:w.q.row(M,"parts")[2],H:w.q.row(H,"ore")[2]},{p:n+EXTRA for p,n in feed.items()})
        # It is over once and for all. B finally lands: ordinary ore, ordinary freight.
        for k,kind,kw in ((C,"baton_mill",dict(units=2)),(A,"baton_drill",dict(site=0,line=1))):
            w.call(k,kind,409,w.where[k][0],**kw)
        w.back(B)
        before=w.q.row(H,"ore")
        for n in (8,12):self.assertEqual(w.stand(B,landed=dict(receipt=ticket["receiptId"],upto=n))["landed"],n)
        after=w.q.row(H,"ore")
        self.assertEqual((after[0]-before[0],before[1]-after[1]),(8,8))
        self.assertEqual(ticket["net"],1827)
        w.restart();w.stay(5,C)
        self.assertEqual(w.totals(),(NEED,NEED,NEED,0,opened))
        self.assertEqual({M:w.q.row(M,"parts")[2],H:w.q.row(H,"ore")[2]},{p:n+EXTRA for p,n in feed.items()})
        self.assertEqual(w.view(B)["mine"],dict(pick=0,haul=4,mill=0,paid=4*RATE["haul"]))
        self.assertEqual((w.view(A)["online"],w.view(A)["crew"]),(True,4))

    # -- order of the stages ----------------------------------------------------

    def test_no_stage_can_be_skipped(self):
        w=self.world(depot=False)
        self.assertEqual(w.view(D),{})
        w.call(D,"baton_mill",403,units=2)               # the first project comes first
        w=self.world()
        w.fly_empty(A,B)
        self.assertNotIn("haul",w.sign(B)["baton"])      # signed ore, but nothing has been surveyed
        before=w.tables()
        w.call(B,"baton_haul",409,job="BR-%03d"%w.serial[B],units=12)
        w.mill(C,2,409)
        w.pick(A,5)
        w.mill(C,2,409)                                  # surveyed is not landed
        offer=w.view(B)["haul"]
        self.assertEqual(offer["units"],min(12,w.totals()[0]))
        for units in (offer["units"]+1,offer["units"]-1):w.call(B,"baton_haul",409,job=offer["job"],units=units)
        w.call(B,"baton_haul",job=offer["job"],units=offer["units"])
        w.leave(B)
        w.mill(C,2,409)                                  # claimed and in flight is not landed either
        for text in ("hauled=picked+1","milled=hauled+1","picked=need+1","opened=9","milled=-1"):
            with self.assertRaises(sqlite3.IntegrityError),w.g.db:w.q.sql("UPDATE baton_project SET "+text)
        self.assertEqual(before[0][0][4:6],w.totals()[1:3])

    def test_requests_from_the_wrong_place_or_with_made_up_fields(self):
        w=self.world();w.fly_empty(A)
        self.assertEqual(w.view(C)["bench"],0)
        self.assertNotIn("rigs",w.view(C))
        w.call(C,"baton_drill",403,H,site=0,line=1)
        w.call(C,"baton_drill",403,M,site=0,line=1)
        w.call(A,"baton_mill",403,M,units=2)
        before=w.tables()
        for kw in (dict(site=4,line=1),dict(site=-1,line=1),dict(site=0,line=0),dict(site=0,line=8),dict(site=True,line=1),
                   dict(site=0,line="1"),dict(site=0),dict(site=0,line=1,metal=9000),dict(site=0,line=1,units=24)):
            w.call(A,"baton_drill",400,M,**kw)
        for units in (0,1,3,14,-2,True,2.0,"2"):w.call(C,"baton_mill",400,H,units=units)
        w.call(C,"baton_release",400,H,claim="1");w.call(C,"baton_release",409,H,claim=1)
        self.assertEqual(w.tables(),before)

    # -- silence ----------------------------------------------------------------

    def test_silence_frees_only_what_is_not_done(self):
        w=self.world();goods=w.goods();w.fly_empty(A,B)
        site=max(range(4),key=lambda s:len(w.good_bores(s)))
        first=w.good_bores(site)
        w.drill(A,site,first[0][2])
        mine=w.view(A)["mine"]["pick"];self.assertEqual(mine,first[0][0])
        w.drill(B,site,first[1][2],409)                  # A's rig stands on that face
        # A vanishes while the next core is still in the ground. It comes up all the same and is A's.
        w.drill(A,site,first[1][2],wait=False);w.gone(A);w.now+=30
        self.assertEqual(w.view(B)["picked"],mine+first[1][0])
        w.stay(HOLD["pick"],B);w.drill(B,site,first[2][2],409)
        w.stay(1,B)
        w.drill(B,site,first[2][2])                      # the face is free again, the bores stay used
        w.drill(B,site,first[0][2],409)
        self.assertEqual(w.q.sql("SELECT sum(units) FROM baton_work WHERE pilot=?",(w.id(A),)).fetchone()[0],mine+first[1][0])
        w.back(A)
        self.assertEqual(w.view(A)["mine"]["paid"],(mine+first[1][0])*RATE["pick"])
        w.pick(B,12)
        w.haul(B)
        # Two crews share the landed ore. One of them goes silent half way.
        w.mill(C,8);w.mill(D,min(4,w.view(D)["bench"]))
        w.stay(1,C,D)
        done=w.totals()[2]
        w.gone(C)
        w.stay(HOLD["mill"],D)
        self.assertEqual(w.view(D)["running"],4)         # still C's place
        w.stay(1,D)
        self.assertEqual(w.view(D)["running"],0)
        w.mill(D,4);w.stay(1,D)
        self.assertEqual(w.totals()[2],done+4)
        self.assertEqual(w.q.sql("SELECT sum(units) FROM baton_work WHERE stage='mill' AND pilot=?",(w.id(C),)).fetchone(),(4,))
        self.assertEqual(w.ledger(),goods)

    def test_benches_stand_still_without_their_crew(self):
        w=self.world();w.fly_empty(A,B);w.pick(A,12);w.haul(B)
        w.mill(C,12)
        w.stay(1,C);self.assertEqual(w.totals()[2],4)
        w.ballast(C);w.leave(C,False)                    # on the line, but no longer at the benches
        w.now+=SHIFT;w.pose(C,"",(0,0,-130),serial=w.serial[C]);w.look(D)
        self.assertEqual(w.totals()[2],4)
        w.now+=SHIFT*2;w.look(D)                         # shifts nobody has watched are not worked either
        self.assertEqual(w.totals()[2],4)

    def test_a_late_ship_brings_only_what_is_still_open(self):
        w=self.world();goods=w.goods();w.fly_empty(A,B)
        w.pick(A,12);have=w.totals()[0]
        self.assertEqual(w.claim_ore(B),12);w.leave(B)
        w.stay(HOLD["haul"]+1,D)
        self.assertEqual(w.view(D)["coming"],0)
        w.fly_empty(D);w.haul(D)
        self.assertEqual(w.totals()[1],12)
        rack=w.q.row(H,"ore")[0]
        w.arrive(B);w.unload(B)
        self.assertEqual(w.totals()[1],min(have,24))     # 12 are in, only the rest of the survey is open
        self.assertEqual(w.view(B)["mine"]["haul"],min(have,24)-12)
        self.assertEqual(w.view(B)["claims"],[])
        self.assertGreater(w.q.row(H,"ore")[0],rack-30)
        self.assertEqual(w.ledger(),goods)

    def test_ore_that_qualifies_later_fits_on_the_same_ship(self):
        w=self.world();w.fly_empty(A,B)
        w.pick(A,1);first=w.claim_ore(B)
        self.assertLess(first,12)
        w.leave(B);w.pick(A,12);w.now+=LEG;w.arrive(B);w.unload(B)
        self.assertEqual(w.view(B)["mine"]["haul"],12)

    def test_giving_a_claim_back(self):
        w=self.world();w.fly_empty(A,B);w.pick(A,12)
        self.assertEqual(w.claim_ore(B),12)
        own=w.view(B)["claims"][0]
        w.call(A,"baton_release",409,claim=own["number"])            # not A's
        self.assertEqual(w.call(B,"baton_release",claim=own["number"])["freed"],12)
        self.assertNotIn("haul",w.view(B))                           # this order has had its place
        w.call(B,"baton_haul",409,job=own["job"],units=12)
        w.leave(B);w.now+=LEG;w.arrive(B);w.unload(B)
        self.assertEqual((w.totals()[1],w.view(B)["mine"]["paid"]),(0,0))
        w.fly_empty(D);self.assertEqual(w.claim_ore(D),12)

    # -- alone, and beside others -------------------------------------------------

    def test_a_lone_pilot_is_paid_at_every_stage(self):
        w=self.world();w.gone(B,C,D,E,F);w.look=lambda k=A,look=w.look:look(A)
        w.fly_empty(A)
        cash=w.money(A,M);w.pick(A,8);got=w.view(A)["mine"]["pick"]
        self.assertEqual(w.money(A,M)-cash,got*RATE["pick"])
        cash=w.money(A,H);units=w.haul(A)
        self.assertEqual(w.money(A,H)-cash,units*RATE["haul"])
        cash=w.money(A,H);take=w.view(A)["bench"];self.assertGreater(take,0)
        w.mill(A,take);w.stay(3,A)
        self.assertEqual(w.money(A,H)-cash,take*RATE["mill"])
        # One share is all there is for one pilot. The project waits for others, the pilot does not.
        w.ballast(A);w.leave(A,False);w.now+=LEG;w.arrive(A)
        while w.view(A)["left"]:
            _,site,line=w.good_bores()[0];w.drill(A,site,line)
        self.assertEqual(sum(w.view(A)["mine"][k] for k in RATE),QUOTA)
        w.drill(A,*w.good_bores()[0][1:],409)
        self.assertIsNone(w.totals()[-1])
        self.assertEqual(w.sign(A)["port"],M)            # ordinary orders go on

    def test_two_pilots_can_never_finish_it(self):
        self.assertLess(2*(QUOTA-1+8),3*NEED)            # even if each ends on the richest core
        self.assertLess(2*QUOTA,3*NEED)
        self.assertEqual(3*QUOTA,3*NEED)

    def test_ordinary_orders_do_not_notice_the_project(self):
        """The same flights with and without a busy baton. Racks, pay and receipts of the outsider are equal."""
        def run(busy):
            w=self.world();w.fly_empty(A,B)
            if busy:w.pick(A,12);w.sign(B);w.call(B,"baton_haul",job=w.view(B)["haul"]["job"],units=12)
            else:w.sign(B)
            w.leave(B);out=[]                             # still under way while the outsider works. Her pad is free
            w.now=(w.now//SHIFT+4)*SHIFT
            for _ in range(2):
                desk=w.sign(E);w.leave(E);w.now+=LEG;w.arrive(E);ack=w.unload(E)
                out.append((desk["port"],ack["net"],ack["units"],w.money(E,H),w.money(E,M)))
                w.now=(w.now//SHIFT+1)*SHIFT
            self.assertEqual(w.q.sql("SELECT count(*) FROM baton_work WHERE pilot=?",(w.id(E),)).fetchone(),(0,))
            self.assertEqual(w.q.sql("SELECT phase,posted FROM quay_cargo WHERE pilot=?",(w.id(E),)).fetchall(),[("done",8),("done",12)])
            rows=[w.q.row(p,g)[:3] for p in (H,M) for g in ("parts","ore")]
            return out,rows
        self.assertEqual(run(True),run(False))

    def test_an_order_has_one_place_only(self):
        """Haven is short of ore as well. The pilot chooses, the server never counts one crate twice."""
        w=self.world();goods=w.goods();w.wait(40);w.fly_empty(A,B);w.pick(A,NEED)
        w.ballast_home(A);w.fly_empty(D)
        view=w.sign(B);self.assertTrue(view["relief"]["haul"] and view["baton"]["haul"])
        w.call(B,"relief_haul",**w.quote(view["relief"]["haul"]))
        self.assertNotIn("haul",w.view(B))
        w.call(B,"baton_haul",409,job=view["baton"]["haul"]["job"],units=12)
        both=w.sign(D);offer=both["baton"]["haul"]
        w.call(D,"baton_haul",job=offer["job"],units=offer["units"])
        self.assertNotIn("haul",w.look(D)["relief"])
        w.call(D,"relief_haul",409,**w.quote(both["relief"]["haul"]))
        for k in (B,D):w.leave(k)
        w.now+=LEG
        for k in (B,D):w.arrive(k);w.unload(k)
        self.assertEqual(w.totals()[1],12);w.ledger()
        # Make-up shifts have the benches first. Six runs a shift is all there is.
        w.mill(C,12)
        w.now+=SHIFT;w.stand(C);w.look(C)
        turn=w.turn()
        relief=w.q.sql("SELECT count(*) FROM relief_allocation WHERE turn=?",(turn,)).fetchone()[0]
        done=w.totals()[2]//2
        self.assertEqual(relief,6);self.assertEqual(done,0)
        for _ in range(HOLD["mill"]+2):      # held back for longer than a claim lasts, but C is standing there
            if w.totals()[2]:break
            self.assertEqual((len(w.view(C)["claims"]),w.view(C)["busy"]),(1,True))
            w.stay(1,C)
        self.assertGreater(w.totals()[2],0);self.assertFalse(w.view(C)["busy"])
        self.assertEqual(w.ledger(),goods)

    # -- lost replies, restarts, races ---------------------------------------------

    def test_repeats_and_restarts_change_nothing(self):
        w=self.world();w.fly_empty(A,B)
        site,line=w.good_bores()[0][1:]
        first=w.drill(A,site,line,op="same-bore-1",wait=False)
        w.restart()
        again=w.drill(A,site,line,op="same-bore-1",wait=False)
        self.assertTrue(again["duplicate"]);self.assertEqual(again["claim"],first["claim"])
        w.drill(A,site,line%7+1,409,op="same-bore-1")
        w.now+=first["seconds"];w.look(A);paid=w.view(A)["mine"]
        w.restart();self.assertEqual(w.view(A)["mine"],paid)
        w.pick(A,NEED);offer=w.sign(B)["baton"]["haul"]
        for _ in range(3):w.call(B,"baton_haul",op="same-haul-1",job=offer["job"],units=offer["units"])
        w.leave(B);w.now+=LEG;w.arrive(B)
        ack=w.unload(B,8);w.restart()
        for n in (4,8,8,12,12,12):w.stand(B,landed=dict(receipt=ack["receiptId"],upto=n))
        self.assertEqual(w.totals()[:3],(24,12,0))
        self.assertEqual(w.view(B)["mine"],dict(pick=0,haul=12,mill=0,paid=360))
        w.stand(C)
        for _ in range(3):w.call(C,"baton_mill",op="same-mill-1",units=12)
        w.restart()
        for k in w.crew:w.stand(k)
        w.stay(3,C)
        self.assertEqual(w.totals()[:3],(24,12,12))
        w.ledger()

    def test_a_write_fault_at_the_finish_leaves_everything_as_it_was(self):
        w=self.world();goods=w.goods();w.fly_empty(A,B)
        w.pick(A,NEED);w.haul(B);w.fly_empty(D);w.haul(D)
        w.mill(C,12);w.stay(3,C);w.mill(E,12);w.stay(2,E)
        self.assertEqual(w.totals()[2],20)
        w.g.db.execute("CREATE TRIGGER io_fault BEFORE UPDATE OF capacity ON port_markets WHEN NEW.port='mine_surface' "
                       "BEGIN SELECT RAISE(ABORT,'simulated write fault'); END")
        w.now+=SHIFT;w.stand(E);before=w.tables()
        self.assertEqual(w.board(E,H,503)["error"],"quay-storage")
        self.assertEqual(w.tables(),before)
        w.g.db.execute("DROP TRIGGER io_fault")
        w.look(E)
        self.assertEqual(w.totals()[:4],(24,24,24,0))
        self.assertEqual((w.q.row(M,"parts")[2],w.q.row(H,"ore")[2]),(32+EXTRA,96+EXTRA))
        self.assertEqual(w.ledger(),goods)

    def test_two_hands_on_one_thing(self):
        w=self.world();w.fly_empty(A,B)
        site,line=w.good_bores()[0][1:]
        def ask(path,k,op,**kw):
            return w.g.handle("/v1/lane/quay/order",dict(session=w.session[k],op=op,**kw),k)[0]
        for k in (A,B):w.stand(k)
        with ThreadPoolExecutor(2) as pool:
            codes=list(pool.map(lambda k:ask("",k,"race-bore",port=M,kind="baton_drill",site=site,line=line),(A,B)))
        self.assertEqual(sorted(codes),[200,409])
        w.now+=30;w.look(D);w.gone(A,B);w.stay(4,D);w.back(A);w.back(B)
        w.pick(A,12);w.haul(B)
        for k in (C,D):w.stand(k)
        with ThreadPoolExecutor(2) as pool:
            codes=list(pool.map(lambda k:ask("",k,"race-mill",port=H,kind="baton_mill",units=12),(C,D)))
        self.assertEqual(sorted(codes),[200,409])

    def test_nobody_learns_who_the_others_are(self):
        w=self.world();w.fly_empty(A,B);w.pick(A,5)
        w.drill(A,*w.good_bores()[0][1:],wait=False)
        for k in (B,D):
            text=json.dumps(w.look(k)["baton"])
            for other in w.crew:self.assertNotIn(w.id(other)[:12],text)
        pending=[c for r in w.view(B)["rigs"] for c in r["cores"] if "until" in c]
        self.assertEqual([set(c) for c in pending],[{"line","until","own"}])       # nothing leaks before the core is up

    def test_a_long_crowded_run_ends_exactly_once(self):
        """Six pilots do whatever is on offer, lose their lines and come back. The books hold after every step."""
        for seed in range(8):
            w=self.world();rnd=random.Random(seed);goods=w.goods();opened=[]
            hands=w.crew if seed<4 else (A,C,E)      # three always suffice, however they divide it
            away=dict.fromkeys(w.crew,0);trips=0
            for step in range(4000):
                w.now+=rnd.choice((5,20,60,SHIFT))
                k=rnd.choice(hands)
                if away[k]>w.now:continue
                if away[k]:w.back(k);away[k]=0
                if rnd.random()<.04:
                    w.gone(k);away[k]=w.now+rnd.choice((60,400,1500));continue
                if rnd.random()<.01:
                    w.restart()
                    for other in w.crew:
                        if away[other]>w.now:w.gone(other)
                        else:w.stand(other)
                view=w.look(k);board=view["baton"];port=w.where[k][0]
                if board["online"]:opened.append(w.totals()[-1])
                elif port==M and rnd.random()<.6 and board["left"] and board["picked"]<NEED:
                    bores=[(r["site"],n) for r in board["rigs"] if r.get("held")!="other" for n in range(1,8)
                           if n not in [c["line"] for c in r["cores"]]]
                    if bores and not any(c.get("own") for r in board["rigs"] for c in r["cores"]):w.drill(k,*rnd.choice(bores))
                elif board.get("bench") and rnd.random()<.8:w.mill(k,1 if board["bench"]==1 else rnd.randrange(2,board["bench"]+1,2))
                elif board["claims"] and rnd.random()<.05:w.call(k,"baton_release",claim=rnd.choice(board["claims"])["number"])
                elif not any(c["stage"]=="mill" for c in board["claims"]):
                    size=8 if port==H else 12
                    loaded=min(view["free"],view["room"])>=size and (port==M or rnd.random()<.3)
                    if loaded:
                        offer=w.sign(k)["baton"].get("haul")
                        if offer and rnd.random()<.9:w.call(k,"baton_haul",job=offer["job"],units=offer["units"])
                    elif port==H:w.ballast(k)
                    w.leave(k,loaded);w.now+=LEG
                    for _ in range(200):
                        if w.arrive(k):break
                        w.now+=5
                        for other in w.crew:      # a ship whose line is dead keeps her pad until she is back
                            if w.where[other][0]!=M or other==k or away[other]>w.now or rnd.random()>=.1:continue
                            if away[other]:w.back(other);away[other]=0
                            w.ballast_home(other)
                    if loaded:w.unload(k)
                    trips+=1
                self.assertEqual(w.ledger(),goods)
                w.q.baton.state()
                if len(opened)>30:break
            self.assertEqual(len(set(opened)),1,(seed,w.totals()))
            self.assertEqual(w.totals()[:4],(24,24,24,0))
            self.assertLessEqual(max(r[0] for r in w.q.sql("SELECT sum(units) FROM baton_work GROUP BY pilot")),QUOTA)
            self.assertEqual((w.q.row(M,"parts")[2],w.q.row(H,"ore")[2]),(32+EXTRA,96+EXTRA))
            crew,=w.q.sql("SELECT count(DISTINCT pilot) FROM baton_work").fetchone()
            self.assertTrue(crew==3 if len(hands)==3 else crew>=3,crew)


def load_tests(loader,tests,pattern):
    """World brings the district's own tests along. They run in their own file."""
    return loader.loadTestsFromTestCase(Baton)


if __name__=="__main__":unittest.main()
