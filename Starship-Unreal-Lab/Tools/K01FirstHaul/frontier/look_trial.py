"""Reproducible 302 check. Real in-game Slate clicks, per-axis deltas and config reopen."""
import configparser, math, sys, time, uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from pilot import Pilot, Cockpit
from isolate import load, store, OUT, digest

class Test(Pilot):
    def state(self):
        s=self.c.action('state','look302')
        self.c.deferred.pop('state-%03d.json'%self.c.ask,None)
        return s
    def mark(self,name,photo=False):
        return self.state()
    def click(self,label,row=None):
        end=time.monotonic()+3
        while True:
            s=self.state()
            group=sorted([b for b in s['menu'] if b['text'].startswith(label)],key=lambda b:b['y'])
            if len(group)==(1 if row is None else 3):
                w=group[row or 0]
                if w['on']:break
            if time.monotonic()>=end:raise ValueError((label,row,s['menu']))
            time.sleep(.04)
        self.c.action('click',w['text'],index=w['i'])
        time.sleep(.08)
    def settings(self,rates=None,flips=None):
        o=self.state()['look302']
        if rates is not None:assert o['rates']==rates,o
        if flips is not None:assert o['flips']==flips,o
        return [o['rates'],o['flips']]
    def exercise_track(self,row,where):
        # Target only the offscreen window's Slate virtual user and the slider hit path.
        # No platform cursor events or writes to any of the camera settings here.
        baseline=self.settings()
        assert baseline==[[100]*3,[0]*3],baseline
        time.sleep(.22)
        checks=self.c.deferred.setdefault('tracks.json',[])
        for kind,u in [('down',.4),('move',.01),('move',.74),('move',.99),('up',.99)]:
            s=self.c.action('state','lookslide',gesture=kind,index=row,sx=u,sy=.5)
            self.c.deferred.pop('state-%03d.json'%self.c.ask,None)
            event=s.get('pointer',{})
            record=dict(view=row,where=where,gesture=kind,u=u,**event)
            checks.append(record)
            assert all(event.get(k) for k in ('shown','virtual','hit','handled')),record
            assert event['before']==(kind!='down') and event['held']==(kind!='up'),record
            rates,flips=self.settings()
            assert flips==baseline[1] and all(rates[i]==100 for i in range(3) if i!=row)
            record['percent']=rates[row]
            assert rates[row]%5==0
            if u==.01:assert rates[row]==25,record
            elif u==.99:assert rates[row]==250,record
            elif u==.74:assert 175<=rates[row]<=220,record
            else:assert 100<=rates[row]<=125,record
        self.click('恢复默认' if where=='title' else '恢复视角默认值')
        self.settings(*baseline)
        print('virtual slider validated',where,row,flush=True)
    def set_pause(self,enabled):
        if self.state()['paused']!=enabled:self.c.key('Escape')
        self.wait(lambda s:s['paused']==enabled,'pause transition')
        time.sleep(.22)
    def snap(self,s,i):
        p=s['look302']
        assert (i==2)==p['external'] and (i!=0)==p['seated'],p
        if i!=2:return [s['yaw'],s['pitch']]
        assert p['flightCamera']
        x,y,z=p['arm']
        return [math.degrees(math.atan2(y,x)),math.degrees(math.atan2(z,math.hypot(x,y)))]
    def sample(self,i,mode,expected,ledger):
        initial=self.state()
        a=self.snap(initial,i)
        self.c.action('look',x=4.,y=2.)
        b=self.snap(self.state(),i)
        observed=[(w-v+180)%360-180 for v,w in zip(a,b)]
        self.c.action('look',x=-4.,y=-2.)
        end=self.snap(self.state(),i)
        gains=[-math.degrees(.1),math.degrees(.05)] if i==2 else [8.8,4.4]
        want=[x*y for x,y in zip(gains,expected)]
        err=max(abs(x/y-1.) for x,y in zip(observed,want))
        assert err<=.05 and all(abs((w-v+180)%360-180)<.06 for v,w in zip(a,end)),(i,a,b,end,observed,want)
        ledger.append(dict(mode=['walk','seat','orbit'][i],test=mode,degrees=observed,expected=want,error=err,
                           before=a,after=b,returned=end,settings=initial['look302']['rates'],inverted=initial['look302']['flips']))
        print(ledger[-1]['mode'],mode,observed,flush=True)
    def series(self,i,ledger):
        self.sample(i,'factory',[1,1],ledger)
        self.set_pause(True)
        self.exercise_track(i,'pause')
        for _ in range(10):self.click('-',i)
        self.settings([100 if j!=i else 50 for j in range(3)],[0]*3)
        self.set_pause(False)
        self.sample(i,'half',[.5,.5],ledger)
        self.set_pause(True)
        self.click('反转纵轴',i)
        self.settings([100 if j!=i else 50 for j in range(3)],[int(i==j) for j in range(3)])
        if i==1:self.photo('pause')
        self.set_pause(False)
        self.sample(i,'inverted',[.5,-.5],ledger)
        self.set_pause(True)
        self.click('恢复视角默认值')
        self.settings([100]*3,[0]*3)
        self.set_pause(False)
        self.sample(i,'reset',[1,1],ledger)

def ini(profile):
    files=list((OUT/'profiles'/profile).rglob('GameUserSettings.ini'))
    [file]=files
    d=configparser.RawConfigParser(strict=False)
    d.read_string(file.read_text(encoding='utf-8-sig'))
    g=d['WayfarerLook']
    return [[g.getint(k+'Rate') for k in ('Walk','Seat','Orbit')],[int(g.getboolean(k+'InvertY')) for k in ('Walk','Seat','Orbit')]]

def run(v):
    assert v.startswith('crossing') and int(v[8:])>=302
    token=uuid.uuid4().hex[:6]
    run='views'+v[8:]+'-'+token
    print(run,flush=True)
    ledger=[]
    assert not (OUT/'profiles'/run).exists()
    player=load(OUT/(v+'-play/inputs.json'))
    assert player['inputs']==load(OUT/(v+'-fixture/inputs.json'))['playerInputs']
    with Cockpit(v,run,run,720,3,timeout=180) as c:
        t=Test(c)
        s=t.wait(lambda a:a['title'] and not a['cover'],'start',60)
        time.sleep(.75)
        t.settings([100]*3,[0]*3)
        t.click('设置')
        t.exercise_track(1,'title')
        t.click('+',1)
        t.click('反转纵轴',0)
        t.settings([100,105,100],[1,0,0])
        t.photo('settings')
        t.click('恢复默认')
        t.settings([100]*3,[0]*3)
        c.key('Escape')
        t.fresh()
        t.series(0,ledger)
        t.walk(137,3);t.walk(574,-54);t.sit()
        t.series(1,ledger)
        c.key('V')
        t.wait(lambda a:a['outside'],'orbit')
        time.sleep(.62)
        t.series(2,ledger)
        t.set_pause(True)
        t.click('-',0);t.click('+',1);t.click('+',1);t.click('反转纵轴',2)
        saved=t.settings([95,110,100],[0,0,1])
        t.set_pause(False)
        c.key('V')
        t.wait(lambda a:not a['outside'] and a['sit'],'back to seat')
        time.sleep(.45)
        t.sample(1,'selected seat after orbit',[1.1,1.1],ledger)
        t.settings(*saved)
    base=c.target
    assert ini(run)==saved
    with Cockpit(v,run+'r',run,720,0,timeout=95) as c:
        t=Test(c)
        t.wait(lambda a:a['title'] and not a['cover'],'reopen',60)
        time.sleep(.42)
        t.click('设置')
        again=t.settings(*saved)
        t.click('恢复默认')
        reset=t.settings([100]*3,[0]*3)
    assert ini(run)==reset
    clients=[load(folder/'end.json') for folder in (base,c.target)]
    assert all(not x['exit'] and x['normalWindowChecks'] and not x['exception'] for x in clients)
    tracks=load(base/'tracks.json')
    assert len(tracks)==20 and all(t['virtual'] and t['handled'] for t in tracks)
    receipt=dict(version=v,sliderEvents=len(tracks),scope='synthetic controller; no desktop input',profile=run,game=player['gameSourceHash'],
        checks=ledger,maxError=max(x['error'] for x in ledger),local=saved,reopen=again,reset=reset,
        exits=[x['exit'] for x in clients],windows=[x['normalWindowChecks'] for x in clients])
    store(base/'sensitivity.json',receipt)
    print('validated',base.name,receipt['maxError'],len(ledger))

def layout(v,baseline):
    # Reuse the full motion/INI test only for the reviewed paint + sizing delta.
    import re, look302
    assert __debug__ and v=='crossing303' and re.fullmatch(r'views302-[0-9a-f]{6}',baseline)
    a,b=[OUT/(n+'-play') for n in ('crossing302',v)]
    old,new=[load(d/'inputs.json') for d in (a,b)]
    assert new['inputs']==load(OUT/(v+'-fixture/inputs.json'))['playerInputs']
    unit='WayfarerRuntime/Private/WayfarerClientHUD.cpp'
    assert {**old['inputs'],unit:new['inputs'][unit]}==new['inputs']
    hud=a/'selection'/Path(unit).name
    assert digest(hud)==old['inputs'][unit]
    source=hud.read_text(encoding='utf-8-sig')
    def verify(file,*edits):
        nonlocal source
        assert file=='ClientHUD.cpp'
        for x,y in edits:
            assert source.count(x)==1
            source=source.replace(x,y)
    look302.presentation(verify)
    hud=b/'selection'/Path(unit).name
    assert digest(hud)==new['inputs'][unit] and source==hud.read_text(encoding='utf-8-sig')
    ref=OUT/'tests'/baseline/'sensitivity.json'
    data=load(ref)
    assert data['game']==old['gameSourceHash'] and len(data['checks'])==13 and data['sliderEvents']==20
    assert data['maxError']<=.05 and data['exits']==[0,0] and data['local']==data['reopen']==[[95,110,100],[0,0,1]]
    token='views303-'+uuid.uuid4().hex[:6]
    print(token,flush=True)
    assert not (OUT/'profiles'/token).exists()
    ledger=[]
    with Cockpit(v,token,token,720,3,timeout=160) as c:
        t=Test(c)
        t.wait(lambda a:a['title'] and not a['cover'],'start',60)
        time.sleep(.75)
        t.click('设置')
        t.exercise_track(1,'title')
        t.click('+',1)
        t.click('反转纵轴',0)
        t.settings([100,105,100],[1,0,0])
        t.photo('settings')
        t.click('恢复默认')
        c.key('Escape')
        t.fresh()
        t.walk(137,3);t.walk(574,-54);t.sit()
        t.set_pause(True)
        t.exercise_track(1,'pause')
        for _ in range(10):t.click('-',1)
        t.click('反转纵轴',1)
        t.settings([100,50,100],[0,1,0])
        t.photo('pause')
        menu=t.state()['menu']
        [quit_item]=[w for w in menu if w['text']=='保存并退出']
        assert quit_item['on'] and 50<quit_item['y']<695,quit_item
        t.set_pause(False)
        t.sample(1,'half inverted',[.5,-.5],ledger)
        t.set_pause(True)
        t.click('恢复视角默认值')
        t.set_pause(False)
        t.sample(1,'reset',[1,1],ledger)
        home=c.target
    assert ini(token)==[[100]*3,[0]*3]
    end=load(home/'end.json')
    assert not end['exit'] and end['normalWindowChecks'] and not end['exception']
    tracks=load(home/'tracks.json')
    assert len(tracks)==10 and all(t['virtual'] and t['handled'] for t in tracks)
    store(home/'layout.json',dict(version=v,game=new['gameSourceHash'],inherited=[baseline,digest(ref)],
          delta='HUD brush and pause height only',sliderEvents=len(tracks),pauseMenu=menu,checks=ledger,
          photos={k:digest(home/(k+'.png')) for k in ('settings','pause')},windows=end['normalWindowChecks']))
    print('verified layout',token,quit_item,flush=True)

if __name__=='__main__':
    if sys.argv[1:2]==['--layout']:layout(*sys.argv[2:])
    else:run(*sys.argv[1:])
