"""T0006. Four live marks at 720p. Ordinary dock commands; no live profiles."""
import json,sys,time,uuid
from pathlib import Path
from bay_trial306 import board, Dealer, SLOT, Cockpit, OUT, load, ledger
from flight_marker import digest,store

WATER=(OUT/'tests/agency196-a7386f/company_save.json','2297847ac99fbe13bc4b52d2b0a9bb7d6f92a7624a83a5e4c68367468a2702d4',4647)
def enabled(s):return [b['text'] for b in s['menu'] if b['on']]
def flat(s):return ''.join(''.join(s['words']+enabled(s)).split())

def version(n):
    v='crossing'+n
    p=load(OUT/(v+'-play')/'inputs.json')
    f=load(OUT/(v+'-fixture')/'inputs.json')
    assert __debug__ and len(p['inputs'])==488 and p['inputs']==f['playerInputs']
    assert p['gameSourceHash']==f['gameSourceHash']==load(OUT/'ue59'/(v+'-staged.json'))['source']
    return v,p['gameSourceHash']

def hold(n):
    v,same=version(n);tag='slots'+n+'-'+uuid.uuid4().hex[:6]
    print('profile',tag,flush=True)
    c=Cockpit(v,tag,tag,720,4,timeout=240)
    raw,pin,credits=WATER
    assert raw.resolve()==raw and digest(raw)==pin and credits==4647
    dest=c.user/SLOT
    assert c.user.parent==OUT/'profiles' and not any(c.user.iterdir()) and dest.resolve()==dest
    dest.parent.mkdir(parents=True)
    with dest.open('xb') as file:file.write(raw.read_bytes())
    assert digest(dest)==pin and dest.stat().st_nlink==1
    x=dict(game=same,seed=pin,shots={},checkpoints=[],player=False)
    with c:
        assert not c.settings['osInput'] and not c.settings['screenCaptured']
        c.deferred['verified-slots.json']=x
        t=Dealer(c);board(c,t)
        def view():
            a=c.action('state','model')
            c.deferred.pop('state-%03d.json'%c.ask,None)
            return a
        def save(k,s,photo=True):
            assert k not in x['shots'] and s['sit'] and not s['move'] and s['dock']=='haven'
            row=x['shots'][k]={key:s[key] for key in ('credits','words','time','pending','slot','busy','returning','carrying','truckUnits')}
            row['menu']=enabled(s)
            row['book']=ledger(s)
            if int(n)>=333:
                row['keyboard']=[x['text'] for x in s['menu'] if x.get('focus333')]
                if k in ('pick','refresh'):print('keyboard',row['keyboard'],flush=True)
            if photo:t.photo(k)
            print(k,row['credits'],sum(row['slot']),row['pending'],[w for w in row['words'] if w in ('待取','在途','预留','满')],flush=True)
            return s
        def snap(k,photo=True):
            t.pause(.4)
            return save(k,view(),photo)
        t.press('工程配件')
        initial=view();assert not initial['busy'] and sum(initial['slot'])==0
        c.key('Down');pick=snap('pick')
        assert '净水'in pick['words'] and ledger(initial)==ledger(pick)
        c.key('Right')
        refresh=snap('refresh')
        assert '试装2U'in flat(refresh) and ledger(initial)==ledger(refresh),flat(refresh)[-226:]
        c.key('Up');t.pause(.22);c.key('Down');t.pause(.26)
        t.press('最多');t.press('买入')
        trial=snap('trial')
        assert '1,031'in trial['words'] and '确认买入'in enabled(trial) and not sum(trial['slot'])
        assert ledger(trial)==ledger(initial)
        t.press('确认买入',.19)
        saw=set();clock=time.monotonic()
        while time.monotonic()-clock<139:
            s=view()
            real=sum(s['slot'])
            assert s['pending']+real==24 and s['credits']==3616 and (not s['carrying'] or s['truckUnits']<=s['pending'])
            x['checkpoints'].append([s['time'],real,s['pending'],s['busy'],s['carrying']])
            if not real and s['carrying'] and s['truckUnits']==8 and 'waiting'not in saw:
                save('waiting',s);saw.add('waiting')
            if real==8 and s['carrying'] and s['truckUnits']==8 and 'partial'not in saw:
                save('partial',s);saw.add('partial')
            if not s['busy']:break
            t.pause(.54)
        assert not s['busy']and sum(s['slot'])==24 and not s['pending']and saw=={'waiting','partial'},(saw,x['checkpoints'][-3:])
        full=snap('full')
        before=initial['data']['economy']['ledger']
        after=full['data']['economy']['ledger']
        assert before==after[:len(before)]
        assert [r['delta']for r in after[len(before):]if r.get('kind')=='buy']==[-1031]
        assert '确认买入' not in enabled(full)and full['credits']==3616
    assert load(c.target/'verified-slots.json')==x
    verify(c.target,n)

def verify(target,n):
    v,same=version(n)
    assert target.resolve()==target and target.parent==OUT/'tests'
    start=load(target/'start.json')
    assert start['programme']==same and start['exe']==load(OUT/(v+'-fixture')/'inputs.json')['exe']
    assert not start['osInput'] and not start['screenCaptured']
    x=load(target/'verified-slots.json')
    assert x['game']==same and not x['player']
    raw,pin,_=WATER
    assert x['seed']==pin and digest(raw)==pin
    marks=x['shots']
    assert set(marks)=={'pick','refresh','trial','waiting','partial','full'}
    assert marks['pick']['book']==marks['refresh']['book']==marks['trial']['book']
    assert '试装 1 U' in marks['pick']['words'] and '试装 2 U'in marks['refresh']['words']
    assert all(real+pending==24 for _,real,pending,*_ in x['checkpoints'])
    assert sorted({r[1] for r in x['checkpoints']})==[0,8,16,24]
    full=marks['full']
    assert full['credits']==3616 and full['book'][-1]==marks['pick']['book'][-1]+1
    assert full['slot']==[8,8,0,8,0] and not full['busy'] and not full['pending']
    if int(n)>=333:
        for label in ('pick','refresh'):
            # The accessible label includes both prices. Match the entire enabled cell.
            keys=marks[label]['keyboard']
            assert len(keys)==1 and keys==[b for b in marks[label]['menu'] if b.startswith('净水')],(label,keys)
        assert marks['pick']['keyboard']==marks['refresh']['keyboard']
        assert marks['waiting']['words'].count('待取')==2 and marks['waiting']['words'].count('在途')==1
        assert marks['partial']['words'].count('待取')==marks['partial']['words'].count('在途')==marks['partial']['words'].count('满')==1
        assert full['words'].count('满')==3 and '待取'not in full['words']
    end=load(target/'end.json')
    assert end['exit']==0 and end['normalWindowChecks']>0 and not end['exception'] and not end['closeTimeout'] and end['requested']==end['ack']
    log=load(target/'events.json')
    assert [e['value']for e in log if 'photo' not in e and e['op']=='key' and e['value']in ('Up','Down','Right')]==['Down','Right','Up','Down']
    assert [e['value']for e in log if 'photo' not in e and e['op']=='click'].count('确认买入')==1
    photos={e['photo']:e['hash']for e in log if 'photo'in e}
    assert set(photos)==set(marks) and all(digest(target/(a+'.png'))==b for a,b in photos.items())
    proof=dict(photo=photos,source=same,events=digest(target/'events.json'),proof=digest(target/'verified-slots.json'))
    out=target/'marks-ok.json'
    if out.exists():assert load(out)==proof
    else:store(out,proof)
    print('verified',target.name,flush=True)
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--verify':
        import re
        m=re.fullmatch(r'slots([0-9]{3})-[a-f0-9]{6}',sys.argv[2])
        assert m and __debug__
        verify(OUT/'tests'/sys.argv[2],m[1])
    elif len(sys.argv)==2 and sys.argv[1].isdigit():
        hold(sys.argv[1])
    else:raise SystemExit('use a build number or --verify slotsNNN-id')
