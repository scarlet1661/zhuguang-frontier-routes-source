"""Matched dockside trials. Replay only two real synthetic order checkpoints.
Never write the arrival source, adjust the clock or invoke a game command directly.
"""
from pathlib import Path
import sys, time, json, uuid, math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from meadow_glass import blake3
from flight_marker import Pilot,Cockpit,SLOT,OUT,open_save,load,digest,store

ORIGINS={
    'load':('safe174-1/state-065.json','5de3bddec5cb61f8dc8fe502d8c00c1ef642876c90da598d743f304ea814b08e','haven',3),
    'unload':('safe174-2/state-004.json','3856046715982b06edd4409beeca0801005fa72c14af9969628b37bf39f2655d','relay',9)}
def checkpoint(c,mode):
    name,expected,port,v=ORIGINS[mode]
    origin=OUT/'tests'/name
    assert origin.resolve()==origin and digest(origin)==expected
    a=load(origin)['data']
    assert a['state_schema']==v and a['crew_view']['seated'] and a['order_key']=='relief'
    assert a['flight']['dock']==port and not a['credits'] and not a['paid']
    content=json.dumps(a,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    path=c.user/SLOT
    assert not any(c.user.iterdir()) and path.resolve()==path and path.is_relative_to(c.user)
    path.parent.mkdir(parents=True)
    with path.open('x',encoding='utf8')as f:
        json.dump(dict(engine='unreal',version=v,payload=content,blake3=blake3(content.encode()).hexdigest()),f,ensure_ascii=False)
    c.deferred['origin.json']=dict(testHash=digest(path),sourceHash=expected,trial=mode,ship=a['crew_view']['ship'])
    return port

def menu(a):
    return [x['text'].strip() for x in a['menu'] if x['on']]

class Trial(Pilot):
    def pull(self):
        s=self.c.action('state')
        self.c.deferred.pop('state-%03d.json'%self.c.ask,None)
        if s['started'] and s['busy']:
            self.c.deferred.setdefault('options.json',[]).append(dict(time=s['time'],seat=s['sit'],buttons=menu(s)))
        return s
    def until(self,check,timeout):
        limit=time.monotonic()+timeout
        while time.monotonic()<limit:
            x=self.pull()
            if check(x):return x
            self.pause(.42)
        raise TimeoutError('cargo state')
    def mark(self,name,photo=False):
        s=self.pull()
        if name in self.record:raise AssertionError(name)
        r={k:s[k] for k in ('time','dock','busy','move','sit','at','stage','pending','slot','stock','credits','message','returning','to')}
        r['menu']=menu(s)
        r['posted']=s['data']['economy'].get('dispatch',{}).get('ticket',{}).get('posted')
        r['paid']=s['data']['paid']
        self.record[name]=r
        r['orderKey']=s['data'].get('order_key')
        self.c.deferred['attempts.json']=self.record
        print(name,s['stage'],s['pending'],str(menu(s))[:174],flush=True)
        if photo:self.photo(name)
        return s
    def hit(self,label,wait=.29):
        s=self.pull()
        rows=[v for v in s['menu']if v['on'] and v['text'].startswith(label)]
        if len(rows)!=1:raise AssertionError((label,menu(s)))
        w=rows[0]
        self.c.action('click',w['text'],index=w['i'])
        self.pause(wait)
        return w['text']
    def refused(self,name,photo=False):
        assert self.c.latest['busy']
        self.c.key('C')
        self.pause(.32)
        s=self.mark(name,photo)
        assert s['busy'] and not s['move'] and s['dock']==self.port and s['sit']
    def leave(self):
        self.hit('F1')
        self.c.key('E')
        self.wait(lambda s:not s['sit'],'leave')
        self.pause(.83)
        a=self.mark('walk')
        assert a['busy']
        self.go('S',.19)
        self.pause(.31)
        b=self.mark('moved')
        assert math.dist(a['at'],b['at'])>9 and not b['sit'] and b['busy'],(a['at'],b['at'])
        self.walk(575,-52)
        self.sit()
        self.hit('F3')
        assert self.mark('back')['busy']

def trial(version,mode,case):
    assert __debug__ and mode in ORIGINS and case in ('1','2','3')
    tag='docktime'+version[8:]+'-'+mode+case+'-'+uuid.uuid4().hex[:6]
    photo=case=='1'
    print(tag,flush=True)
    unloading=mode=='unload'
    assert not (OUT/'profiles'/tag).exists()
    c=Cockpit(version,tag,tag,1080,3 if photo else 0,timeout=190)
    port=checkpoint(c,mode)
    with c:
        t=Trial(c); t.port=port
        a=open_save(t)
        assert a['dock']==port and a['sit'] and not a['busy'] and not a['credits']
        assert a['stage']==('rendezvous' if unloading else 'loading')
        if not unloading and not any('一键装货' in m for m in menu(a)):
            t.hit('F2')
            if not any('一键装货' in m for m in menu(t.pull())):t.hit('委托2')
        if unloading and not any('交付并卸货' in m for m in menu(a)):t.hit('F3')
        t.hit('交付并卸货' if unloading else '一键装货',.61)
        s=t.mark('start',photo)
        assert s['busy'] and s['pending']==12 and not s['move']
        assert s['credits']==(1130 if unloading else 0)
        t.refused('blocked',photo)
        s=t.pull()
        if unloading:
            if any(m.startswith('预览下一趟') for m in menu(s)):
                t.hit('预览下一趟')
                p=t.mark('quotes',photo)
                choices=[m for m in menu(p) if ' U' in m and ' CR' in m]
                assert len(choices)>=2 and p['busy'] and not p['move'] and p['pending']==12
                if version!='crossing301':assert all('港' in m or '站' in m for m in choices),choices
                t.hit(next(m for m in choices if m.startswith('工程物资')))
                selected=t.mark('choice',photo)
                assert selected['data']['order_key']=='relief' and selected['credits']==1130
                t.hit('看卸货')
            else:raise AssertionError('no forecast during delivery')
        else:
            if any(m.startswith('查看航线') for m in menu(s)):t.hit('查看航线')
            else:
                t.hit('F1')
                t.mark('helm')
                t.hit('航线与船务')
            route=t.mark('course',photo)
            assert '本星系' in menu(route) and route['to']==s['to'] and not route['move']
            if case=='3':t.hit('返回')
            else:c.key('Escape');t.pause(.36)
            if version=='crossing301':t.hit('F3')
            else:assert '查看航线' in menu(t.pull())
        s=t.mark('work-again')
        assert s['busy'] and not s['move'] and s['dock']==port
        if case=='2':t.leave()
        t.until(lambda s:s['busy'] and s['pending']==4,39)
        t.mark('second')
        t.until(lambda s:s['busy'] and s['pending']==0,47)
        t.refused('last-box')
        t.wait(lambda s:s['busy'] and s['returning'] and s['pending']==0,'return',14)
        t.pause(2.35)
        t.refused('last-cart',photo)
        t.until(lambda s:not s['busy'],32)
        t.pause(.63)
        end=t.mark('parked',photo)
        assert end['dock']==port and not end['move'] and not end['busy'] and not end['pending']
        assert end['slot']==([0]*5 if unloading else t.volume)
        assert end['credits']==(1130 if unloading else 0) and end['data']['paid']==(['BR-001']if unloading else [])
        if unloading:
            assert end['stock']==t.volume
            assert len([l for l in end['data']['economy']['ledger']if l['kind']=='contract'])==1
        if not unloading or case!='3':
            c.key('C')
            t.wait(lambda s:s['move'] or not s['dock'],'departure after clear',9)
            t.mark('launched')
        else:
            t.hit('核对委托' if '核对委托' in menu(end) else '查看新订单')
            details=t.mark('next')
            assert details['stage']=='available' and details['credits']==1130 and details['dock']==port
            t.hit('接取委托')
            signed=t.mark('signed')
            assert signed['data']['order_key']=='bulk' and signed['stage']=='loading'
            assert signed['data']['paid']==['BR-001'] and not signed['busy'] and not any(signed['slot'])
        for k in list(c.deferred):
            if k.startswith('state-'):del c.deferred[k]
    stop=load(c.target/'end.json')
    assert not stop['exit'] and stop['normalWindowChecks'] and not stop['exception'] and not stop['closeTimeout']
    store(c.target/'valid.json',dict(version=version,source=c.settings['programme'],case=case,op=mode,
          samples=digest(c.target/'samples.json'),events=digest(c.target/'events.json'),marks=digest(c.target/'attempts.json'),
          checkpoint=digest(c.target/'origin.json'),windows=stop['normalWindowChecks']))
    print('verified',tag,flush=True)

if __name__=='__main__':trial(*sys.argv[1:])
