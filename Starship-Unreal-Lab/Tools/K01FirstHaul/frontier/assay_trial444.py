"""T0049. Read a dated ore bid, price it and reconcile delivery through real Slate. Matched Shipping and observer."""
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
        assert db.execute("select id from tasks where state='W'").fetchall()==[('T0049',)]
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


WORK=OUT/'tests'/'bore444-t0049'
CASES='dc54609c3a0ea9f9826a4cc78f3353b03a72e6dab2e86b44e2f2cd2c44aab682'


def seed(c,mode):
    sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'Server'))
    from room_entry import initial_renderer
    path=WORK/'cases.json'
    assert digest(path)==CASES
    row=load(path)[mode]
    d=row['start']
    assert d['state_schema']==27 and d['stage']=='available' and d['order_key']=='relief'
    assert d['flight']['dock'] =='belt_mine'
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
        self.pause(.33)
        s=self.pull()
        d=s['data']
        e=d['economy']
        assert s['sit'] and not s['move'] and s['dock']=='belt_mine'
        assert s['credits']==5050+sum(q['delta'] for q in e['ledger'])
        self.c.deferred['ore.json']['steps'][label]=dict(words=s['words'],buttons=enabled(s),balance=s['credits'],
             lot=e.get('assay'),tray=e.get('survey_tray'),market=e.get('district',{}).get('shift'),ledger=e['ledger'],busy=s['busy'])
        print(label,s['credits'],flat(s)[-133:],flush=True)
        if photo:self.photo(label)
        return s

    def tap(self,text,seconds=40):
        self.wait(lambda s:any(x.startswith(text) for x in enabled(s)),text,seconds)
        return self.hit(text,.33)

    def operate(self,n,mode,row):
        v,site,_,buyer,qty,grade,pay,refine=row['meta']
        name=('A07','B03','C00','E04')[site]
        board(self.c,self)
        self.tap('勘探采掘')
        self.tap(name)
        offer=self.step('notice',True)
        assert '取芯' in flat(offer) and '04' in flat(offer)
        if n=='443':
            assert '短线表示够量' not in flat(offer)
            return
        assert '短线表示够量' in flat(offer) and '加价' in flat(offer) and str(pay) in flat(offer)
        assert '%dU起'%qty in flat(offer) and '%d%%'%(grade//100) in flat(offer)
        self.tap('取芯')
        self.tap('分析样芯')
        core=self.step('core',True)
        lot=lambda s:s['data']['economy']['assay']
        assert lot(core)['line']==4 and lot(core)['rock']==site and lot(core)['face']==v
        assert '砾环净得' in flat(core) and '达标' in flat(core)
        self.tap('精选')
        half=self.step('half',mode=='port')
        assert lot(half)==lot(core) and '还差' in flat(half)
        self.tap('整批')
        same=self.step('restored')
        assert lot(same)==lot(core) and core['credits']==same['credits'] and '达标' in flat(same)
        if mode=='port':
            assert '启明港净得' in flat(same) and '秒内开工' in flat(same)
            return
        if mode=='expire':
            assert '843CR' in flat(same) and '1022CR' in flat(same)
            # Passive view telemetry carries the last requested widget text. Pull
            # fresh Slate values while the player waits without clicking.
            self.until(lambda s:'达标' not in flat(s) and '砾环净得' in flat(s) and '633CR' in flat(s),84)
            end=self.step('expired',True)
            assert lot(end)==lot(core) and core['credits']==end['credits'] and '达标' not in flat(end)
            assert '633CR' in flat(end) and '812CR' in flat(end) and '1022CR' not in flat(end)
            return
        self.tap('租机自采')
        cut=self.step('cut')
        self.tap('装入货舱',56)
        moved=self.step('loaded')
        assert lot(moved)['units']==qty and cut['credits']==moved['credits']
        self.wait(lambda s:not s['busy'],'cart',82)
        ready=self.step('ready',True)
        if refine:
            self.tap('委托精炼')
            self.tap('复核并封箱')
            ready=self.step('packed',True)
        assert lot(ready)['phase']==(7 if refine else 5)
        assert '此价还有' in flat(ready)
        self.tap('本港交售')
        sold=self.step('sale')
        due=lot(sold)['due']
        assert due==qty and sold['credits']>ready['credits']
        self.wait(lambda s:not s['busy'],'warehouse',80)
        done=self.step('received')
        assert not lot(done)['due'] and sold['credits']==done['credits'] and lot(done)['rules']==2
        sales=[s for s in done['data']['economy']['ledger'] if s.get('kind')=='assay_work' and s.get('op')==10]
        value=983 if refine else 1022
        assert len(sales)==1 and sales[0]['rules']==2 and sales[0]['delta']==value
        assert done['credits']==5050+value-lot(ready)['cost']


def trial(n,ticket,mode):
    authorized(ticket)
    assert n in ('443','444') and mode in ('local','port','mill','expire')
    v,source=version(n)
    tag='bore'+n+'-'+mode.replace('_','-')+'-'+uuid.uuid4().hex[:6]
    assert not (OUT/'profiles'/tag).exists()
    print(tag,flush=True)
    c=Run(v,tag,tag,1080 if mode=='port' else 720,3,timeout=210)
    c.ticket=ticket
    assert c.user.parent==OUT/'profiles' and c.user.resolve()==c.user
    row,pin=seed(c,mode)
    c.deferred['ore.json']=dict(mode=mode,source=source,profile=pin,cases=CASES,steps={})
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
