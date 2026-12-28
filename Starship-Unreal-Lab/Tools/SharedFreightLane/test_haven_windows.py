"""T0071: real three-mouth authority in isolated SQLite, no player accounts."""
import unittest
from test_joint import A,B,C,H,M,MarketCase
import test_channel as base
from district_channel import WAIT,SEPARATION,FINAL,GRACE

class Notices(MarketCase):
    restart=base.Gate.restart
    depart=base.Gate.depart
    call=base.Gate.call
    def send(self,k,path,**kw):
        if path=='position':
            kw['pose'].update(vessel='kestrel_k01',legDown=bool(kw['pose']['flight']['dock']))
        return super().send(k,path,**kw)
    def connect(self,k):
        code,res=self.g.handle("/v1/lane/join",dict(quay=1,hulls=1,exitRev=1,
                               returnRev=1,fixRev=1,pierRev=1,planRev=1),k)
        self.assertEqual(code,200)
        self.assertEqual(res["planRev"],1)
        self.session[k],self.seq[k]=res["session"],0
        return res
    def actor(self,k):
        return self.g.receipts.pilot_id(k)
    def authority(self,k):
        a=self.actor(k)
        row=self.g.db.execute("SELECT pier FROM district_address WHERE pilot=?",(a,)).fetchone()
        self.assertEqual(row[0], self.g.sessions[a]["pier"])
        return row[0],self.g.exit.return_file(a)
    def busy(self):
        self.depart(A,self.call(A)['grant'],-10)
        self.pose(A,"",(0,0,-180),transfer=True)
        self.drop(A,0,0,M)
        k="4"*32
        self.assertEqual(self.connect(k)["homePier"],1)
        self.pose(k)
        self.assertEqual(self.call(k)['phase'],'granted')
        offer=self.drop(A,0,5,havenReturn="auto")
        self.assertEqual(offer['havenPlan']['alternate'],2)
        self.assertFalse(offer['havenReturn']['locked'])
        return offer['havenReturn']['slot']
    def test_release_and_reuse_before_pin(self):
        slot=self.busy()
        p=self.drop(A,0,15,havenReturn="auto",divertPier=2)
        self.assertEqual((p['homePier'],p['havenPlan']), (2,{'pier':2}))
        new=p['havenReturn']['slot']
        self.assertNotEqual(slot,new)
        self.assertEqual(self.authority(A),(2,(new,1,"kestrel_k01")))
        self.assertEqual(self.g.exit.next_fix(1),slot)
        self.assertEqual(self.drop(A,0,30,havenReturn="auto",divertPier=2)['havenReturn']['slot'],new)
        self.assertEqual(self.g.db.execute("SELECT count(*) FROM district_home_fix").fetchone()[0],1)
        self.assertTrue(self.drop(A,0,120,havenReturn="pin")["havenReturn"]["locked"])
        self.restart()
        self.assertEqual(self.connect(A)['homePier'],2)
        self.assertEqual(self.authority(A)[1][0],new)
        self.assertEqual(self.pose(A,"",self.g.exit.fix(new),H,havenReturn="auto")["havenReturn"]["phase"],'final')
        self.pose(A)
        self.assertEqual(self.authority(A),(2,None))
    def _arrival(self,divert):
        first=self.busy()
        opts={'divertPier':2} if divert else {}
        choice=self.drop(A,0,20,havenReturn='auto',**opts)
        slot=choice['havenReturn']['slot']
        self.assertEqual(choice['homePier'],2 if divert else 1)
        self.assertEqual(slot!=first,divert)
        pin=self.drop(A,0,120,havenReturn='pin')
        self.assertTrue(pin['havenReturn']['locked'])
        self.assertEqual(pin['havenReturn']['slot'],slot)
        admitted=None
        for dt in range(0,11,2):
            if dt:self.now+=2
            if dt<10:self.assertEqual(self.call("4"*32)['phase'],'granted')
            else:self.pose("4"*32)
            phase=self.pose(A,"",self.g.exit.fix(slot),H,havenReturn='auto')['havenReturn']['phase']
            if phase=='final':
                admitted=dt
                break
            self.assertEqual(phase,'holding')
        self.assertEqual(admitted,0 if divert else 10)
        self.pose(A)
        self.assertIsNone(self.authority(A)[1])
    def test_staying_at_the_current_gate(self):
        self._arrival(False)
    def test_empty_gate_same_arrival(self):
        self._arrival(True)
    def test_blocked_offer_keeps_reservation(self):
        slot=self.busy()
        self.call(B)
        a=self.drop(A,0,25,havenReturn="manual",divertPier=2)
        self.assertEqual(a['havenPlan']['alternate'],3)
        self.assertEqual(a['havenReturn']['slot'],slot)
        self.call(C)
        b=self.drop(A,0,40,havenReturn="manual",divertPier=3)
        self.assertNotIn('alternate',b['havenPlan'])
        self.assertEqual(self.authority(A),(1,(slot,1,'kestrel_k01')))
    def test_contract_never_moves_by_a_late_click(self):
        slot=self.busy()
        for j in (True,3,1,0,2.0,{},'2'):
            res=self.drop(A,0,20,havenReturn="auto",divertPier=j)
            self.assertEqual((res['homePier'],res['havenReturn']['slot']),(1,slot))
        pin=self.drop(A,0,119.98,havenReturn="pin",divertPier=2)
        self.assertTrue(pin['havenReturn']['locked'])
        self.assertNotIn('havenPlan',pin)
        for z in (119.97,120):
            p=self.drop(A,0,z,havenReturn="manual",divertPier=2)
            self.assertNotIn('havenPlan',p)
        self.pose(A,"",self.g.exit.fix(slot),H,havenReturn="auto",divertPier=2)
        self.assertEqual(self.authority(A),(1,(slot,1,'kestrel_k01')))
    def test_failed_swap_rolls_back_old_slot_and_address(self):
        slot=self.busy()
        self.g.db.execute("CREATE TRIGGER refuse BEFORE UPDATE ON district_address BEGIN SELECT RAISE(ABORT,'mock'); END;")
        self.drop(A,0,5,havenReturn="auto",divertPier=2,expect=503)
        self.assertEqual(self.authority(A),(1,(slot,1,'kestrel_k01')))
        self.g.db.execute("DROP TRIGGER refuse")
        self.assertEqual(self.drop(A,0,19,havenReturn="auto",divertPier=2)['homePier'],2)
    def test_no_chance_to_pass_forever(self):
        self.assertEqual((WAIT,SEPARATION,FINAL,GRACE),(6,75,160,15))
        ctrl=self.g.exit
        # Exercise the booking primitive independently of lane physics.
        def fixture(i,incoming=False):
            phase="holding" if incoming else "queued"
            row=self.g.db.execute("""INSERT INTO district_haven
               (pilot,session,request,phase,hull,flight,permit,seen,pier,queued_at)
               VALUES(?,?,0,?,'kestrel_k01',1,'',?,1,?)""",(str(i),str(i),phase,self.now,self.now)).lastrowid
            ctrl._book(1,row,self.now)
            return row
        protected=[fixture(i) for i in range(4)]
        oldest=fixture(4,True)
        for i in range(5,80):
            fixture(i)
            rows=ctrl._order(1)
            self.assertEqual([x[0] for x in rows[:4]],protected)
            self.assertLessEqual(ctrl._ahead(1,oldest),4+ctrl.MAX_PASS)
        self.assertEqual(ctrl._ahead(1,oldest),4+ctrl.MAX_PASS)
        self.g.db.execute("DELETE FROM district_haven")
        for i in range(4):fixture(i)
        waiting=fixture(4,True)
        self.now+=ctrl.WINDOW
        self.g.db.execute("UPDATE district_haven SET seen=?",(self.now,))
        fixture(5)
        self.assertEqual(ctrl._ahead(1,waiting),4)
    def test_open_group_allows_a_late_tail_only_until_cutoff(self):
        # Three protected outbound ships. Another two callers could extend
        # their convoy before this inbound vessel, until its cutoff.
        ctrl=self.g.exit
        rows=[]
        for i,phase in enumerate(('queued','queued','queued','holding')):
            rows.append(self.g.db.execute("""INSERT INTO district_haven
                (pilot,session,request,phase,hull,flight,permit,seen,pier,queued_at)
                VALUES(?,?,0,?,'kestrel_k01',1,'',?,1,?)""",(str(i),str(i),phase,self.now,self.now)).lastrowid)
        old=ctrl._band(1,True,[],rows[-1])
        self.now+=ctrl.WINDOW
        after=ctrl._band(1,True,[],rows[-1])
        self.assertEqual(old["waitLow"],after["waitLow"])
        self.assertGreaterEqual(old["waitHigh"]-after["waitHigh"],20)
        self.assertEqual(set(old),{'waitLow','waitHigh'})
        self.assertEqual(ctrl._ahead(1,rows[-1]),3)
        self.assertFalse(ctrl._band(2,True,[]))
    def test_countdown_respects_legacy_and_never_authorizes(self):
        first=self.call(A)
        k='4'*32
        self.connect(k)
        self.pose(k)
        r=self.call(k)
        self.assertEqual(set(r),{'phase','queue','waitLow','waitHigh','request'})
        self.assertEqual((r['phase'],r['queue']),('queued',1))
        self.assertLess(r['waitLow'],r['waitHigh'])
        self.depart(k,first['grant'],expect=422)
        self.pose(k)
        code,old=self.g.handle("/v1/lane/join",dict(quay=1,hulls=1,exitRev=1,returnRev=1,fixRev=1,pierRev=1),k)
        self.assertEqual(code,200)
        self.session[k],self.seq[k]=old['session'],0
        self.assertEqual(set(self.call(k)),{'phase','queue','request'})

if __name__=='__main__':unittest.main()
