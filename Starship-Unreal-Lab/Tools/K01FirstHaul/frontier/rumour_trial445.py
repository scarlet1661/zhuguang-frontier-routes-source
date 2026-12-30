"""T0068. Inspect both bore readings using ordinary Slate controls and isolated replay saves."""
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
        assert db.execute("select id from tasks where state='W'").fetchall()==[('T0068',)]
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


WORK=OUT/'tests'/'rumour445-t0068'
CASES='a3ac2ce963a9fc791ecc40fe2ab82cce68e818fc600405c7a6031a3c8660530a'


def seed(c,mode):
    sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'Server'))
    from room_entry import initial_renderer
    path=WORK/'cases.json'
    assert digest(path)==CASES
    row=load(path)[mode]
    d=row['start']
    assert d['state_schema'] in (30,33) and d['stage']=='available' and d['order_key']=='relief'
    assert d['flight']['dock'] in ('belt_mine','outer_hub','mine_surface')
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
        events=[r for r in e['ledger'] if r.get('kind')=='field_action']
        assert events[:len(self.actions)]==self.actions
        additions=[r['op'] for r in events[len(self.actions):]]
        assert not additions or (self.allow_slide and additions in ([2],[2,3]))
        self.c.deferred['echo.json']['steps'][name]=dict(words=s['words'],buttons=enabled(s),
              balance=s['credits'],box=e.get('strata'),operations=additions,port=self.origin)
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
        self.actions=[a for a in d['economy']['ledger'] if a['kind']=='field_action']
        self.allow_slide=mode=='sameRaw'
        board(self.c,self)
        self.tap('科研档案')
        if mode=='unknown':
            self.step('entry',('查看岩体',),n=='445')
            self.tap('砾环短讯' if n=='445' else '旧图')
            empty=self.step('blank',('B03','E04','北辰公报尚无结论'),True)
            if n=='445':
                assert flat(empty).count('未知')>=3 and '回波相差' not in flat(empty)
                self.tap('地质组')
                self.tap('查看岩体')
                self.tap('A07')
                self.step('ignore',('取芯','钻位'))
            return
        if mode in ('first0','first1','next'):
            code='B03' if mode=='first1' else 'E04'
            self.tap('样品')
            self.tap('另一道白线')
            half=self.step('pair',('回波对照未知',code+'未知','北辰公报尚无结论'),True)
            assert '回波一致' not in flat(half) and '回波相差' not in flat(half)
            assert '回波66/100' in flat(half) if mode=='next' else '回波71/100' in flat(half)
            if mode=='next':assert '船上留档性状有别' in flat(half)
            caption=[t for t in enabled(half)if t.startswith('查看') and t.endswith(code)]
            assert len(caption)==1,enabled(half)
            self.tap(caption[0])
            self.step('spot',('取芯','钻位','白线'+('E04' if mode=='first1' else 'B03')+'回波'+('66' if mode=='next' else '71')),True)
            self.tap('白线')
            self.step('return',('回波对照未知',code+'未知'))
            return
        if mode=='sameRaw' and n=='445':
            self.tap('样品')
            self.tap('对照两道白线')
            pre=self.step('unread',('回波一致','本批性状待测','北辰公报尚无结论'),True)
            assert not pre['data']['economy']['strata']['result']
            self.tap('样品匣')
            self.tap('读片')
            self.tap('取报告',23)
            post=self.step('slide',('差异显著',))
            assert post['data']['economy']['strata']['result']==2
            self.tap('对照两道白线')
        else:
            self.tap('旧图')
        sold=mode in ('private','public')
        need=['B03','E04',('船上留档' if sold else '未交报告')+'性状有别',
              '北辰公报'+('性状有别' if mode=='public' else '尚无结论')]
        if n=='445':
            need+=['回波90/100','回波78/100','回波相差12点'] if mode=='different' else ['回波71/100','回波一致']
        end=self.step('chart',need,True)
        if n=='445':
            assert ('上次取芯' if sold else '本次取芯') in flat(end)
            assert flat(end).index('B03')<flat(end).index('E04')


def trial(n,ticket,mode):
    authorized(ticket)
    assert n in ('444','445') and mode in ('unknown','sameRaw','different','first0','first1','public','private','next')
    assert n=='445' or mode=='unknown'
    v,source=version(n)
    tag='echo'+n+'-'+mode.lower().replace('_','-')+'-'+uuid.uuid4().hex[:6]
    assert not (OUT/'profiles'/tag).exists()
    print(tag,flush=True)
    c=Run(v,tag,tag,1080 if mode=='next' else 720,3,timeout=210)
    c.ticket=ticket
    assert c.user.parent==OUT/'profiles' and c.user.resolve()==c.user
    row,pin=seed(c,mode)
    c.deferred['echo.json']=dict(mode=mode,source=source,profile=pin,cases=CASES,steps={})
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
