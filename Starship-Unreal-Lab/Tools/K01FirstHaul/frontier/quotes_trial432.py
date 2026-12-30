"""T0056. Test the real three-position voyage key during one short assisted outing, from an isolated synthetic save."""
import sys,sqlite3,uuid,json
from watch_trial389 import SEED,PIN,certified,envelope,SLOT,load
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
        assert db.execute("select id from tasks where state='W'").fetchall()==[('T0056',)]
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


BASE='4349e847804c9147dedc93f9499a033602dbb679eee0c8edef7a329420bce375'

class Walk(Pilot):
    def mark(self,name,photo=False):
        s=self.c.action('state')
        self.c.deferred.pop('state-%03d.json'%self.c.ask,None)
        return s

    def take(self,name,photo=False):
        s=self.mark(name)
        d=s['data']
        e=d['economy']
        r=[x for x in e['ledger'] if x['kind']=='watch_action' and x['task']==1]
        p={k:s.get(k)for k in ('frame','time','at','aim','yaw','pitch','sit','dock','stage','move','speed','to','slot','pending','credits','save','message','nav','xyz')}
        p.update(order=d['order_key'],cargo=e['hold'],terms=d['contract_terms'],reports=r,words=s['words'][:72])
        self.record[name]=p
        print(name,round(s['time'],1),s['aim'],[round(x) for x in s['at']],s['dock'],s['move'],s['credits'],len(r),flush=True)
        if photo:self.photo(name)
        assert p['credits']==18834 and p['order']=='relief' and p['stage']=='rendezvous',name
        return p

    def point(self,pt,eye=None):
        if eye is None:
            x,y,z=self.mark('')["at"]
            eye=(x,y,z+76.)
        x,y,z=[a-b for a,b in zip(pt,eye)]
        self.face(math.degrees(math.atan2(y,x)),math.degrees(math.atan2(z,math.hypot(x,y))),.44)
        self.pause(.36)

def interact(t):
    c=t.c
    t.wait(lambda s:s['title'] and not s['cover'],'title',70)
    t.pause(.83)
    t.press('继续游戏')
    t.wait(lambda s:s['started'] and not s['cover'] and not s['title'],'bridge',30)
    t.pause(1.57)
    start=t.take('start')
    assert start['dock']=='haven' and start['sit'] and not start['reports']
    c.key('C')
    t.wait(lambda s:not s['dock'] and s['move'],'depart',18)
    t.wait(lambda s:s['mode']=='orbital_depart','clear of berth',25)
    t.pause(1.78)
    a=t.take('before',True)
    c.key('E')
    t.wait(lambda s:not s['sit'],'leave',5)
    t.pause(.62)
    t.take('out')
    t.walk(230,10)
    t.walk(228,103,-23)
    t.point((228.,173.4,54.55))
    assert t.take('chair')['aim']=='mess_sit'
    c.key('E')
    t.pause(1.24)
    t.take('sit-down')
    t.point((217.45,281.96402,103.96650),(228.,171.,126.4623))
    p=t.take('key',True)
    assert p['aim']=='RoutePage'
    c.key('E')
    t.pause(.91)
    r=t.take('report',True)
    assert len(r['reports'])==1 and not r['reports'][0]['delta']
    for name in ('hold','voyage'):
        c.key('E')
        t.pause(.56)
        x=t.take(name,name=='hold')
        assert x['aim']=='RoutePage' and x['reports']==r['reports']
    t.face(90,-2,.31)
    assert t.take('rise')['aim']=='mess_rise'
    c.key('E')
    t.pause(1.04)
    t.take('standing')
    t.walk(231,2)
    t.walk(574,-54)
    t.face(math.degrees(math.atan2(-t.c.latest['at'][1],676-t.c.latest['at'][0])),-26,.48)
    t.pause(.55)
    assert t.take('helm-aim',True)['aim']=='seat'
    t.sit()
    b=t.take('back',True)
    assert b['sit'] and b['move'] and b['to']==a['to'] and b['reports']==r['reports']
    assert a['slot']==b['slot']==[8,4,0,4,0] and a['cargo']==b['cargo'] and a['terms']==b['terms']
    c.key('X')
    t.pause(1.25)
    m=t.take('braked')
    assert not m['move'] and m['sit'] and m['reports']==r['reports']
    c.key('C')
    t.wait(lambda s:s['move'] and not s['dock'],'restart',9)
    t.pause(1.12)
    n=t.take('resumed')
    assert n['sit'] and n['to']==a['to'] and n['reports']==r['reports'] and n['slot']==a['slot']

def trial(n,ticket,mode):
    authorized(ticket)
    assert n=='433' and mode=='walk'
    v,h=version(n)
    p=OUT/'tests/quiet432-t0056/origin.json'
    assert p.resolve()==p and digest(p)==BASE
    d=load(p)
    # Replay generates the cargo/contract. Reuse only the pose of a certified synthetic seated pilot.
    raw=certified(OUT/'tests'/SEED,PIN)
    assert 'crew_view' not in d
    # Only the pilot pose is inherited. The save codec reports version 36
    # for the offline engine's schema 27, not the donor pose's envelope 40.
    assert d['state_schema']==27
    d['crew_view']=json.loads(raw['payload'])['crew_view']
    name='watch'+n+'-'+uuid.uuid4().hex[:6]
    print(name,h,flush=True)
    Run.ticket=ticket
    c=Run(v,name,name,1080,4,timeout=153)
    path=c.user/SLOT
    assert path.resolve()==path and c.user.parent==OUT/'profiles' and not any(c.user.iterdir())
    authorized(ticket)
    path.parent.mkdir(parents=True)
    with path.open('x',encoding='utf8')as file:json.dump(envelope(dict(engine='unreal',version=36),d),file,ensure_ascii=False)
    authorized(ticket)
    with c:
        assert c.settings['existing'] and c.settings['programme']==h and not c.settings['osInput'] and not c.settings['screenCaptured']
        t=Walk(c)
        c.deferred['outing.json']=dict(program=h,version=v,mode=mode,steps=t.record,seed=BASE,assisted=True,players=0)
        try:
            interact(t)
            t.pause(.62)
            c.check()
        except Exception:
            authorized(ticket)
            t.photo('failure')
            raise
        finally:
            for k in list(c.deferred):
                if k.startswith('state-'):del c.deferred[k]
    authorized(ticket)
    checkend(c)
    d=json.loads(certified(path,digest(path))['payload'])
    assert d['order_key']=='relief' and d['credits']==18834
    assert len([r for r in d['economy']['ledger'] if r['kind']=='watch_action' and r['task']==1])==1
    assert d['economy']['hold']==t.record['before']['cargo'] and d['contract_terms']==t.record['before']['terms']
    frames=load(c.target/'samples.json')
    times=lambda key:t.record[key]['time']
    foot=[s for s in frames if times('standing')<=s['time']<=times('helm-aim') and not s['sit']]
    assert len(foot)>8
    assert max(math.dist(s['scene']['eye'],[s['at'][0],s['at'][1],s['at'][2]+76])for s in foot)<.01
    path3=[s['scene']['metres']for s in frames if times('before')<=s['time']<=times('back')]
    assert math.dist(path3[0],path3[-1])>1000
    print(name,digest(path),'OK',flush=True)

if __name__=='__main__':trial(*sys.argv[1:])
