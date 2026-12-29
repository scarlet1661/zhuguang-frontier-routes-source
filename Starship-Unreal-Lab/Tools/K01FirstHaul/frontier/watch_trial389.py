"""T0054: private synthetic roster, ordinary Slate controls, actual crew path and one-second ticks."""
import json
import sys
import time
import uuid
import sqlite3
from contextlib import closing
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from flight_marker import SLOT, OUT, Pilot, Cockpit, load, digest
from meadow_glass import blake3


def version(n):
    v='crossing'+n
    p=load(OUT/(v+'-play')/'inputs.json')
    f=load(OUT/(v+'-fixture')/'inputs.json')
    assert __debug__ and len(p['inputs'])==488 and p['inputs']==f['playerInputs']
    assert p['gameSourceHash']==f['gameSourceHash']==load(OUT/'ue59'/(v+'-staged.json'))['source']
    return v,p['gameSourceHash']


def enabled(s):
    return [b['text'] for b in s['menu'] if b['on']]


def flat(s):
    return ''.join(''.join(s['words']+enabled(s)).split())


def certified(p,pin):
    assert p.resolve()==p and digest(p)==pin
    r=load(p)
    assert blake3(r['payload'].encode()).hexdigest()==r['blake3']
    return r


def envelope(raw,d):
    q=json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    return dict(raw,payload=q,blake3=blake3(q.encode()).hexdigest())


SEED='roster189-3264e8/stopped.json'
PIN='cc5c9be00f3f7558a41007257b8ba448df2bdfcf4a151e1ed8a542dbf97f3ca0'
HULL='legacy-kestrel-0001'


def gate(ticket):
    path=OUT.parents[1]/'HarborDesk/desk.sqlite3'
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=3)) as db:
        assert db.execute("SELECT 1 FROM dispatch WHERE id=? AND active=1 AND phase='running'",(ticket,)).fetchone()
        assert db.execute("SELECT id FROM tasks WHERE state='W'").fetchall()==[('T0054',)]
    assert not (OUT.parents[1]/'stop-shipping-acceptance').exists()


CONTINUED='watch389-same-c087b5'
STAMP='32cd5ae9ebe9c64f01c2b860d6a06fc5c6938f32cb6bc0a2b8cd99a4ac6952cc'


def seed(case):
    if case=='resume':
        return certified(OUT/'profiles'/CONTINUED/SLOT,STAMP)
    raw=certified(OUT/'tests'/SEED,PIN)
    d=json.loads(raw['payload'])
    e=d['economy']
    rows=e['ledger']
    assert d['credits']==260 and d['crew_view']['seated'] and d['flight']['dock']=='haven'
    assert rows[-4]['kind']=='crew_hire' and [r['op'] for r in rows[-3:]]==[4,2,3]
    assert case in ('fresh','three','same','legacy')
    pending=rows[-3:]
    del rows[-3:]
    if case!='legacy':del e['watch']
    if case=='fresh':
        del d['engineer']
        rows.pop()
    else:
        route=['haven','relay','meadow' if case!='same' else 'haven','haven']
        for i,(a,b) in enumerate(zip(route,route[1:]),1):
            rows.extend([dict(kind='crew_reserve',leg=i,employment=1,origin=a,delta=-80),
                         dict(kind='crew_paid',leg=i,employment=1,port=b,delta=0)])
            d['credits']-=80
        d['engineer'].update(leg=3,paid=3)
        if case=='legacy':
            # Version 1 locked five seconds even after these pay slips. Preserve the
            # assignment, its pilot takeover and the original unmodified v1 ledger suffix.
            rows.extend(pending)
            assert e['watch'][HULL]['need']==5 and pending[-1]['rules']==1
    return envelope(raw,d)


class Roster(Pilot):
    def __init__(self,c,ticket):
        super().__init__(c)
        self.ticket=ticket
        self.next_check=0.
        self.check()
        self.report={'game':c.settings['programme'],'steps':{},'assisted':True,'realPlayers':0}
        c.deferred['roster.json']=self.report

    def pause(self,n):
        end=time.monotonic()+n
        while time.monotonic()<end:
            self.check()
            time.sleep(max(0,min(.25,end-time.monotonic())))

    def wait(self,pred,reason,seconds):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            self.check()
            if pred(self.c.latest):return
            time.sleep(.025)
        raise TimeoutError(reason,self.c.latest['message'])

    def read(self):
        self.check()
        s=self.c.action('state')
        self.c.deferred.pop('state-%03d.json'%self.c.ask,None)
        return s

    def check(self):
        if time.monotonic()>self.next_check:
            gate(self.ticket)
            self.next_check=time.monotonic()+.5
        self.c.check()

    def buttons(self):
        return [b for b in self.read()['menu'] if b['on']]

    def panel(self,key,need=(),photo=False,expand=False):
        s=self.read()
        if expand and any('船员履历' in q and q.startswith('+') for q in enabled(s)):
            self.press('+    船员履历')
            s=self.read()
        d=s['data']
        e=d['economy']
        text=flat(s)
        msg=dict(labels=s['words'],buttons=enabled(s),watch=e.get('watch',{}),
                 credit=d['credits'],employee=d.get('engineer',{}).get('employment'),
                 receipts=[x for x in e['ledger'] if x['kind']=='watch_action'])
        self.report['steps'][key]=msg
        print(key,msg['employee'],msg['credit'],msg['watch'].get('rev'),flush=True)
        if photo:self.photo(key)
        for word in need:assert word in text,(key,word,text)
        return msg

    def work(self):
        self.press('作业')
        self.press('值班')

    def crew(self):
        self.press('靠港')
        self.press('船员')

    def complete(self,job,seconds,count=1):
        start=time.monotonic()
        while time.monotonic()-start<55:
            now=self.read()['data']['economy']
            w=now['watch']
            b=w[HULL]
            if not b['assignment']:
                assert b['called' if job==1 else 'countedBy']=='engineer'
                assert w['comms' if job==1 else 'stow']==count
                events=[x for x in now['ledger'] if x['kind']=='watch_action']
                assert events[-seconds-1]['op']==job+2
                assert [x['ticks'] for x in events[-seconds:]]==list(range(1,seconds))+[0]
                assert all(x['op']==6 and x['task']==job for x in events[-seconds:])
                self.report.setdefault('completed',[]).append(dict(job=job,seconds=seconds,fromArrivalOnly=True,
                    wall=round(time.monotonic()-start,2),last=events[-seconds-1:]))
                return
            assert b['need']==seconds and b['assignment']==job,b
            self.pause(.42)
        raise TimeoutError(self.c.latest['message'])


def play(t,case):
    t.wait(lambda s:not s['cover'] and s['title'],'title',75)
    t.pause(.85)
    t.press('继续游戏')
    t.wait(lambda s:s['started'] and not s['cover'] and s['sit'],'bridge',25)
    t.pause(1.15)
    s=t.read()
    assert s['dock']=='haven' and not s['busy'] and not s['outside']
    assert s['data']['credits']==(260 if case=='fresh' else 20)
    doing='实做' if int(t.c.version.removeprefix('crossing'))>=390 else '到岗'
    if case=='legacy':
        t.complete(1,5)
        t.crew()
        snap=t.panel('carried',['同行3程','你接手核舱',doing+'5秒'],True,True)
        assert all(q['rules']==1 for q in snap['receipts'])
        return
    t.crew()
    if case=='fresh':
        t.press('雇佣轮机员')
        s=t.panel('first',['同行0程','派去收报首次·5秒','派去核舱首次·5秒','暂无完成记录'],True,True)
        assert s['employee']==1 and not s['receipts']
        t.work()
        t.press('派去核舱')
        t.press('撤回任务')
        back=t.panel('cancelled',['派去核舱首次·5秒','暂无完成记录'],False,True)
        assert not back['watch'].get('stow') and back['receipts'][-1]['op']==5
        t.press('派去核舱')
        t.press('接手核舱')
        now=t.panel('pilot',['你接手核舱','暂无完成记录'],False,True)
        assert now['watch'][HULL]['countedBy']=='pilot' and not now['watch'].get('stow')
        t.press('派去收报')
        t.press('航行')
        t.complete(1,5)
        t.crew()
        t.panel('record',['你接手核舱','收报1次','核舱0次',doing+'5秒'],True,True)
        return
    n=3 if case=='three' else 2
    secs=4 if case=='three' else 5
    if case!='resume':
        snap=t.panel('paid',['同行%d程'%n,'派去核舱首次·%d秒'%secs,'派去收报首次·%d秒'%secs,'暂无完成记录'],True,True)
        assert not snap['receipts']
        t.press('派去核舱')
        t.press('航行')
        t.complete(2,secs)
        t.crew()
    snap=t.panel('measured',['同行%d程'%n,'核舱1次','收报0次',doing+'%d秒'%secs],True,True)
    issued=snap['receipts'][0]
    assert issued['rules']==2 and issued['shared_legs']==n and issued['seconds']==secs
    assert snap['watch']['paired']==n and snap['credit']==20
    if case in ('same','resume'):
        # Booking another consignment makes the manifest stale, not the radio.
        t.press('委托    2')
        t.press('工程物资')
        if '接取委托' not in enabled(t.read()):
            t.panel('refusal',photo=True)
            raise AssertionError('Engineering goods unavailable in fixture')
        t.press('接取委托')
        assert t.read()['data']['economy']['dispatch']['ticket']['id']
        t.work()
        t.panel('specialty',['派去核舱做过1次·4秒','派去收报首次·5秒'],True)
        t.press('派去核舱')
        t.press('航行')
        t.complete(2,4,2)
        t.crew()
        twice=t.panel('twice',['核舱2次',doing+'4秒',doing+'5秒'],True,True)
        assert twice['watch']['paired']==2
        if doing=='实做':assert '现任'in ''.join(twice['labels'])
    t.press('解约')
    t.press('雇佣轮机员')
    snap=t.panel('second',['同行0程','暂无完成记录','派去收报首次·5秒'],True,True)
    if doing=='实做':assert '前任'in ''.join(snap['labels']) and '现任' not in ''.join(snap['labels'])
    assert snap['employee']==2 and not snap['watch'].get('stow')
    assert '你接手' not in ''.join(snap['labels'])
    t.press('解约')
    t.work()
    t.press('收报')
    snap=t.panel('solo')
    assert snap['watch'][HULL]['called']=='pilot' and snap['credit']==20
    assert snap['receipts'][-1]['op']==1 and not snap['receipts'][-1]['worker']


def trial(n,ticket,case):
    gate(ticket)
    v,stamp=version(n)
    raw=seed(case)
    tag=f'watch{n}-{case}-'+uuid.uuid4().hex[:6]
    print(tag,stamp,flush=True)
    c=Cockpit(v,tag,tag,720,4,timeout=198)
    path=c.user/SLOT
    assert c.user.parent==OUT/'profiles' and not any(c.user.iterdir()) and path.resolve()==path
    path.parent.mkdir(parents=True)
    with path.open('x',encoding='utf8') as out:json.dump(raw,out,separators=(',',':'),ensure_ascii=False)
    gate(ticket)
    with c:
        t=Roster(c,ticket)
        t.report.update(case=case,source=STAMP if case=="resume" else PIN,seed=digest(path))
        assert not c.settings['osInput'] and not c.settings['screenCaptured']
        assert c.settings['programme']==stamp and c.settings['existing']
        play(t,case)
        t.pause(.65)
        t.check()
        t.report['verifiedControls']=True
    gate(ticket)
    result=load(c.target/'end.json')
    print(tag,result,flush=True)
    assert result['exit']==0 and not result['closeTimeout'] and result['ack']==result['requested']>0 and not result['exception']


if __name__=='__main__':
    trial(*sys.argv[1:])
