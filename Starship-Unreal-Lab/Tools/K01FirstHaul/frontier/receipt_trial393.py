"""T0082 | Two scoped pilots, one district, two real unloading mechanisms.
Restore the isolated landing sample. Drop two replies on A's localhost link,
hold only that sample's save lock on the third send. Do not edit any ledger.
"""
import _winapi
import json
import socket
import sqlite3
import sys
import time
import uuid
from contextlib import ExitStack, closing, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from through_trial import CrewClient, Desk, Market, M, SLOT, load, store, OUT
from district_host import running
from room_entry import district_pilot
from private_room import Quiet, Loopback, LocalOnly, service
from watch_trial389 import certified, digest, envelope, version, blake3

SEED='26097b16590cabefc64871744fe75692644e048d7044d14ddcc5e63fd81bb3ec'
DELIVER='/v1/lane/freight/deliver'
ORDER='BR-001'
H='haven'


def gate(ticket):
    path=OUT.parents[1]/'HarborDesk/desk.sqlite3'
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=3)) as db:
        assert db.execute("SELECT 1 FROM dispatch WHERE id=? AND active=1 AND phase='running'",(ticket,)).fetchone()
        assert db.execute("SELECT id FROM tasks WHERE state='W'").fetchall()==[('T0082',)]
    assert not (OUT.parents[1]/'stop-shipping-acceptance').exists()


def landing(slot):
    raw=certified(OUT/'profiles/final269-52215a'/SLOT,SEED)
    d=json.loads(raw['payload'])
    assert d['crew_view']['seated'] and d['flight']['dock']==M and d['lane_order']==ORDER
    assert (d['loaded'],d['stage'],d['serial'],d['credits'],d['paid'])==(2,'rendezvous',1,0,[])
    assert d['flight']['pos']==[4200,-650,-4200]
    if slot=='1':return raw
    assert slot=='2'
    # Same isolated checkpoint on the second pad. No change to cargo, money or serial.
    d['flight']['pos'][2]+=42
    d['flight']['quay_one']=True
    return envelope(raw,d)


def account(path,paid=False):
    raw=load(path)
    assert blake3(raw['payload'].encode()).hexdigest()==raw['blake3']
    d=json.loads(raw['payload'])
    receipt=d.get('receipt') or {}
    rows=[e for e in d['economy'].get('ledger',[]) if e.get('kind')=='contract' and e['id']==ORDER]
    bill=dict(credits=d['credits'],lines=[q['delta'] for q in rows],marks=d['paid'].count(ORDER),
              loaded=d['loaded'],stage=d['stage'],rack=receipt.get('lane_rack'),
              receipt=receipt.get('server_id'),operation=(d.get('lane_pending') or {}).get('operation'))
    if paid:
        assert bill['marks']==1 and bill['lines']==[1540] and bill['credits']==1540,bill
        assert bill['receipt'] and bill['rack']==8 and bill['stage']=='settled' and not bill['operation'],bill
    return bill


def stock(lane):
    with lane.lock:
        sql=lane.db.execute
        orders=sql("SELECT pilot_id,order_id,status FROM freight_orders ORDER BY pilot_id").fetchall()
        cargo=sql("SELECT pilot,job,phase,units,posted,receipt FROM quay_cargo ORDER BY pilot").fetchall()
        receipts=sql("SELECT pilot_id,order_id,receipt_id,reward FROM freight_receipts ORDER BY pilot_id").fetchall()
        made={p:(m,s)for p,m,s in sql("SELECT port,made,spent FROM quay_counters")}
        sent=dict(sql("SELECT port,sent FROM relief_line"))
        qty,due=lane.quay.row(M,'parts')[:2]
        here,pending=lane.quay.row(H,'parts')[:2]
        posted=sum(row[4]for row in cargo)
        assert len(orders)==len(cargo)==2
        assert (qty+made[M][1],due)==(8+posted,16-posted),(qty,due,made,posted)
        assert (here-made[H][0]+sent[H],pending)==(16,0)
        for p,k,r,money in receipts:
            assert money==1540 and k==ORDER and (p,k,'delivered') in orders
            assert len([x for x in cargo if x[:2]==(p,k) and x[3]==8 and x[5]==r])==1
        return dict(stage=sorted(o[2] for o in orders),units=[q[3]for q in cargo],posted=posted,
                    received=qty,reserved=due,consumed=made[M][1],sent=32-here+made[H][0]-sent[H],
                    receipts=sorted(r[2]for r in receipts),payments=[r[3]for r in receipts])


def step(visitor,key,slot):
    p=Market()
    p.g=visitor;p.seq={};p.session={}
    p.connect(key);p.pose(key)
    for a in ('accept','load'):p.ship(key,a)
    p.pose(key,"",(0,0,-30));p.pose(key,"",(0,0,-100),transfer=True)
    dock=p.drop(key,180,120)["clearance"]
    assert dock['berth']==('02' if slot=='1' else '01'),dock
    offset=dock['offsetZ']
    p.drop(key,offset,30)
    assert p.drop(key,offset,0,M)["clearance"]["phase"]=="docked"
    return p


def other_quantity(p,key,offset,bill):
    p.connect(key)
    p.drop(key,offset,0,M)
    assert p.ship(key,'deliver')['receiptId']==bill['receipt']
    bad=p.send(key,'freight/deliver',400,route="mine_supply",order=ORDER,units=4)
    assert bad['error']=='invalid-contract'
    fail=p.ship(key,'deliver','mine_ore',ORDER,409)
    assert fail['error']=='contract-mismatch'
    return ['4U-refused','12U-refused']


@contextmanager
def hub(root,rev):
    with running(root/'authority.db','127.0.0.1',rev,local=True)as(lane,invite),ExitStack()as stack:
        visitors={}
        for slot in ('1','2'):
            v,_,profile=stack.enter_context(district_pilot(root,rev,'ZG2-'+invite[4:],slot))
            visitors[slot]=(v,(profile/'lane-pilot.key').read_text('ascii'))
        assert visitors['1'][1]!=visitors['2'][1]
        yield lane,visitors


def prep(root,rev):
    with hub(root,rev) as (lane,users):
        for slot,(v,key)in users.items():
            landing(slot)
            step(v,key,slot)
        snap=stock(lane)
        assert snap['posted']==len(snap['receipts'])==0 and snap['stage']==['loaded','loaded']
        print("ready",snap,flush=True)
        return snap


def proof(root,rev):
    with hub(root,rev)as(lane,users):
        ids=[]
        for slot,(v,key)in users.items():
            v.before_play()
            p=Market();p.g=v;p.seq={};p.session={}
            d=p.connect(key)
            assert d['phase']=='docked'
            p.drop(key,d['offsetZ'],0,M)
            receipt=p.ship(key,'deliver')
            assert receipt['net']==1540
            ids.append(receipt['receiptId'])
            for _ in range(3):assert p.ship(key,'deliver')==receipt
            other_quantity(p,key,d['offsetZ'],dict(receipt=receipt['receiptId']))
            for n in [4,8,8]:
                p.drop(key,d['offsetZ'],0,M,landed=dict(receipt=receipt['receiptId'],upto=n))
        a=stock(lane)
        assert len(set(ids))==2 and sorted(ids)==a['receipts'] and a['posted']==16
    with hub(root,rev)as(lane,users):
        b=stock(lane)
        assert a['receipts']==b['receipts'] and a['posted']==b['posted'] and b['payments']==[1540]*2
    return dict(after=a,reopen=b,wrongRefused=[4,12],repeat=3)


class Drop(Quiet):
    def reply(self,status,value):
        if status==599:
            self.close_connection=True
            try:self.connection.shutdown(socket.SHUT_RDWR)
            except ConnectionError:pass
            return
        super().reply(status,value)


class Breaks:
    def __init__(self,v,key,lane,path):
        self.delegate=LocalOnly(v,key)
        self.quay,self.quay_paths=self.delegate.quay,self.delegate.quay_paths
        self.path=path
        self.lane=lane
        self.steps=[]
        self.held=None

    def handle(self,path,body,key):
        if path!=DELIVER:return self.delegate.handle(path,body,key)
        assert body['order']==ORDER and body['route']=='mine_supply'
        if len(self.steps)==0:
            self.steps.append(dict(lost='before',id=body['order'],books=stock(self.lane),local=account(self.path)))
            return 599,{}
        code,reply=self.delegate.handle(path,body,key)
        if code!=200:return code,reply
        if len(self.steps)==1:
            self.steps.append(dict(lost='after',id=body['order'],receipt=reply['receiptId'],
                                   books=stock(self.lane),local=account(self.path)))
            return 599,{}
        if not self.held:
            assert self.path.resolve()==self.path and self.path.is_relative_to(OUT/'profiles')
            self.held=_winapi.CreateFile(str(self.path)+'.lock',0xc0000000,0,0,4,0x80,0)
        self.steps.append(dict(lost='save',id=body['order'],receipt=reply['receiptId']))
        return code,reply

    def free(self):
        if self.held:_winapi.CloseHandle(self.held);self.held=None


class Helm(Desk):
    def __init__(self,c,ticket):
        super().__init__(c)
        self.ticket=ticket
        self.next=0

    def check(self):
        if time.monotonic()>=self.next:
            gate(self.ticket)
            self.next=time.monotonic()+.45
        self.c.check()

    def pause(self,n):
        until=time.monotonic()+n
        while time.monotonic()<until:
            self.check()
            time.sleep(max(0,min(.2,until-time.monotonic())))

    def wait(self,pred,reason,seconds=8):
        until=time.monotonic()+seconds
        while time.monotonic()<until:
            self.check()
            if pred(self.c.latest):return self.c.latest
            time.sleep(.025)
        self.photo('stop')
        raise TimeoutError(reason,self.c.latest.get('stage'),self.c.latest.get('message'))

    def capture(self,label):
        state=self.c.action('state')
        snap={s:state.get(s)for s in ['credits','stage','dock','message','slot','pending','busy','carrying','cartVisible']}
        print(label,snap,flush=True)
        self.photo(label)
        return snap

    def enter(self):
        self.wait(lambda f:not f["cover"] and f["title"],"entry",68)
        self.pause(.85)
        self.press("继续游戏")
        self.wait(lambda f:f["started"] and not f["cover"] and f["sit"],"helm",28)
        self.pause(1.25)
        assert self.c.latest['dock']==(H if self.c.target.name.endswith('book') else M)
        print('entered',self.c.target.name,self.c.latest['stage'],self.c.latest['slot'],flush=True)

    def finish(self,label):
        self.wait(lambda f:f['stage']=='settled' and f['credits']==1540,'payment',29)
        self.wait(lambda f:f['busy'] and f['carrying'],'hand-off',55)
        moving=self.capture(label+'-paid')
        self.wait(lambda f:not f['busy'] and not f['pending'] and not any(f['slot']),'unloaded',105)
        self.wait(lambda f:not f['cartVisible'] and (json.loads(load(self.c.user/SLOT)['payload']).get('receipt') or {}).get('lane_rack')==8,'posted',16)
        self.pause(.75)
        return dict(moving=moving,empty=self.capture(label+'-clear'),paid=account(self.c.user/SLOT,True))


@contextmanager
def launch(ver,ticket,run,lane,v,key,slot,phase):
    gate(ticket)
    profile=run+slot
    with ExitStack() as cleanup:
        v.before_play()
        saved=OUT/'profiles'/profile/SLOT
        loop=cleanup.enter_context(Loopback(('127.0.0.1',0),Drop))
        if phase in ('first','book') and slot=='1':
            loop.lane=(YieldDisk if phase=='book' else Breaks)(v,key,lane,saved)
            cleanup.callback(loop.lane.free)
        else:
            loop.lane=LocalOnly(v,key)
        port=cleanup.enter_context(service(loop))
        c=CrewClient(ver,profile+phase,profile,720,3,timeout=376,joint_port=port)
        assert saved==c.user/SLOT and saved.resolve()==saved
        if phase in ('first','book'):
            assert not any(c.user.iterdir())
            saved.parent.mkdir(parents=True)
            store(saved,landing(slot) if phase=='first' else certified(OUT/'profiles/co205-d6d3f8a'/SLOT,
                  '5f642e75c86c5460770cefd40904b4e419dd71d94b08dd023cdf15cff67df313'))
        else:assert saved.is_file()
        file=c.user/'lane-pilot.key'
        assert not file.exists() and file.resolve()==file
        with file.open('x',encoding='ascii')as f:f.write(key)
        cleanup.callback(file.unlink,missing_ok=True)
        gate(ticket)
        with c:
            t=Helm(c,ticket)
            t.enter()
            yield t,loop.lane
            c.deferred.clear()
        gate(ticket)
        end=load(c.target/'end.json')
        assert not end['closeTimeout'] and not end['exception'] and end['exit']==0
        print('closed',c.target.name,end['closeSeconds'],flush=True)


def render(root,rev,ver,ticket,run):
    data={}
    with hub(root,rev)as(lane,users):
        with launch(ver,ticket,run,lane,*users['2'],'2','first') as (b,_):
            with launch(ver,ticket,run,lane,*users['1'],'1','first') as (a,fault):
                for t in a,b:
                    assert sum(t.c.latest['slot'])==8 and t.c.latest['credits']==0
                a.press('交付并卸货')
                a.wait(lambda f:len(fault.steps)>=3 and '回单待保存' in f['message'],'lost answer',34)
                data['a_blocked']=a.capture('first-pending')
                steps=data['cuts']=fault.steps
                assert [s['lost'] for s in steps]==['before','after','save']
                assert all(s['id']==ORDER for s in steps)
                assert steps[1]['receipt']==steps[2]['receipt']
                assert not steps[0]['books']['receipts'] and steps[1]['books']['receipts']==[steps[2]['receipt']]
                assert all(s['local']['operation']=='deliver' and not s['local']['credits'] for s in steps[:2])
                assert sum(a.c.latest['slot'])==8 and not a.c.latest['credits']
                assert stock(lane)['posted']==0
                b.press('交付并卸货')
                b.wait(lambda f:f['busy'] and f['credits']==1540,'second unaffected',19)
                data['parallel']=stock(lane)
                assert len(data['parallel']['receipts'])==2
                data['b']=b.finish('normal')
                a.wait(lambda f:not f['credits'] and sum(f['slot'])==8,'first still unpaid',8)
            data['a_disk']=account(a.c.user/SLOT)
            assert data['a_disk']['operation']=='deliver' and data['a_disk']['credits']==0
            data['before_restart']=stock(lane)
            assert data['before_restart']['posted']==8 and data['before_restart']['reserved']==8
    with hub(root,rev)as(lane,users):
        assert stock(lane)['receipts']==data['before_restart']['receipts']
        with launch(ver,ticket,run,lane,*users['1'],'1','retry')as(a,_):
            data['a']=a.finish('retry')
            assert data['a']['paid']['receipt']==steps[2]['receipt']
            data['after']=stock(lane)
            assert data['after']['posted']==16 and data['after']['reserved']==0
    with hub(root,rev)as(lane,users):
        ids=[]
        for slot in ('1','2'):
            with launch(ver,ticket,run,lane,*users[slot],slot,'verify')as(t,_):
                t.pause(1)
                s=t.c.latest
                assert not any(s['slot']) and s['credits']==1540 and s['stage']=='settled'
                assert not s['busy'] and not s['pending'] and not s['cartVisible']
                ids.append(account(t.c.user/SLOT,True)['receipt'])
            v,key=users[slot]
            p=Market();p.g=v;p.seq={};p.session={}
            other_quantity(p,key,0 if slot=='1' else 42,dict(receipt=ids[-1]))
            for _ in range(3):assert p.ship(key,'deliver')['receiptId']==ids[-1]
            assert account(t.c.user/SLOT,True)['receipt']==ids[-1]
        data['reopen']=stock(lane)
        assert len(set(ids))==2 and sorted(ids)==data['reopen']['receipts']==data['before_restart']['receipts']
        assert data['reopen']['posted']==16 and data['reopen']['payments']==[1540,1540]
        data.update(wrongRefused=[4,12],repeat=3)
    return data



class YieldDisk(Breaks):
    """The gateway already has a good receipt. Deny only that slot's next disk commit."""
    def handle(self,path,body,key):
        status,value=self.delegate.handle(path,body,key)
        if path not in ('/v1/lane/freight/accept','/v1/lane/freight/load')or status!=200:
            return status,value
        assert body['order']==ORDER and value['units']==8
        if not self.held:
            assert self.path.resolve()==self.path and self.path.is_relative_to(OUT/'profiles')
            self.held=_winapi.CreateFile(str(self.path)+'.lock',0xc0000000,0,0,4,0x80,0)
        self.steps.append(value['operation'])
        return status,value


def labels(t):
    s=t.c.action('state')
    words=s.get('words',[])+[x['text'] for x in s['menu']]
    return [x for x in words if any(k in x for k in ('回单','未生效','重试','回执'))]


def books_test(root,rev,ver,ticket,run):
    checks={}
    with hub(root,rev)as(lane,users),launch(ver,ticket,run,lane,*users['1'],'1','book')as(t,fault):
        t.press('靠港')
        t.press('委托    2')
        t.click('石脊矿场备件补给')
        for path,btn,phase in [('accept','接取委托','registered'),('load','一键装货','loaded')]:
            t.press(btn)
            t.wait(lambda f:fault.held and '回单待保存' in f['message'],'held '+path,16)
            t.pause(2.35)
            facts=checks[path]=t.capture('blocked-'+path)
            facts['words']=labels(t)
            assert not any('未生效'in s for s in facts['words']),facts
            with lane.lock:
                assert lane.db.execute("SELECT order_id,status FROM freight_orders").fetchall()==[(ORDER,phase)]
                assert not lane.db.execute("SELECT count(*) FROM freight_receipts").fetchone()[0]
            assert account(fault.path)['operation']==path
            fault.free()
            # Wait for the renderer to publish the committed state. Opening a file mid
            # replacement can race the Windows backup move and can itself block a write.
            if path=='accept':t.wait(lambda f:f['stage']=='loading','accept',13)
            else:t.wait(lambda f:f['busy'],'loading started',16)
            assert not account(fault.path)['operation']
        t.wait(lambda f:not f['busy'] and sum(f['slot'])==8,'loaded',112)
        checks['complete']=t.capture('loaded')
        assert fault.steps==['accept','load'] and t.c.latest['credits']==0
        assert account(t.c.user/SLOT)['stage'] not in ('available','loading')
        with lane.lock:
            assert lane.db.execute("SELECT units,phase,posted FROM quay_cargo").fetchall()==[(8,'aboard',0)]
        checks['network']=fault.steps
        print('book',checks['network'],flush=True)
    return dict(probe=checks)


def release_lock(root,rev,ver,ticket,run):
    data={}
    with hub(root,rev)as(lane,users),launch(ver,ticket,run,lane,*users['1'],'1','first')as(a,fault):
        a.press('交付并卸货')
        a.wait(lambda f:len(fault.steps)>=3 and '回单待保存' in f['message'],'lost answer',34)
        a.pause(1)
        data['a_blocked']=a.capture('first-pending')
        data['words']=labels(a)
        print('visible',data['words'],flush=True)
        assert not any('未生效' in s for s in data['words'])
        a.pause(3)
        data['live']=labels(a)
        assert [s['lost'] for s in fault.steps]==['before','after','save']
        assert len(set(s['id']for s in fault.steps))==1
        assert fault.steps[1]['receipt']==fault.steps[2]['receipt']
        assert stock(lane)['posted']==0 and not a.c.latest['credits'] and sum(a.c.latest['slot'])==8
        assert account(a.c.user/SLOT)['operation']=='deliver'
        fault.free()
        data['a']=a.finish('resume')
        data['cuts']=fault.steps
        assert len(fault.steps)==3 and data['a']['paid']['receipt']==fault.steps[2]['receipt']
        data['after']=stock(lane)
        assert data['after']['posted']==8 and data['after']['reserved']==8
    with hub(root,rev)as(lane,users):
        data['reopen']=stock(lane)
        assert data['after']['receipts']==data['reopen']['receipts'] and data['reopen']['payments']==[1540]
    return data

def main(n,ticket,mode):
    gate(ticket)
    ver,source=version(n)
    assert mode in ('protocol','render','journal','book')
    run='cargo'+n+'-'+uuid.uuid4().hex[:6]
    rev='test-'+ver
    print(run,mode,source,flush=True)
    with TemporaryDirectory(dir=OUT,prefix='dock-receipt-')as home:
        root=Path(home).resolve()
        ready={} if mode=='book' else prep(root,rev)
        gate(ticket)
        result=proof(root,rev) if mode=='protocol' else {
            'book':books_test,'render':render,'journal':release_lock}[mode](root,rev,ver,ticket,run)
        gate(ticket)
        suite=OUT/'tests'/run
        suite.mkdir(exist_ok=True)
        store(suite/'checked.json',dict(source=source,seed=SEED,mode=mode,ready=ready,**result))
        print('verified',run,result.get('reopen'),flush=True)


if __name__=='__main__':main(*sys.argv[1:])
