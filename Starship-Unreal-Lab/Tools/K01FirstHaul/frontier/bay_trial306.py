"""Shipping twin. Compare the visible miniature against the actual 3D rack.
Only the observer reads components. Run real UI commands on private synthetic saves.
"""
import json, math, re, shutil, sys, time, uuid
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mixed_check import certified,OUT,SLOT,load
from seat import Dealer,Cockpit
from dock_trial305 import checkpoint

TINT={'water':(.47,.73,.91),'parts':(.818,.875,.72),'food':(.94,.78,.495),'medicine':(1.,1.06,1.08)}
STACK={1:8,2:8,3:4,4:8,5:4}

def poses(rows,layer):
    return [r[1:] for r in rows if r[0]==layer]

def compare(a,b):
    """1:1 assignment, including colour, case shell, position and orientation."""
    left=list(b)
    for x in a:
        def same(y):
            return (x[0]==y[0] and math.dist(x[1:4],y[1:4])<.05 and
                min(math.dist(x[4:8],[i*s for i in y[4:8]]) for s in (-1,1))<.0001 and
                math.dist(x[8:],y[8:])<.0001)
        ix=next((i for i,y in enumerate(left) if same(y)),None)
        assert ix is not None,(x,len(left),sorted(left,key=lambda y:math.dist(x[1:4],y[1:4]))[:2])
        left.pop(ix)
    assert not left,left[:2]

def validate(s,expected,plan):
    m=s['model']
    rows=m['slots306']
    assert [r[:2] for r in rows]==[[k,STACK[k]] for k in sorted(expected)],rows
    assert not m['snow'] and not m['closed'] and m['ports']==2 and m['present']>100
    assert not any(m[k] for k in ('err','miss','leak','ramp')),m['offset']
    assert m['live']==(plan is None),(m['live'],plan,s['words'][:28])
    scan=expected if plan is None else plan
    for r in rows:
        j=r[0]
        assert (r[3],r[7],r[8],r[2])==(j in (3,5),expected[j],scan[j],scan[j]-expected[j]),(r,expected,scan)
        assert s['slot'][j-1]==expected[j] and not r[-1],(r,s['slot'])
    skins=m['skins306']
    manifest=Counter()
    loc=[]
    for j,n,code,kind,role,item,content,x,y,z in m['cases306']:
        assert n in (1,4) and code==('L-4' if n==4 else 'S-1')
        manifest[j]+=n
        goods=item if role=='trade' else content
        col=TINT.get(goods,(1,1,1)) if n==1 else (1,1,1)
        loc.append([f'SM_Insulated{n}',x,y,z,0,0,0,1,1,1,1,*col])
    assert all(manifest[j]==n for j,n in scan.items()),(manifest,scan)
    boxes=poses(skins,2 if plan is None else 1)
    compare(loc,boxes)
    if plan is None:compare(poses(skins,0),boxes)
    return boxes

def ledger(s):
    d=s['data']['economy']
    return [s['credits'],s['slot'],d['hold'],d['stocks'],len(d['ledger'])]

def attach(c):
    old=OUT/'tests/agency196-a7386f/company_save.json'
    base=json.loads(certified(old,"2297847ac99fbe13bc4b52d2b0a9bb7d6f92a7624a83a5e4c68367468a2702d4")['payload'])
    assert base['credits']==4647 and base['flight']['dock']=='haven'
    dest=c.user/SLOT
    assert not any(c.user.iterdir()) and dest.resolve()==dest and not dest.exists()
    dest.parent.mkdir(parents=True)
    shutil.copyfile(old,dest)

def board(c,t):
    t.wait(lambda s:s['title'] and not s['cover'],'start',40)
    t.pause(.69);t.press('继续游戏')
    t.wait(lambda s:s['started'] and not s['cover'],'takeover',28);t.pause(1.67)
    at=c.action("state")
    if not at['sit']:
        if at['at'][0]<120:t.walk(137,3)
        for attempt in range(4):
            a,b,_=c.action("state")["at"]
            dist=math.hypot(574-a,-54-b)
            if dist<24:break
            t.face(math.degrees(math.atan2(-54-b,574-a)),-6)
            t.go("W",dist/400)
            t.pause(.32)
        x,y,_=c.action("state")["at"]
        assert math.hypot(x-574,y+54)<32,(x,y)
        t.sit()
    if not any(b['text'].startswith('交易') for b in t.buttons()):t.press("靠港")
    t.press("交易")

def drag(c,t):
    for i in range(19):
        a=.5-.5*math.cos(math.pi*i/18)
        kind='down' if i==0 else 'up' if i==18 else 'move'
        d=c.action('state','pointer',gesture=kind,sx=.5+.158*a,sy=.5+.196*a,right=0,overBuy=0,wheel=0)
        p=d['pointer']
        assert p['shown'] and p['handled'] and p['eventUser']==p['user'] and p['user']>0
        assert not d['busy'] and not sum(d['slot']) and d['credits']==4647
        t.pause(.032)
    assert abs(p['turn']+38)>12 and abs(p['pitch']-47)>6

def dock(c,t,mode):
    report=c.deferred['bays.json']={'mode':mode,'version':c.version,'checks':{},'motion':[]}
    def state():
        s=c.action('state','model')
        c.deferred.pop('state-%03d.json'%c.ask,None)
        return s
    def see(tag,photo=True):
        t.pause(.52)
        s=state()
        m=s['model']
        report['checks'][tag]={**{k:s[k] for k in ('slot','dock','credits','busy','words','time')},
            'summary':ledger(s)[:2]+[ledger(s)[-1]],
            'menu':[b['text'] for b in s['menu'] if b['on']],
            'model':{k:v for k,v in m.items() if k!='bounds'}}
        print(tag,s['credits'],s['slot'],m['live'],[r[2] for r in m['slots306']],len(m['cases306']),flush=True)
        if photo:t.photo(tag)
        return s
    def send(tag,total,photo=False):
        t.press('确认买入',delay=.13)
        seen=set();start=time.monotonic()
        while time.monotonic()-start<165:
            s=state();m=s['model']
            entry={k:s[k] for k in ('time','pending','slot','busy','phase','returning','credits','carrying','payload')}
            entry.update({k:m[k] for k in ('threshold','cargo','live','ramp','leak','err','miss','ports')})
            entry['test']=tag
            entry['onscreen']=len(poses(m['skins306'],2))
            entry['cuts']=m.get('cuts307',[])
            entry['fail']=m.get('fail307',[])
            report['motion'].append(entry)
            if tag=='mixed' and int(c.version[8:])>=310:
                # Follow the actual pre-existing green part inside both the ship
                # and its live miniature, including the old 1.30 m hidden interval.
                assert s['slot'][4] in (1,4),entry
                px,py,pz=fixed[7:]
                for layer in (0,2):
                    shapes=poses(m['skins306'],layer)
                    green=[r for r in shapes if math.dist(r[-3:],TINT['parts'])<.001]
                    assert len(green)==1 and math.dist(green[0][1:4],(px,py,pz))<.05,(entry,green)
                    for r in shapes:
                        if math.dist(r[-3:],TINT['water'])<.001:
                            x,y,z=r[1:4]
                            assert abs(px-x)>=49.98 or abs(py-y)>=53.98 or abs(pz-z)>=49.98,(entry,r,fixed)
                entry['bothStable']=True
                if s['pending']==3 and s['carrying'] and .87<s['payload'][0]<2.16:
                    assert entry['onscreen']==32 and s['slot'][4]==1,entry
                    entry['merge310']=True
                    if 'meeting' not in seen:
                        t.photo('meeting')
                        seen.add('meeting')
            assert not entry['fail'],entry
            for name,cpu,lo,hi,flag,hot,whole,n,y,skin in entry['cuts']:
                assert lo<320<=hi and not flag and hot and not whole and skin,entry
                assert n and abs(y-320)<.001,entry
            if entry['cuts']:
                if photo and 'lip' not in seen:t.photo(tag+'-lip')
                seen.add('lip')
            assert m['live'] and m['ports']==2 and not any(m[k] for k in ('err','leak','miss','ramp')),entry
            if s['carrying'] and not sum(s['slot']) and s['payload'][0]>4.25:
                assert not entry['onscreen'] and not m['threshold'],entry
                seen.add('outside')
            if s['carrying'] and m['threshold'] and 'door' not in seen and s['payload'][0]>2.69:
                seen.add('door')
            if not s['pending'] and s['busy']:seen.add('home')
            if not s['busy']:
                assert not s['pending'] and sum(s['slot'])==total,(entry,seen)
                if photo:assert seen=={'door','outside','home','lip'},seen
                print('delivered',tag,total,seen,flush=True)
                return
            t.pause(.016 if 2.4<s['payload'][0]<4.7 else .17)
        raise TimeoutError(tag)
    empty={1:0,2:0,4:0}
    full={1:8,2:8,4:8}
    if mode=='contract':
        s=see('relief')
        assert s['dock']=='relay' and s['credits']==0
        validate(s,{1:8,2:4,4:0},None)
        assert all(r[4]=='contract' for r in s['model']['cases306'])
        t.press('货舱')
        validate(see('split'),{1:8,2:4,4:0},None)
    elif mode=='load':
        t.press('净水');t.press('最多');t.press('买入')
        first=see('quote')
        assert first['credits']==4647 and '1,031' in first['words']
        cases=validate(first,empty,full)
        assert len(cases)==24 and not poses(first['model']['skins306'],0)
        drag(c,t)
        compare(cases,validate(see('dragged'),empty,full))
        t.press('全船');t.press('取消报价')
        restored=see('empty')
        assert ledger(restored)==ledger(first)
        assert not validate(restored,empty,None)
        t.press('买入')
        compare(cases,validate(see('second',False),empty,full))
        c.key('Escape')
        back=see('escape',False)
        assert not validate(back,empty,None) and ledger(back)==ledger(first)
        t.press('买入')
        compare(cases,validate(see('again',False),empty,full))
        send('loading',24,True)
        real=see('stowed')
        assert real['credits']==3616 and real['data']['economy']['hold']['water']['units']==24
        compare(cases,validate(real,full,None))
        t.press('货舱')
        compare(cases,validate(see('locked'),full,None))
    else:
        t.press('升级');t.press('核对报价');t.press('确认安装')
        t.press('查看下一级');t.press('核对报价');t.press('确认安装')
        t.press('交易');t.press('工程配件');t.press('买入')
        rack={**empty,3:0,5:0}
        pick={**rack,5:1}
        check=see('spares',False)
        compare_one=validate(check,rack,pick)
        send('part',1)
        single=see('single',False)
        compare(compare_one,validate(single,pick,None))
        def part(s):
            rows=[r for r in s['model']['cases306'] if r[5]=='parts']
            assert len(rows)==1 and rows[0][0]==5,rows
            return rows[0]
        fixed=part(single)
        assert single['credits']==1839 and single['data']['economy']['hold']['parts']['units']==1
        t.press('净水');t.press('最多');t.press('买入')
        capacity={**full,3:4,5:4}
        offer=see('expanded')
        compare_all=validate(offer,pick,capacity)
        assert part(offer)==fixed and offer['credits']==single['credits']
        assert offer['data']['economy']['hold']==single['data']['economy']['hold']
        send('mixed',32)
        if int(c.version[8:])>=310:assert any(x.get('merge310') for x in report['motion'])
        done=see('mixed')
        compare(compare_all,validate(done,capacity,None))
        assert part(done)==fixed and done['credits']==469
        report['stationaryPart']=[fixed,part(offer),part(done)]
        assert Counter(x[5] for x in done['model']['cases306'])=={'water':31,'parts':1}
        t.press('货舱')
        compare(compare_all,validate(see('upper'),capacity,None))
    report['passed']=True

def run(v,mode):
    assert __debug__ and re.fullmatch('crossing[0-9]+',v) and int(v[8:])>=306 and mode in ('load','contract','mixed')
    name='bay'+v[8:]+'-'+mode+'-'+uuid.uuid4().hex[:6]
    print(name,flush=True)
    runner=Cockpit(v,name,name,1080,3,timeout=317)
    if mode=='contract':checkpoint(runner,'unload')
    else:attach(runner)
    with runner as c:
        t=Dealer(c)
        board(c,t)
        dock(c,t,mode)
    assert load(c.target/'end.json')['exit']==0
    if mode=='mixed':
        import hashlib
        dest=c.user/SLOT
        sha=hashlib.sha256(dest.read_bytes()).hexdigest()
        disk=json.loads(certified(dest,sha)['payload'])
        entries=[r for r in disk['economy']['ledger'] if r['kind']=='buy']
        assert [(r['good'],r['qty'],r['delta']) for r in entries[-2:]]==[('parts',1,-108),('water',31,-1370)]
        assert disk['credits']==469
        assert {k:v['units'] for k,v in disk['economy']['hold'].items() if v['units']}=={'parts':1,'water':31}
        print('saved transactions verified',sha,flush=True)

def resume(v,mode,previous):
    import hashlib
    assert __debug__ and mode=='reload' and re.fullmatch('crossing[0-9]+',v)
    assert re.fullmatch('bay'+v[8:]+'-mixed-[0-9a-f]{6}',previous)
    root=OUT/'tests'/previous
    start=load(root/'start.json')
    source=OUT/'profiles'/previous/SLOT
    assert start['user']==str(OUT/'profiles'/previous) and root.resolve()==root
    assert start['programme']==load(OUT/(v+'-play')/'inputs.json')['gameSourceHash']
    assert load(root/'end.json')['exit']==0 and load(root/'bays.json')['passed']
    before=load(root/'bays.json')['checks']['mixed']['model']
    original=poses(before['skins306'],0)
    assert len(original)==32
    sha=hashlib.sha256(source.read_bytes()).hexdigest()
    old=json.loads(certified(source,sha)['payload'])
    name='bay'+v[8:]+'-reload-'+uuid.uuid4().hex[:6]
    print(name,flush=True)
    runner=Cockpit(v,name,name,1080,3,timeout=134)
    dest=runner.user/SLOT
    assert not any(runner.user.iterdir()) and dest.resolve()==dest
    dest.parent.mkdir(parents=True)
    shutil.copyfile(source,dest)
    assert hashlib.sha256(dest.read_bytes()).hexdigest()==sha
    with runner as c:
        t=Dealer(c);board(c,t)
        t.pause(.68)
        reopened=c.action('state','model')
        assert not reopened['busy'] and reopened['credits']==old['credits']==469
        current=reopened['data']['economy']
        assert current['hold']==old['economy']['hold']
        def sales(e):
            return [r for r in e['ledger'] if r['kind'] in ('buy','sell')]
        assert sales(current)==sales(old['economy'])
        full={1:8,2:8,3:4,4:8,5:4}
        compare(original,validate(reopened,full,None))
        assert reopened['model']['cases306']==before['cases306']
        t.press('货舱');t.pause(.65)
        compare(original,validate(c.action('state','model'),full,None))
        t.photo('resumed')
        c.deferred['readback.json']=dict(origin=previous,sha=sha,credits=469,sales=len(sales(current)),
            last=sales(current)[-2:],count=len(original),samePhysicalCases=True)
        if int(v[8:])>=310:
            assert all('试卸' not in word for word in reopened['words'])
            t.press('工程配件');t.pause(.32)
            before_sale=c.action('state','model')
            assert before_sale['model']['live'] and not any(r[2] for r in before_sale['model']['slots306'])
            t.press('卖出');t.pause(.32)
            quote=c.action('state','model')
            assert any('试卸' in word for word in quote['words']) and quote['credits']==469
            assert [r[2] for r in quote['model']['slots306']]==[0,0,0,0,-1]
            assert quote['model']['live'] and ledger(quote)==ledger(reopened)
            compare(original,poses(quote['model']['skins306'],2))
            t.press('取消报价');t.pause(.32)
            cancel=c.action('state','model')
            assert ledger(cancel)==ledger(reopened)
            compare(original,validate(cancel,full,None))
            c.deferred['readback.json']['saleConfirmedOnlyAsQuote']=True
    assert load(c.target/'end.json')['exit']==0

if __name__=='__main__':
    if sys.argv[2]=='reload':resume(*sys.argv[1:])
    else:run(*sys.argv[1:])
