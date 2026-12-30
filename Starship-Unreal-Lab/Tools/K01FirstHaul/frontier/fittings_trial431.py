"""T0014. Paired stock and fitted exposures from normal shipboard standing height."""
import sys,sqlite3,uuid
from pathlib import Path
from contextlib import closing
from watch_trial389 import version,digest,Cockpit,OUT
import math
from pilot import Pilot
from origin_play350 import checkend
from rig import now

def authorized(ticket):
    if not __debug__:raise RuntimeError('Verification requires assertions')
    with closing(sqlite3.connect((OUT.parents[1]/'HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=2)) as db:
        assert db.execute("select 1 from dispatch where id=? and active=1 and phase='running'",(ticket,)).fetchone()
        assert db.execute("select id from tasks where state='W'").fetchall()==[('T0014',)]
    assert not (OUT.parents[1]/'stop-shipping-acceptance').exists()

class Run(Cockpit):
    def check(self):
        if now()>=getattr(self,'gate_at',0):
            try:authorized(self.ticket)
            except BaseException:
                if self.p is not None and self.p.poll() is None:self.owned.stop()
                raise
            self.gate_at=now()+.6
        super().check()


class Walk(Pilot):
    def mark(self,name,photo=False):
        return self.c.action('state')

    def state(self,**options):
        s=self.c.action('state','kit431',**options)
        self.c.deferred.pop('state-%03d.json'%self.c.ask,None)
        p=s['kit431']
        assert s['dock']=='haven' and not s['sit'] and p['actualPawn'] and not p['locked'],p
        assert p['present']==7 and p['count']==3,p
        for slot,tris,mats in [(1,10726,7),(2,3454,8),(4,8052,6)]:
            d=p[str(slot)]
            assert d['passable'] and d['faces']==tris and d['materials']==d['sections']==mats,d
        return s

    def save(self,label,photo=False):
        s=self.state()
        self.record[label]={k:s[k]for k in ('time','frame','at','yaw','pitch','aim','kit431','dock','sit')}
        p=s['kit431']
        print(label,s['aim']or'-',p['visible'],p['eye'],p['emergency'],flush=True)
        if photo:self.photo(label)
        return s

    def pair(self,label,hide):
        before=self.state()['kit431']
        assert before['visible']==7 and not before['emergency']
        self.state(apply=1,mask=7^hide)
        self.pause(1.22)
        a=self.save(label+'-before',True)
        self.state(apply=1,mask=7)
        self.pause(1.22)
        b=self.save(label+'-after',True)
        assert a['kit431']['visible']==7^hide and b['kit431']['visible']==7
        assert a['aim']==b['aim'] and a['at']==b['at']
        for k in ('eye','ray','fov','emergency'):
            assert a['kit431'][k]==b['kit431'][k]==before[k],(k,a['kit431'][k],b['kit431'][k])
        return b

    def sight(self,point):
        eye=self.state()['kit431']['eye']
        dx,dy,dz=[x-y for x,y in zip(point,eye)]
        self.face(math.degrees(math.atan2(dy,dx)),math.degrees(math.atan2(dz,math.hypot(dx,dy))),.45)
        self.pause(.42)

def trial(n,ticket,mode):
    authorized(ticket)
    assert mode in ('tour','transit') and n=='431'
    images=mode=='tour'
    v,h=version(n)
    name=('pieces' if images else 'passage')+n+'-'+uuid.uuid4().hex[:6]
    print(name,h,flush=True)
    Run.ticket=ticket
    c=Run(v,name,name,1080,5 if images else 0,timeout=221)
    authorized(ticket)
    assert c.user.parent==OUT/'profiles'
    with c:
        assert not c.settings['existing'] and not c.settings['osInput'] and not c.settings['screenCaptured']
        t=Walk(c)
        c.deferred['kit.json']=dict(program=h,version=v,normalEntry=True,standing=True,mode=mode,steps=t.record)
        try:
            t.fresh()
            if images:
                t.face(48,-23,.78)
                t.pause(.76)
                t.pair('tea',4)
                t.walk(-220,6,-9)
                t.walk(-611,14,-6)
                t.face(164,-9,.75)
                t.pause(.82)
                t.pair('arrival',3)
                t.walk(-772,1,-10)
                t.face(180,-12,.38)
                t.pause(.62)
                t.pair('station',3)
                dial=[-946.6,76.,202.]
                t.sight(dial)
                assert t.save('distant')['aim']!='power'
                t.walk(-845,43,-10)
                t.pause(.44)
                for label,point,slot in [('leads',[-960,-29.5,141.5],1),('rack',[-953,168,175],2)]:
                    t.sight(point)
                    assert not t.pair(label,slot)['aim']
                t.sight(dial)
                assert t.save('dial')['aim']=='power'
                for flag,label in [(True,'emergency'),(False,'restored')]:
                    c.key('E')
                    t.pause(.89)
                    r=t.save(label)
                    assert r['kit431']['emergency']==flag and r['aim']=='power',label
            else:
                # Use the real movement loop without reading render buffers. Same
                # distances and 32 cm arrival check as Pilot.walk. Keep all stops.
                for index,point in enumerate([(-220,6,-9),(-611,14,-6),(-772,1,-10),(-845,43,-10)]):
                    t.walk(*point)
                    assert t.save('out-'+str(index))['kit431']['visible']==7
                t.sight([-946.6,76.,202.])
                assert t.save('dial')['aim']=='power'
            t.face(0,-13)
            t.walk(-617,14,-9)
            t.save('return-rack')
            t.walk(-226,9,-6)
            t.save('return-bay')
            t.walk(137,3,-8)
            assert t.save('returned')['kit431']['visible']==7
        except Exception:
            authorized(ticket)
            t.photo('failure')
            raise
        finally:
            for k in list(c.deferred):
                if k.startswith('state-'):del c.deferred[k]
    checkend(c)
    authorized(ticket)

if __name__=='__main__':trial(*sys.argv[1:])
