"""T0069. Verify contact sheets using ordinary Slate controls and isolated replay saves."""
import sys,sqlite3,uuid,json
from contextlib import closing
from watch_trial389 import version,digest,Cockpit,OUT,SLOT,enabled,flat
from rig import now,put,read_u
from pathlib import Path
from dock_trial305 import Trial,blake3,load
import time
from bay_trial306 import board
from origin_play350 import checkend

def authorized(ticket):
    if not __debug__:raise RuntimeError('Verification requires assertions')
    with closing(sqlite3.connect((OUT.parents[1]/'HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=2)) as db:
        assert db.execute("select 1 from dispatch where id=? and active=1 and phase='running'",(ticket,)).fetchone()
        assert db.execute("select id from tasks where state='W'").fetchall()==[('T0069',)]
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


WORK=OUT/'tests'/'keepers446-t0069'
CASES='ee7f71cdff0b6d8b8d96b428e34545928b9a8b9c826facfb181b1540880bdc38'


def seed(c,mode):
    sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'Server'))
    from room_entry import initial_renderer
    path=WORK/'cases.json'
    assert digest(path)==CASES
    row=load(path)[mode]
    d=row['start']
    assert d['state_schema'] in (27,32) and d['stage']=='available' and d['order_key']=='relief'
    assert d['flight']['dock'] in ('meadow','mine_surface')
    body=json.dumps(d,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    assert not any(c.user.iterdir()) and initial_renderer(c.user)
    target=c.user/SLOT
    assert target.resolve()==target and target.is_relative_to(c.user)
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('x',encoding='utf8') as f:
        json.dump(dict(engine='unreal',version=d['state_schema']+9,payload=body,blake3=blake3(body.encode()).hexdigest()),f,ensure_ascii=False)
    return row,digest(target)


class Test(Trial):
    def pause(self,seconds):
        end=now()+seconds
        while now()<end:
            self.c.check()
            time.sleep(min(.08,max(0,end-now())))

    def step(self,name,need=(),photo=False):
        self.pause(.36)
        s=self.pull()
        assert s['sit'] and not s['move'] and s['dock']==self.origin
        e=s['data']['economy']
        assert s['credits']==self.balance
        assert e['ledger']==self.ledger
        self.c.deferred['keeper.json']['steps'][name]=dict(words=s['words'],buttons=enabled(s),
            balance=s['credits'],port=self.origin,rows=len(e['ledger']))
        shown=flat(s)
        print(name,self.origin,shown[:186],flush=True)
        if photo:self.photo(name)
        for token in need:assert token in shown,(name,token,shown)
        return s

    def tap(self,label,seconds=10):
        try:self.until(lambda s:any(b.startswith(label)for b in enabled(s)),seconds)
        except TimeoutError as e:raise AssertionError((label,flat(self.pull()))) from e
        return self.hit(label,.35)

    def operate(self,n,mode,row):
        d=row['start']
        self.balance=d['credits']
        self.origin=d['flight']['dock']
        self.ledger=d['economy']['ledger']
        board(self.c,self)
        self.tap('委托')
        farm=self.origin=='meadow'
        name,other=('林禾','范宁') if farm else ('范宁','林禾')
        tabs=self.step('choices',('本港委托','异地机会'))
        if n=='445':
            assert name not in enabled(tabs)
            self.photo('old')
            return
        assert other not in enabled(tabs)
        self.tap(name)
        need=['查看本港委托',name]
        slip=row['sheet']['nursery' if farm else 'pit']
        if slip['row']:
            need+=['流水'+str(slip['row']),str(slip['units'])+'U','首批收成回运' if mode=='harvest' else '最近交接']
        if slip['known']:
            if farm:need+=['采收单','现可采收'+str(row['sheet']['cut'])+'U']
            else:need+=['常规开采','按现货可采'+str(row['sheet']['mine'])+'U']
            if slip['madeup']:need+=['已补齐','流水'+str(slip['madeup'])]
        elif slip['parts']:
            need+=['缺交','工程配件'+str(slip['parts'])+'U']
        else:need+=['还没有你的交接记录']
        face=self.step('sheet',need,True)
        if not slip['known']:
            assert '按现货可采' not in flat(face) and '现可采收' not in flat(face)
        self.tap('查看本港委托')
        again=self.step('leave',(name,'本港委托'))
        assert enabled(again)==enabled(tabs) and '查看本港委托' not in flat(again)
        self.tap(name)
        assert flat(self.step('same',need))==flat(face)
        self.tap('异地机会')
        away=self.step('away',('接单港',))
        assert '查看本港委托' not in flat(away)


def trial(n,ticket,mode):
    authorized(ticket)
    assert n in ('445','446') and mode in ('aid','crop','harvest','plain','delay5','delay6','wrong','short','revisit')
    v,source=version(n)
    tag='keeper'+n+'-'+mode.lower().replace('_','-')+'-'+uuid.uuid4().hex[:6]
    assert not (OUT/'profiles'/tag).exists()
    print(tag,flush=True)
    c=Run(v,tag,tag,1080 if mode=='revisit' else 720,3,timeout=210)
    c.ticket=ticket
    assert c.user.parent==OUT/'profiles' and c.user.resolve()==c.user
    row,pin=seed(c,mode)
    c.deferred['keeper.json']=dict(mode=mode,source=source,profile=pin,cases=CASES,steps={})
    authorized(ticket)
    with c:
        assert c.settings['existing'] and not c.settings['osInput'] and not c.settings['screenCaptured']
        assert c.settings['programme']==source
        t=Test(c)
        try:
            t.operate(n,mode,row)
            c.drain()
        except Exception:
            authorized(ticket)
            t.photo('failure')
            raise
        finally:
            for k in list(c.deferred):
                if k.startswith('state-') or k=='options.json':del c.deferred[k]
    authorized(ticket)
    checkend(c)
    print('recorded',tag,flush=True)


if __name__=='__main__':trial(*sys.argv[1:])
