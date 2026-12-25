"""Shared approaches. Adjacent waiting shelves must be provably outside the moving lane."""
import unittest
import test_piers
from test_joint import A,B,C,H,M

class Approaches(test_piers.MarketCase):
    restart=test_piers.Piers.restart
    call=test_piers.Piers.call
    depart=test_piers.Piers.depart
    connect=test_piers.Piers.connect

    def send(self,k,path,**kw):
        if path=='position':
            p=kw['pose']
            p.update(vessel=kw.pop("vessel","kestrel_k01"),speed=kw.pop('speed',0))
            if p["vessel"]=="kestrel_k01":p["legDown"]=bool(p['flight']['dock'])
            else:p["motion"]=[0]*6
        return super().send(k,path,**kw)

    def inbound(self,who):
        self.depart(who,self.call(who)['grant'],-6)
        self.pose(who,'',(0,0,-113))
        self.drop(who,0,0,M)
        return self.drop(who,0,124,havenReturn='pin')['havenReturn']

    def hold_a(self):
        # A is on pier 1, 56 m towards pier 2. A live departure holds its own lane.
        first=self.inbound(A)
        self.assertEqual(first['slot'],1)
        other='dc'*16
        self.assertEqual(self.connect(other)['homePier'],1)
        self.pose(other)
        self.assertEqual(self.call(other)['phase'],'granted')
        h=self.pose(A,'',(-56,0,-300),H,havenReturn='auto')['havenReturn']
        self.assertEqual(h['phase'],'holding')
        return other

    def test_adjacent_shelf_at_rest_does_not_block_distinct_turn(self):
        self.hold_a()
        b=self.inbound(B)
        hold=self.g.exit.fix(b['slot'])
        self.assertEqual(hold,(-56,0,-364))
        self.assertEqual(self.pose(B,'',hold,H,havenReturn='auto')['havenReturn']['phase'],'final')
        self.assertEqual(self.g.db.execute("SELECT phase FROM district_haven WHERE pier=1 ORDER BY line").fetchall(),[('granted',),('holding',)])

    def test_drift_movement_stale_session_and_unreserved_traffic_still_block(self):
        self.hold_a()
        b=self.inbound(B)
        pos=self.g.exit.fix(b['slot'])
        def incoming():return self.pose(B,'',pos,H,havenReturn='auto')['havenReturn']['phase']
        for x,y,z,speed in ((-56,0,-300,5),(-57,0,-300,0),(-56,1,-300,0),(-56,0,-301,0),(-72,0,-300,0)):
            self.pose(A,'',(x,y,z),H,havenReturn='auto',speed=speed)
            self.assertEqual(incoming(),'holding')
        self.pose(A,'',(-56,0,-300),H,havenReturn='auto')
        db=self.g.db
        row=db.execute("SELECT session FROM district_haven WHERE pier=1 AND phase='holding'").fetchone()
        db.execute("UPDATE district_haven SET session='previous' WHERE session=?",row)
        self.assertEqual(incoming(),'holding')
        db.execute("UPDATE district_haven SET session=? WHERE session='previous'",row)
        db.execute("DELETE FROM district_home_fix WHERE slot=1")
        self.assertEqual(incoming(),'holding')

    def test_locked_filing_survives_quiet_restart_and_exclusive_until_dock(self):
        route=self.inbound(A)
        self.assertTrue(route['locked'])
        self.now+=180
        self.restart()
        self.assertEqual(self.connect(A)['havenReturn']['slot'],route['slot'])
        for _ in range(3):
            status=self.drop(A,0,124)['havenReturn']
            self.assertTrue(status['locked'])
            self.assertEqual(status['slot'],route['slot'])
        self.connect(B)
        self.assertNotEqual(self.inbound(B)['slot'],route['slot'])
        self.drop(A,0,0,M)
        self.assertNotIn('havenReturn',self.connect(A))

    def test_unsealed_offer_is_not_made_durable_by_an_idle_heartbeat(self):
        self.inbound(A)
        self.drop(A,0,124,havenReturn='cancel')
        offer=self.drop(A,0,118,havenReturn='pin')['havenReturn']
        self.assertFalse(offer['locked'])
        self.assertNotIn('havenReturn',self.drop(A,0,118))
        self.assertNotIn('havenReturn',self.connect(A))

    def test_new_hull_cannot_inherit_another_hulls_return_on_reconnect(self):
        self.inbound(A)
        self.assertTrue(self.connect(A)['havenReturn']['locked'])
        self.assertNotIn('havenReturn',self.drop(A,0,124,vessel='snowowl_c03'))
        self.assertNotIn('havenReturn',self.connect(A))

    def test_explicit_cancel_and_new_trip_release_pin(self):
        self.inbound(A)
        self.drop(A,0,124,havenReturn='cancel')
        self.assertNotIn('havenReturn',self.connect(A))
        self.drop(A,0,124,havenReturn='pin')
        self.drop(A,0,124,serial=2)
        self.assertNotIn('havenReturn',self.connect(A))
