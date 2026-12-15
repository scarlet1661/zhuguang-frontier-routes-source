"""Isolated failure injection at the OS save lock, duplicate input, obstructed cart and exit/relaunch."""
from pilot import *
def saved(c):return c.user/'Saved/WayfarerRuntime/campaign-unreal.json'
def payload(c):return json.loads(load(saved(c))['payload'])
def failed(t,b,tag):
    c=t.c
    orig=c.action('state')
    assert enabled(orig,b)
    keep=saved(c)
    keep.parent.mkdir(parents=True,exist_ok=True)
    with keep.with_suffix('.json.lock').open('a+b'):
        start=digest(keep) if keep.is_file() else None
        t.press(b,.65)
        end=t.mark('failure-'+tag)
        assert (digest(keep) if keep.is_file() else None)==start
        assert not list(keep.parent.glob('*.pending-*'))
    for k in ('stage','job','serial','slot','pending','busy','credits','dock'):
        assert orig[k]==end[k],k
    for k in ('receipt','paid','loaded','economy'):
        assert orig['data'].get(k)==end['data'].get(k),k
    assert end['save']=='failed' or end['navFail'] or '失败' in end['message']
    t.pause(.32)
    s=c.action("state")
    if enabled(s,b):return b
    print(tag,s['save'],s['message'],[w["text"][:16]for w in s['menu'] if w['on']])
    if enabled(s,'重试'):return '重试'
    elif s['navFail']:
        c.key('C')
        t.pause(.46)
    t.mark('after-denial-'+tag)
    return b
def twice(t,b,tag):
    c=t.c
    a,=[w for w in t.buttons() if w['text'].startswith(b)]
    args=('click',a['text'])
    c.action(*args,index=a['i'])
    try:c.action(*args,index=a['i'])
    except ValueError as err:
        assert err.args[0]==('click',a['text'],'unavailable'),err
    t.pause(.4)
    v=t.mark(tag)
    assert not enabled(v,b)
    return v
def controls(t):
    c=t.c
    s=c.action('state','market')
    tests=s['fixedMarket']
    store(c.target/'market-controls.json',tests)
    assert tests['sameDock']==False
    assert tests['afterSame']['cycle']==0 and tests['afterSame']['remaining']==8
    for i in range(1,6):
        assert tests[str(i)]['phase']=='shortage' and tests[str(i)]['delivered']==0
    assert tests['6']['delivered']==tests['6']['externalUnits']==8 and tests['6']['phase']=='restoring'
    assert tests['7']['phase']=='recovered' and tests['7']['playerUnits']==0
    assert s['data']['economy']==c.action('state')['data']['economy']
def flight_lock(t):
    """Block only the synthetic campaign gate while a steady-flight write is due."""
    c=t.c
    t.wait(lambda a:a['qPhase']=='cruise' and 2<a['qClock']<8 and not a['pilotBuffer'],'cruise in progress',12)
    file=saved(c)
    assert file.resolve().is_relative_to(c.user.resolve()) and not c.settings['existing']
    with file.with_suffix('.json.lock').open('a+b'):
        previous=digest(file); prior=payload(c)
        a=t.wait(lambda s:s['navFail'],'blocked mid-cruise checkpoint',7)
        x=t.mark('stopped-at-checkpoint')
        assert a['qPhase']=='cruise' and x['navFail'] and x['speed']==0 and x['pilotBuffer']==0
        assert digest(file)==previous and not list(file.parent.glob('*.pending-*'))
        for k in ['flight','economy','paid','loaded','credits','serial']:
            assert prior[k]==x['data'][k],k
    c.key('C')
    t.wait(lambda s:not s['navFail'] and s['qPhase']=='cruise' and s['speed']>0,'resume after failed checkpoint',8)
    t.pause(1.7)
    y=t.mark('cruise-resumed')
    assert y['qPhase']=='cruise' and y['credits']==0 and y['slot']==t.volume and y['sound'][5]==1
    assert digest(file)!=previous and payload(c)['economy']==prior['economy']
    assert y['qClock']>x['qClock'] and not y['navFail']
    store(c.target/'locked-in-flight.json',dict(refused=previous,resumed=digest(file),
          phaseSeconds=[x['qClock'],y['qClock']],resumeEvents=y['sound'][5],pending=0))
def inject(t):
    c=t.c;t.fresh();t.seat()
    controls(t)
    t.press('本港委托')
    b=failed(t,"接取委托","accept")
    s=twice(t,b,"accepted")
    assert s['stage']=='loading' and s['job']=='BR-001'
    b=failed(t,"一键装货","load")
    s=twice(t,b,"loading")
    assert s['stage']=='rendezvous' and s['pending']==12 and not sum(s['slot'])
    t.pause(.84)
    t.mark('intake')
    t.observe(True)
    c.key('C')
    t.wait(lambda s:s['qPhase']=='cruise','quantum',37)
    if 'pilotBuffer' in c.latest:flight_lock(t)
    else:t.pause(3.)
    c.key('V');t.pause(.36);c.key('V');t.pause(.4)
    t.turn(10,1);t.turn(-10,-1)
    q=t.mark('leg')
    assert q['sound'][5]==1 and q['qPhase']=='cruise'
    c.key("Escape")
    t.pause(.95)
    pause=t.mark('pause')
    assert pause['paused'] and pause['sound'][5:9]==q['sound'][5:9]
    assert payload(c)['credits']==0
def arrival_cameras(t):
    c=t.c
    # A real relaunch after a failed in-flight checkpoint. Wait for physical
    # speed and range, not time since login or an injected camera transform.
    a=t.wait(lambda s:s['qPhase']=='orbital_arrive' and s['range'].startswith('距港 ') and 1400<s['speed']<1564,
             'inbound ring',81)
    c.image('ring',a['time']+.004)
    x=t.wait(lambda s:s['docking'],'turning at threshold',46)
    for sec,label in [(2.75,'swing'),(5.2,'aft'),(7.1,'reverse'),(8.5,'seated')]:
        if t.wait(lambda s:s['dock']=='relay' or s['time']>=x['time']+sec,'reverse camera',14)['dock']:break
        t.photo(label)

def on_belt(t):
    c=t.c
    def posted(s):return s['data']['economy']['dispatch']['ticket']['posted']
    alert='入库登记未保存' if int(c.version.removeprefix('crossing'))>=175 else '仓库回执未保存'
    t.wait(lambda s:s['pending']==4,'carrier at first scale',32)
    t.pause(.35)
    a=t.mark('rack-feeding')
    assert a['credits']==1130 and posted(a)==0 and a['busy']
    keep=saved(c)
    with keep.with_suffix('.json.lock').open('a+b'):
        t.wait(lambda s:alert in s['message'],'simulated unavailable warehouse save',9)
        failed=t.mark('rack-write-denied')
        assert failed['busy'] and failed['credits']==1130 and posted(failed)==0
        if int(c.version.removeprefix('crossing'))>=176:
            assert a['receivingFeed'] and failed['receivingFeed']
        assert payload(c)['economy']['dispatch']['ticket']['posted']==0
        assert not list(keep.parent.glob('*.pending-*'))
    t.wait(lambda s:alert not in s['message'],'warehouse save retry',7)
    done=t.mark('rack-posted')
    assert posted(done)==8 and done['credits']==1130 and done['pending']==4
    assert payload(c)['economy']['dispatch']['ticket']['posted']==8
    assert .0<failed['time']-a['time']<5

def again(t):
    c=t.c;a=open_save(t)
    assert a['slot']==t.volume and a['credits']==0 and a['stage']=='rendezvous'
    assert a['sound'][5]==0 and not a['dock']
    if not a['move'] and not a['docking']:
        c.key("C")
        t.pause(.64)
    if int(c.version.removeprefix('crossing'))>=174:arrival_cameras(t)
    t.wait(lambda x:x['dock']=='relay','arrival after restart',140)
    t.pause(1.55)
    a=t.mark('arrival')
    assert a['sound'][5]==0 and a['sound'][1]==1
    b=failed(t,"交付并卸货","delivery")
    p=twice(t,b,'paid')
    assert p['pending']==12 and p['slot']==t.volume and p['credits']==1130 and p['data']['paid']==['BR-001']
    t.bill(p)
    c.key("C");t.pause(.46)
    assert payload(c)['credits']==1130
    t.wait(lambda x:x['phase']==3 and x['pending']==12,'departing hold',25)
    t.pause(.45)
    t.mark('collect')
    t.wait(lambda x:x['cart'][0]>8 and x['carrying'],'side platform',18)
    t.pause(.62)
    t.mark('truck')
    if int(c.version.removeprefix('crossing'))>=174:on_belt(t)
    t.wait(lambda x:x['phase']==3 and x['pending']==4 and not sum(x['slot']),'last trip',52)
    c.key('C');t.pause(.22);p=t.mark('exit-in-transit')
    assert p['busy'] and p['credits']==1130 and sum(p['stock'])==8
    t.bill(p)
    c.key('Escape')
    t.pause(.8)
    if not c.latest['paused']:
        c.key('Escape')
        t.pause(.52)
    p=t.mark("save-before-exit")
    assert p['paused'] and p['busy']
def saved_bill(t):
    c=t.c;s=open_save(t)
    t.bill(s)
    assert s['credits']==1130 and s['stage']=='settled' and s['data']['paid']==['BR-001'] and not sum(s['slot'])
    assert s['busy'] and s['pending']==4 and s['truckUnits']==4 and s['carrying'] and s['phase']==3
    assert sum(s['stock'])==8 and s['moving']==[0,4,0,0,0]
    t.wait(lambda w:not w['busy'],'complete restored offload',45)
    s=t.mark("paid-once")
    assert s['stock']==[8,4,0,0,0] and not s['pending'] and s['credits']==1130
    assert not enabled(s,'交付并卸货') and s['sound'][1]==0
    if not enabled(s,'查看新订单'):t.press('作业')
    t.refresh()
    after=payload(c)
    assert after['credits']==1130 and after['paid']==['BR-001'] and after['serial']==2
    assert len([m for m in after['economy']['ledger'] if m['kind']=='contract'])==1
if __name__=='__main__':
    v,n=sys.argv[1:3]
    for phase,fn in enumerate((inject,again,saved_bill),1):
        if len(sys.argv)>3 and phase<int(sys.argv[3]):continue
        h,hz=(1080,20) if phase==2 and int(v.removeprefix('crossing'))>=174 else (720,6)
        with Cockpit(v,n+'-'+str(phase),n,h,hz) as c:fn(Pilot(c))
