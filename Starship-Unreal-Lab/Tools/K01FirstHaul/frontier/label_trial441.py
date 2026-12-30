"""T0034. Make a single intact two-owner load in a private profile, then compare two Shipping twins.
Use regular Slate, walking and aiming. No set-position, cargo command, save edit or clock change."""
import sys,sqlite3,uuid,json
from contextlib import closing
from watch_trial389 import version,digest,Cockpit,OUT,SLOT,certified
from rig import now,put,read_u
from pathlib import Path
from dock_trial305 import Trial,checkpoint,menu,open_save,blake3,load
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import re,time,math
from bay_trial306 import attach,board,validate
from origin_play350 import checkend

def authorized(ticket):
    if not __debug__:raise RuntimeError('Verification requires assertions')
    with closing(sqlite3.connect((OUT.parents[1]/'HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=2)) as db:
        assert db.execute("select 1 from dispatch where id=? and active=1 and phase='running'",(ticket,)).fetchone()
        assert db.execute("select id from tasks where state='W'").fetchall()==[('T0034',)]
    assert not (OUT.parents[1]/'stop-shipping-acceptance').exists()

class Run(Cockpit):
    def drain(self):
        # Stop new image requests before the last frames. Keep processing audio,
        # statuses and controls, and keep the normal quit command / exit checks.
        self.check()
        put(self.vm,36,0)
        frame=read_u(self.vm,64)
        self.wait(lambda state:read_u(self.vm,64)>=frame+12,8,'capture drain')
        self.check()
        print('readback and render complete',self.ask,read_u(self.vm,64),flush=True)

    def check(self):
        if now()>=getattr(self,'gate_at',0):
            try:authorized(self.ticket)
            except BaseException:
                if self.p is not None and self.p.poll() is None:self.owned.stop()
                raise
            self.gate_at=now()+.6
        super().check()


WORK=OUT/'tests'/'labels441-t0034'
MIXED=WORK/'mixed.json'

def seed(c,mode):
    sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'Server'))
    from room_entry import initial_renderer
    assert initial_renderer(c.user)
    with TemporaryDirectory(dir=c.user) as tmp:
        if mode=='load':
            src=SimpleNamespace(user=Path(tmp))
            attach(src)
            path=src.user/SLOT
        else:
            path=MIXED
            proof=load(WORK/'load-origin.json')
            assert proof['game']==version('439')[1]
            raw=certified(path,proof['sha256'])
            state=json.loads(raw['payload'])
            assert state['flight']['dock']=='haven' and state['order_key']=='relief'
            assert state['loaded']*4==12 and state['economy']['hold']['medicine']['units']==12
        target=c.user/SLOT
        assert target.resolve()==target and target.is_relative_to(c.user)
        target.parent.mkdir()
        authorized(c.ticket)
        with target.open('xb') as fp:fp.write(path.read_bytes())
        assert digest(target)==digest(path)
        return digest(path)

# The installed campaign counts contract batches. Each signed batch occupies 4 U.
class Test(Trial):
    def pause(self,seconds):
        end=now()+seconds
        while now()<end:
            self.c.check()
            time.sleep(min(.08,max(0,end-now())))
    def note(self,name,photo=False,model=False):
        c=self.c
        self.pause(.51 if photo else .16)
        s=c.action('state','model') if model else self.pull()
        result={k:s[k] for k in ('time','at','yaw','pitch','aim','dock','sit','busy','stage','slot',
                    'credits','message','pending','clamped','words','cases','job') if k in s}
        result.update(hold=s['data']['economy']['hold'],menu=menu(s),order=s['data']['order_key'])
        if model:
            result['cases306']=s['model']['cases306']
            result['slots306']=s['model']['slots306']
        c.deferred['labels.json']['views'][name]=result
        print(name,s['slot'],s['credits'],s['stage'],[round(x,1) for x in s['at']],s.get('aim'),
              [x for x in s['words'] if any(y in x for y in ('自营','委托','不能出售','收购','本港不收'))][-5:],flush=True)
        if photo:self.photo(name)
        return s

    def purchase(self):
        board(self.c,self)
        a=self.note('empty')
        assert a['dock']=='haven' and a['sit'] and not sum(a['slot']) and a['credits']==4647
        self.hit('药品')
        for j in range(11):self.hit('+',.14)
        self.hit('买入')
        q=self.note('quote',False,True)
        assert sum(r[1] for r in q['model']['cases306'] if r[5]=='medicine')==12,q['words'][:45]
        self.hit('确认买入')
        b=self.note('purchased')
        assert b['busy'] and b['data']['economy']['hold']['medicine']['units']==12
        self.wait(lambda s:not s['busy'],'medicine in',88)
        ready=self.note('stowed')
        assert sum(ready['slot'])==12 and not ready['pending']
        self.hit('委托2')
        s=self.note('jobs')
        assert s['data']['order_key']=='relief'
        self.hit('接取委托')
        self.hit('一键装货')
        s=self.note('loading')
        assert s['busy'] and s['pending']==12
        self.wait(lambda s:not s['busy'],'freight in',88)
        s=self.note('loaded')
        assert s['data']['loaded']*4==12 and sum(s['slot'])==24 and not s['pending']
        self.hit('F1')
        self.pause(.57)
        self.c.key('Escape')
        self.wait(lambda s:s['paused'],'save prompt',8)
        self.pause(.9)
        self.c.key('Escape')
        self.wait(lambda s:not s['paused'],'return',8)
        self.pause(.44)
        self.note('checkpoint')
    def aim_at(self,name,x,y,z):
        s=self.pull()
        a,b,h=s['at']
        self.face(math.degrees(math.atan2(y-b,x-a)),math.degrees(math.atan2(z-162,math.hypot(x-a,y-b))))
        return self.note(name,True)
    def nearby(self,name,x,y,tilt):
        if self.c.version=='crossing439':
            self.walk(x,y,tilt)
            return
        origin=OUT/'tests'/'box439-views-009f59'/'labels.json'
        assert digest(origin)=='a01c6b067bc6707b399aae0a15135bbec6e83fe7fabf412a8f7b3ba21aeb8f8f'
        goal=load(origin)['views'][name]['at']
        assert math.dist(goal[:2],(x,y))<32
        # Walk up to the originally measured pose. Fine placement uses short footsteps;
        # never set transforms, modify saves, change simulation rate or move the camera.
        for step in range(9):
            a,b,_=self.pull()['at']
            dx,dy=goal[0]-a,goal[1]-b
            d=math.hypot(dx,dy)
            if d<1.6:break
            self.face(math.degrees(math.atan2(dy,dx)),tilt,.30 if step else None)
            self.go('W',d/410 if d>=60 else max(.001,math.sqrt(d/1550)-.033))
            self.pause(.26)
        pos=self.pull()['at']
        print('reference',name,'deviation',round(math.dist(pos,goal),2),'cm',flush=True)
        assert math.dist(pos,goal)<6,(name,goal,pos)
    def views(self):
        c=self.c
        board(c,self)
        s=self.note('cases',False,True)
        assert s['sit'] and not s['busy'] and s['dock']=='haven' and not s['pending']
        validate(s,{1:8,2:8,4:8},None)
        self.hit('F3')
        self.note('manifest',True)
        self.hit('F1')
        c.key('E')
        self.wait(lambda s:not s['sit'],'stand')
        self.pause(.86)
        self.nearby('aisle',-613,15,-6)
        self.face(0,-13)
        self.note('aisle',True)
        self.nearby('aft',-498,67,-11)
        self.aim_at('aft',-408,205,98)
        self.nearby('own',-392,68,-12)
        self.aim_at('order',-353,166,121)
        self.aim_at('own',-408,166,121)
        self.face(0,0)
        self.note('clear',False)
        self.nearby('fore',-262,71,-6)
        self.aim_at('fore',-352,205,98)

def persist(c,source):
    src=c.user/SLOT
    raw=certified(src,digest(src))
    data=json.loads(raw['payload'])
    assert data['flight']['dock']=='haven' and data['crew_view']['seated']
    assert data['loaded']*4==12 and data['order_key']=='relief' and data['economy']['hold']['medicine']['units']==12
    assert MIXED.resolve()==MIXED and WORK.resolve()==WORK
    authorized(c.ticket)
    with MIXED.open('xb') as f:f.write(src.read_bytes())
    assert digest(src)==digest(MIXED)
    with (WORK/'load-origin.json').open('x',encoding='utf8') as f:
        json.dump(dict(sha256=digest(src),game=source,origin=c.target.name),f,ensure_ascii=False)
    print('two owners',digest(src),flush=True)

def trial(n,ticket,mode):
    authorized(ticket)
    assert (mode=='load' and n=='439') or (mode=='views' and n in ('439','441'))
    v,source=version(n)
    tag='box'+n+'-'+mode+'-'+uuid.uuid4().hex[:6]
    assert not (OUT/'profiles'/tag).exists()
    print(tag,flush=True)
    c=Run(v,tag,tag,1080,3,timeout=254)
    c.ticket=ticket
    assert c.user.parent==OUT/'profiles' and c.user.resolve()==c.user
    c.deferred['labels.json']=dict(mode=mode,source=source,profile=seed(c,mode),views={})
    authorized(ticket)
    with c:
        assert c.settings['existing'] and not c.settings['osInput'] and not c.settings['screenCaptured']
        assert c.settings['programme']==source
        t=Test(c)
        try:
            if mode=='load':t.purchase()
            else:t.views()
            c.drain()
        except Exception:
            authorized(ticket)
            t.photo('failure')
            raise
        finally:
            for k in list(c.deferred):
                if k.startswith('state-'):del c.deferred[k]
    authorized(ticket)
    checkend(c)
    if mode=='load':persist(c,source)
    print('recorded',tag,flush=True)

if __name__=='__main__':trial(*sys.argv[1:])
