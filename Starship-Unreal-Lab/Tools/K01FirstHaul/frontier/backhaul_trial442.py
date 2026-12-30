"""T0063. Replay sealed private port arrivals through real Slate. Matched Shipping and observer."""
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
        assert db.execute("select id from tasks where state='W'").fetchall()==[('T0063',)]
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


WORK=OUT/'tests'/'enterprise442-t0063'
CASES='e244b080e969a10c7e7c563e47c8395d8fe79ead4b55dbfd076af96a72e5accf'


def seed(c,mode):
    sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'Server'))
    from room_entry import initial_renderer
    path=WORK/'cases.json'
    assert digest(path)==CASES
    row=load(path)[mode]
    d=row['start']
    assert d['state_schema']==27 and d['stage']=='available' and d['order_key']=='relief'
    assert d['flight']['dock'] in ('mine_surface','agri_surface','relay')
    body=json.dumps(d,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    assert not any(c.user.iterdir()) and initial_renderer(c.user)
    target=c.user/SLOT
    assert target.resolve()==target and target.is_relative_to(c.user)
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('x',encoding='utf8') as f:
        json.dump(dict(engine='unreal',version=36,payload=body,blake3=blake3(body.encode()).hexdigest()),f,ensure_ascii=False)
    return row,digest(target)


class Test(Trial):
    def pause(self,seconds):
        end=now()+seconds
        while now()<end:
            self.c.check()
            time.sleep(min(.08,max(0,end-now())))

    def step(self,label,photo=False):
        self.pause(.39)
        c=self.c
        s=c.action('state','model')
        d=s['data']
        e=d['economy']
        assert s['sit'] and not s['move'] and s['dock']==self.port
        step=dict(words=s['words'],buttons=enabled(s),balance=s['credits'],slot=s['slot'],
                  order=d.get('order_key'),shift=e['district']['shift'],stage=d['stage'],
                  count=len(e['ledger']),busy=s['busy'],recent=e['ledger'][-1:])
        c.deferred['route.json']['steps'][label]=step
        print(label,step['balance'],step['stage'],step['shift'],flat(s)[-139:],flush=True)
        if photo:self.photo(label)
        return s

    def operate(self,n,mode,row):
        d=row['start']
        opt=row['option']
        self.port=d['flight']['dock']
        board(self.c,self)
        self.press('委托    2')
        base=self.step('order',True)
        def same(s):
            assert s['data']['stage']=='available' and s['credits']==d['credits']
            assert s['data']['economy']['ledger']==base['data']['economy']['ledger']
            assert s['slot']==base['slot'] and s['data']['order_key']==d['order_key']
        same(base)
        assert '接取委托' in enabled(base)
        if n=='441' or not opt['show']:
            assert '查看买价' not in enabled(base)
            return
        name='食品' if opt['g']=='food' else '矿料'
        assert '查看买价' in enabled(base)
        assert ('顺带%s%dU'%(name,opt['q'])) in flat(base)
        assert '预估差价' in flat(base) and '启明港' in flat(base)
        self.hit('查看买价')
        quote=self.step('quote',True)
        same(quote)
        assert '确认买入' in enabled(quote) and '再接边境补给' in flat(quote)
        assert format(opt['cost'],',') in flat(quote) and name in flat(quote)
        if n=='443':assert ('余舱%dU·再接边境补给'%(24-opt['q'])) in flat(quote)
        if mode!='0mine_surface':
            self.hit('取消报价')
            cancel=self.step('cancel')
            same(cancel)
            if '返回委托' in enabled(cancel):self.hit('返回委托')
            previous=self.step('previous')
            same(previous)
            assert '接取委托' in enabled(previous) and '查看买价' in enabled(previous)
            return
        self.hit('确认买入')
        paid=self.step('buy')
        assert paid['busy'] and paid['credits']==d['credits']-opt['cost']
        self.until(lambda s:not s['busy'],116)
        loaded=self.step('loaded')
        assert loaded['credits']==paid['credits'] and sum(loaded['slot'])==opt['q']
        assert '返回委托' in enabled(loaded)
        self.hit('返回委托')
        returned=self.step('back',True)
        assert '查看买价' not in enabled(returned) and '接取委托' in enabled(returned)
        self.hit('接取委托')
        signed=self.step('signed')
        assert signed['credits']==paid['credits'] and signed['data']['order_key']=='relief'
        assert signed['data']['stage']!='available' and '接取委托' not in enabled(signed)


def trial(n,ticket,mode):
    authorized(ticket)
    assert n in ('441','442','443') and mode in ('0mine_surface','9agri_surface','0relay','51mine_surface','9mine_surface')
    v,source=version(n)
    tag='haul'+n+'-'+mode.replace('_','-')+'-'+uuid.uuid4().hex[:6]
    assert not (OUT/'profiles'/tag).exists()
    print(tag,flush=True)
    c=Run(v,tag,tag,1080 if mode=='9agri_surface' else 720,3,timeout=210)
    c.ticket=ticket
    assert c.user.parent==OUT/'profiles' and c.user.resolve()==c.user
    row,pin=seed(c,mode)
    c.deferred['route.json']=dict(mode=mode,source=source,profile=pin,cases=CASES,steps={})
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
