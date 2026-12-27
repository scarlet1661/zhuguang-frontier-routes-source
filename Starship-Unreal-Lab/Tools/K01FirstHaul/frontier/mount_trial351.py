"""Fit from the regular desk in an isolated normal-quality UE client.
Trace only real meshes. The observer supplies measurements, never a pose, cargo or hardware."""
import hashlib,json,math,re,sys,uuid
from bay_trial306 import attach,board,Dealer,Cockpit,OUT,SLOT,load,certified
from isolate import store

def disk_state(path):
    assert path.resolve()==path and path.is_relative_to(OUT/'profiles')
    sha=hashlib.sha256(path.read_bytes()).hexdigest()
    payload=json.loads(certified(path,sha)['payload'])
    racks=[x for x in payload['economy']['rigs'].values() if isinstance(x,dict) and 'rack'in x]
    assert len(racks)==1
    return dict(sha=sha,rack=racks[0]['rack'],credits=payload['credits'],owned=racks[0]['owned'])

def finish(run):
    end=load(run.target/'end.json')
    assert end['exit']==0 and end['ack']==end['requested'] and not end['closeTimeout'] and not end['exception']
    assert not run.settings['osInput'] and not run.settings['screenCaptured']

def boot(tag,name,seed=''):
    assert __debug__ and re.fullmatch('crossing[0-9]{3,4}',tag)
    key=name+tag[8:]+'-'+uuid.uuid4().hex[:6]
    print(key,flush=True)
    run=Cockpit(tag,key,key,720,3,timeout=182)
    if not seed:attach(run)
    else:
        assert re.fullmatch(r'mount[0-9]{3,4}-[0-9a-f]{6}',seed)
        test=OUT/'tests'/seed
        assert load(test/'end.json')['exit']==0 and load(test/'start.json')['programme']==load(OUT/(tag+'-play')/'inputs.json')['gameSourceHash']
        path=OUT/'profiles'/seed/SLOT
        evidence=load(test/'installed.json')
        assert disk_state(path)==evidence
        dest=run.user/SLOT
        assert dest.resolve()==dest and not any(run.user.iterdir())
        dest.parent.mkdir(parents=True)
        raw=path.read_bytes()
        assert hashlib.sha256(raw).hexdigest()==evidence['sha']
        with dest.open('xb') as f:f.write(raw)
    return run

def digits(n):
    return [n//100,(n//10)%10,n%10]
def sample(t,label,live,draft=None,shot=True):
    c=t.c
    if shot:t.pause(.42)
    s=c.action('state','rail351')
    x=s['rail351']
    x.update(aim=s['aim'],at=s['at'],pitch=s['pitch'],yaw=s['yaw'],credits=s['credits'],
             ledger=[[r['rack'],r['delta']]for r in s['data']['economy']['ledger'] if r['kind']=='ship_bus'])
    store(c.target/(label+'.json'),x)
    print(label,x['hardware'],x['code'],x['passes'],x['aim'],x.get('A',{}).get('print',''),flush=True)
    if shot:t.photo(label.lower())
    assert x['hardware']==live and all(x[key]['part']==d and x[key]['mesh'] for key,d in zip('ABC',digits(live))),x
    if draft is not None:
        assert x['code']==draft and x['open'],x
        for key,installed,offer in zip('ABC',digits(live),digits(draft)):
            row=x[key]
            assert row['print'] and row['aligned'] and (row['print']==row['mesh'])==(installed==offer),row
            if installed==offer:assert row['material'],row
    return x
def join(was,now):
    for k in 'ABC':
        assert was[k]['print']==now[k]['mesh'] and math.dist(was[k]['face'],now[k]['face'])<.001,(k,was[k],now[k])
def visit(tag,pair=True):
    run=boot(tag,'mount')
    code=507 if pair else 60
    charge=870 if pair else 640
    with run as c:
        t=Dealer(c);board(c,t)
        t.press('船装')
        start=sample(t,'plain',0,0)
        assert start['credits']==4647 and not start['ledger']
        if pair:
            # Match the existing 314 before frame, including the not-yet-committed choice.
            t.press('推力调节');t.press('B ');t.press('叠载架');t.press('C ');t.press('保冷机')
            blocked=sample(t,'conflict',0,147)
            assert not blocked['ledger'] and not any(b['text']=='购买并安装' for b in t.buttons())
            t.press('试配 2')
            matched=sample(t,'selected',0,47)
            assert not matched['ledger'] and matched['credits']==4647
            t.press('恢复现装');t.press('A ')
            t.press('分析仪')
            one=sample(t,'reader',0,500)
            t.press('C ')
            same=sample(t,'focus',0,500,False)
            assert same['passes']==one['passes']
            t.press('保冷机')
        else:
            t.press('B ');t.press('采集头')
        quote=sample(t,'draft',0,code)
        assert quote['credits']==4647 and not quote['ledger']
        if pair:
            # Cancel visually first. Live trade must show plates while an unsaved
            # fit draft is still suspended in the workbench.
            t.press('交易',.7)
            trade=sample(t,'unquoted',0,None,False)
            join(start,trade)
            assert not trade['trialLab'] and all(trade[k]['print']==trade[k]['mesh'] for k in 'ABC')
            t.press('船装',.45)
            recalled=sample(t,'recalled',0)
            assert recalled['code']==code and not recalled['ledger']
        t.press('恢复现装')
        reset=sample(t,'cancel',0,0,False)
        join(start,reset)
        assert not reset['trialLab']
        if pair:
            t.press('A ');t.press('分析仪');t.press('C ');t.press('保冷机')
        else:t.press('采集头')
        q2=sample(t,'confirm',0,code,False)
        assert q2['passes']>quote['passes']
        t.press('购买并安装',.85)
        actual=sample(t,'mounted',code,code)
        join(quote,actual)
        assert not actual['trialLab'] and all(z['match'] for z in actual['top'])
        assert sorted(quote['trialLab'])==sorted(z['mesh'] for z in actual['top'] if z['mesh'] not in {w['mesh']for w in start['top']})
        assert actual['credits']==4647-charge and actual['ledger']==[[code,-charge]]
        t.press('交易',.62);t.press('船装',.43)
        again=sample(t,'returned',code,code,False)
        join(quote,again)
    finish(run)
    proof=disk_state(run.user/SLOT)
    assert proof['rack']==code and proof['credits']==4647-charge
    store(run.target/'installed.json',proof)
    return run.target.name

def walk(t,code):
    c=t.c
    t.press('航行',.35)
    c.key('E');t.wait(lambda s:not s['sit'],'stand');t.pause(.76)
    t.walk(-215,5);t.walk(-610,8,-9);t.walk(-772,1,-9);t.walk(-845,0,-10)
    t.face(180,-42);t.pause(.38)
    sample(t,'bench',code)
    for i,n in enumerate(digits(code)):
        if not n:continue
        a=c.action('state')
        x,y,h=a['at']
        ang=math.degrees(math.atan2(20-20*i-y,-940.41-x))
        tilt=math.degrees(math.atan2(68-h-76,math.hypot(-940.41-x,20-i*20-y)))
        key='ABC'[i]
        for p in (tilt,tilt-2.7,tilt+2.7,tilt+5.,tilt-5.):
            t.face(ang,p,.29);t.pause(.24)
            if c.action('state')['aim']=='rack_'+key:break
        shut=sample(t,'shut'+key,code)
        assert shut['aim']=='rack_'+key and abs(shut[key]['pose'][0])<.001,shut
        c.key('E');t.pause(.84)
        opened=sample(t,'open'+key,code)
        for other in 'ABC':
            assert abs(opened[other]['pose'][0]-(14 if other==key else 0))<.001,opened
            assert opened[other]['mesh']==shut[other]['mesh']
        c.key('E');t.pause(.7)
        closed=sample(t,'closed'+key,code,None,False)
        assert math.dist(shut[key]['pose'],closed[key]['pose'])<.001

def reload_test(tag,seed,strip=False):
    proof=load(OUT/'tests'/seed/'installed.json')
    code=proof['rack']
    run=boot(tag,'strip' if strip else 'aisle',seed)
    with run as c:
        t=Dealer(c);board(c,t);t.press('船装',.56)
        restored=sample(t,'loaded',code,code,not strip)
        join(load(OUT/'tests'/seed/'draft.json'),restored)
        assert restored['credits']==proof['credits']
        if strip:
            for key,n in zip('ABC',digits(code)):
                if n:t.press(key+' ');t.press('卸下')
            empty=sample(t,'unmount',code,0,False)
            t.press('确认换装',.69)
            actual=sample(t,'cleared',0,0)
            join(empty,actual);join(load(OUT/'tests'/seed/'plain.json'),actual)
            assert actual['credits']==proof['credits'] and actual['ledger']==restored['ledger']+[[0,0]]
            t.press('交易',.62);t.press('船装',.43)
            joined=sample(t,'return',0,0,False)
            join(empty,joined)
        else:walk(t,code)
    finish(run)
    evidence=disk_state(run.user/SLOT)
    assert evidence['rack']==(0 if strip else code) and evidence['owned']==proof['owned']
    store(run.target/'checked.json',dict(seed=seed,snapshot=evidence))
    print('verified',run.target.name,'from',seed,flush=True)

if __name__=='__main__':
    tag,action=sys.argv[1:3]
    if action in ('collector','pair'):visit(tag,action=='pair')
    elif action in ('walk','strip'):reload_test(tag,sys.argv[3],action=='strip')
    else:raise ValueError(action)
