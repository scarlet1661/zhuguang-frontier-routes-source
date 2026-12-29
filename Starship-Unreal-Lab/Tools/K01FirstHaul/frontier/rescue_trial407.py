"""T0037. Open a synthetic pre-aid ledger and observe the next arrival. No input to the OS."""
from watch_trial389 import version,certified,blake3,envelope,digest,flat,enabled,Cockpit,OUT,SLOT,load
from bay_trial306 import board,Dealer
from rescue_check407 import bins
from contextlib import closing
from pathlib import Path
import sys,uuid,sqlite3,re,time,json
LAB=Path(__file__).resolve().parents[3]

def gate(ticket):
    if not __debug__:raise RuntimeError('Assertions required')
    path=LAB/'Automation/HarborDesk/desk.sqlite3'
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=2))as db:
        assert db.execute("SELECT 1 FROM dispatch WHERE active=1 AND phase='running' AND id=?",(ticket,)).fetchone()
        assert db.execute("SELECT id FROM tasks WHERE state='W'").fetchall()==[('T0037',)]
    assert not (OUT.parents[1]/'stop-shipping-acceptance').exists()

def seed(mode):
    folder=OUT/'tests/self407-t0037'
    proof=load(folder/'replay407.json')
    assert proof['idle641'] and proof['state'][1]['lots']==[dict(shift=642,sent=[4,2],relay=[[24,16],[20,14]],mine=[[0,0],[4,2]])]
    if mode=='legacy':
        source=folder/'synthetic-cycle640.json'
        assert source.resolve()==source and digest(source)==proof['before']
        data=load(source)['state'];e=data['economy'];b=e['district'];entry=e['ledger'][-1]
        assert data['state_schema']==27 and data['credits']==570 and data['stage']=='available'
        assert b['shift']==640 and b['wire']['asof']==639 and b['rules']==1 and 'rescue' not in b
        assert not any(bins(e)) and not b['load0'] and not b['load1'] and all(a==6 for a in b['low'].values())
        assert entry==dict(kind='district_shift',rules=1,through=640,count=1,delta=0)
        # One known empty non-market shift at 641. The real reader still has to replay and
        # validate every row. Leave time to board, then run across 642 at normal speed.
        entry.update(through=641,count=2);b['shift']=641;b['wire']['asof']=640
        data['district_elapsed']=95.
        return envelope(dict(engine='unreal',version=36),data),proof['before']
    assert re.fullmatch('supply(407|408)-legacy-[0-9a-f]{6}',mode)
    slot=OUT/'profiles'/mode/SLOT
    stamp=load(OUT/'tests'/mode/'arrival.json')['post']
    current=digest(slot)
    closed=certified(slot,current)
    if current!=stamp:
        # Exit may save once more. Prove the observed write became the backup
        # and only sub-shift time advanced, then reopen the actual primary.
        prior=certified(slot.with_name(slot.name+'.bak'),stamp)
        a,b=(json.loads(p['payload']) for p in (closed,prior))
        assert 120>a.pop('district_elapsed')>=b.pop('district_elapsed')>=0 and a==b
    return closed,current

def run(n,ticket,mode):
    gate(ticket)
    v,stamp=version(n)
    initial=mode=='legacy'
    tag='supply'+n+('-legacy-' if initial else '-reopen-')+uuid.uuid4().hex[:6]
    print(tag,stamp,flush=True)
    packet,pin=seed(mode)
    c=Cockpit(v,tag,tag,720,4,timeout=138)
    path=c.user/SLOT
    assert c.user.parent==OUT/'profiles' and not any(c.user.iterdir()) and path.resolve()==path
    path.parent.mkdir(parents=True)
    with path.open('x',encoding='utf8')as f:json.dump(packet,f,ensure_ascii=False,separators=(',',':'))
    assert path.stat().st_nlink==1
    rec=dict(tag=tag,original=pin,test=digest(path),version=stamp,mode=mode,originalShift=640,synthetic=True,views={})
    gate(ticket)
    with c:
        assert c.settings['existing'] and not c.settings['osInput'] and not c.settings['screenCaptured']
        c.deferred['arrival.json']=rec
        check=c.check;act=c.action;last=0.
        def guard():
            nonlocal last
            if time.monotonic()-last>.6:
                try:gate(ticket)
                except BaseException:
                    if c.p.poll() is None:c.owned.stop()
                    raise
                last=time.monotonic()
            check()
        c.check=guard
        def action(*a,**kw):
            reply=act(*a,**kw)
            c.deferred.pop('state-%03d.json'%c.ask,None)
            return reply
        c.action=action
        t=Dealer(c)
        def read():return c.action('state')
        def mark(key,photo=True):
            z=read();d=z['data'];e=d.get('economy',{});b=e.get('district',{})
            row=rec['views'][key]={k:z.get(k)for k in ['dock','stage','sit','message','credits','words','slot']}
            row.update(menu=enabled(z),bins=bins(e)if b else [],clock=d.get('district_elapsed'),shift=b.get('shift'),
                       lots=b.get('rescue'),rules=b.get('rules'),relay=e.get('stocks',{}).get('relay'),ledger=e.get('ledger',[])[-3:])
            print(key,row['shift'],row['clock'],row['bins'],row['lots'],str(z.get('message',''))[:64],flush=True)
            if photo:t.photo(key)
            return z
        def parts():
            if any(u.startswith('工程配件') for u in enabled(read())):t.press('工程配件')
            t.pause(.62)
        def exact(d):
            e=d['economy'];b=e['district']
            assert b['shift']==642 and b['rules']==2 and b['rescue']==dict(lots=1,parts=4,food=2,last=642)
            assert bins(e)==[0,0,0,0,0,4,2,0]
            assert [e['stocks']['relay'][k]for k in ('parts','food')]==[20,14]
            assert [r for r in e['ledger'] if r.get('rescue')]==[dict(kind='district_shift',rules=1,
                    delta=0,count=1,through=642,rescue=dict(rules=1,parts=4,food=2,**{'from':'relay','to':'mine_surface'}))]
            assert d['credits']==570 and d['paid']==['BR-001','BR-002','BR-003','BR-004']
        try:
            board(c,t);parts()
            z=mark('before' if initial else 'reopen')
            assert z['sit'] and z['dock']=='haven' and z['credits']==570 and sum(z['slot'])==13
            if initial:
                q=z['data']['economy']
                assert q['district']['shift']==641 and bins(q)==[0]*8 and not q['district'].get('rescue')
                print('trade',str(z['words'])[:477],str(enabled(z))[:246],flush=True)
                deadline=time.monotonic()+43
                while time.monotonic()<deadline and read()['data']['economy']['district']['shift']==641:
                    t.pause(.45)
                t.pause(1.3)
                z=mark('landed')
            exact(z['data'])
            assert '远望站预计' not in flat(z)
            if initial:
                prev=''.join(rec['views']['before']['words']).replace(' ','')
                assert '远望站预计下一班送来4U' in prev,prev[:520]
            if int(n)>=408:
                def check_room(view,expected):
                    words=view['words']
                    spot=words.index('石脊')
                    row=''.join(words[spot:spot+4]).replace(' ','')
                    assert ('可收%dU'%expected) in row and '远望站预计' not in row,row
                check_room(z,12)
                t.press('食品');t.pause(.55)
                food=mark('food')
                exact(food['data'])
                check_room(food,14)
            t.pause(.9);guard()
            sealed=certified(path,digest(path))
            exact(json.loads(sealed['payload']))
            rec['post']=digest(path)
        except Exception:
            gate(ticket)
            if c.p.poll() is None and not c.exception:
                t.photo('fault')
                a=read();print(a.get('dock'),a.get('sit'),str(enabled(a))[:174],str(a.get('words'))[:261],flush=True)
            raise
        gate(ticket)
    gate(ticket)
    end=load(c.target/'end.json')
    assert end['exit']==0 and not end['exception'] and not end['closeTimeout'] and end['requested']==end['ack']
    print('verified',tag,rec['post'],digest(path),end['ack'])
if __name__=='__main__':run(*sys.argv[1:])
