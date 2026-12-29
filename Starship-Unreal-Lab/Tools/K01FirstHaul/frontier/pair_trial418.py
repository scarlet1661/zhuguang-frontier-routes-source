"""T0086. Normal berth controls on three historical isolated saves. No OS input."""
import json,sqlite3,sys,uuid,hashlib,re
from contextlib import closing
from bay_trial306 import Dealer,Cockpit,OUT,SLOT,load,certified
from origin_play350 import checkend
from mixed_check import envelope
from isolate import store
from rig import now

def authorized(ticket):
    if not __debug__:raise RuntimeError('Verification requires assertions')
    with closing(sqlite3.connect((OUT.parents[1]/'HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=2)) as db:
        assert db.execute("select 1 from dispatch where id=? and active=1 and phase='running'",(ticket,)).fetchone()
        assert db.execute("select id from tasks where state='W'").fetchall()==[('T0086',)]
    assert not (OUT.parents[1]/'stop-shipping-acceptance').exists()

class Run(Cockpit):
    def check(self):
        if now()>=getattr(self,'gate_at',0):
            try:authorized(self.ticket)
            except BaseException:
                if self.p is not None and self.p.poll() is None:self.owned.stop()
                raise
            self.gate_at=now()+.6
        super().check()


RED='legacy-kestrel-0001'
OWL='commissioned-1'
def source(mode):
    if mode=='old':
        origin=certified(OUT/'profiles/mixed227-048b0ba'/SLOT,
            '7176e244ca0d64c06f059b92d81dce1c0e892e056b3b3266b41bff47ae39cba9')
        d=json.loads(origin['payload'])
        d['crew_view']=json.loads(certified(OUT/'tests/roster189-3264e8/stopped.json',
            'cc5c9be00f3f7558a41007257b8ba448df2bdfcf4a151e1ed8a542dbf97f3ca0')['payload'])['crew_view']
        return envelope(origin,d)
    if mode=='new':
        return certified(OUT/'tests/agency196-a7386f/released.json',
            'a705bcffb8da1306ed8bcbfcb0d682193e49e3f808a42bf7d8af5434d51579fe')
    if mode=='fit':
        return certified(OUT/'profiles/refit314-76e843'/SLOT,
            '3c7b7764640d12b0d43fa3085c5a4d80afa5f481ff8475247c1d35acb0b2872d')
    assert mode=='full'
    return certified(OUT/'profiles/choice217-114e36'/(str(SLOT)+'.bak'),
        '2efd669a830844957ab76b48a3fe0693e70bd77a499bdeb251577fd63dfd3aa7')

def assets(d):
    e=d['economy']
    return {'credits':d['credits'],'fleet':e.get('fleet',{}),'drive':d.get('ship_drive'),
        'inventory':[e.get(k) for k in ('hold','repair_kits','pump_cores','rigs')],
        'entries':len(e['ledger']),'log':hashlib.sha256(json.dumps(e['ledger'],sort_keys=True).encode()).hexdigest(),
        'order':d['order_key'],'stage':d['stage']}
def active(d):
    return d['economy'].get('fleet',{}).get('active',RED)
def words(s):
    return re.sub(r'\s+','',''.join(s.get('words',[])))
def run(n,ticket,mode):
    authorized(ticket)
    version='crossing'+n
    name='pair'+mode+n+'-'+uuid.uuid4().hex[:6]
    raw=source(mode)
    print(name,flush=True)
    client=Run(version,name,name,720 if mode in ('new','fit') else 1080,4,timeout=205)
    client.ticket=ticket
    dest=client.user/SLOT
    assert not any(client.user.iterdir()) and not dest.exists() and dest.resolve()==dest
    dest.parent.mkdir(parents=True)
    store(dest,raw)
    with client as c:
        t=Dealer(c)
        marks={}
        c.deferred['pair.json']=marks
        def snap(tag,*expected,photo=False):
            t.pause(.4)
            s=c.action('state')
            menu=[b['text']+('' if b['on'] else '×') for b in s['menu']]
            msg=words(s)
            marks[tag]=dict(assets(s['data']),menu=menu,words=s.get('words',[]))
            if photo:t.photo(tag)
            print(tag,msg[-109:],menu[14:24],flush=True)
            for x in expected:assert x in msg,(tag,x,msg[-450:])
            return s['data']
        def accept(job,label):
            t.press('委托    2')
            inspect=snap('offers')
            t.press(label)
            snap('job',photo=True)
            m=[b for b in t.buttons() if b['text'].startswith(('接取委托','接单','接受委托','接取这','确认接单'))]
            assert len(m)==1,[b['text'] for b in t.buttons()]
            t.press(m[0]['text'],1.3)
            x=snap('signed')
            assert x['stage']!='available' and x['order_key']==job,(x['stage'],x['order_key'])
            assert active(x)==active(inspect)
        t.wait(lambda s:s['title'] and not s['cover'],'start',65)
        assert c.settings['existing']
        t.pause(.78);t.press('继续游戏')
        t.wait(lambda s:s['started'] and not s['cover'],'takeover',32)
        t.pause(1.67)
        z=c.action('state')
        assert z['sit']
        initial=z['data']
        before=assets(initial)
        t.press('靠港');t.press('船坞')
        if mode=='new':
            t.press('建造')
            snap('build',photo=True)
        t.press('船队')
        snap('home',photo=mode=='new')
        if mode=='old':
            assert before['credits']==1027 and before['drive']['starboard_drive']['capacity']==.67
            t.press('大宗')
            snap('bulk','28U','32U',photo=True)
            t.press('自运');t.press('+')
            snap('split','2趟','1趟')
            t.press('雪鸮');t.press('换船')
            snap('leaving','67%',photo=True)
            t.press('取消')
            assert assets(snap('cancel'))==before
            t.press('换船');t.press('确认换船',1.42)
            owl=snap('owl')
            parked=owl['economy']['fleet']['ships'][RED]
            assert active(owl)==OWL and parked['condition']['ship_drive']==before['drive']
            assert owl['credits']==1027 and len(owl['economy']['ledger'])==before['entries']+1
            assert owl['ship_drive']['starboard_drive']['capacity']==1
            t.press('红隼');t.press('换船');t.press('确认换船',1.42)
            t.press('大宗')
            x=snap('back','28U','67%',photo=True)
            a=assets(x)
            assert active(x)==RED and a['entries']==before['entries']+2
            assert all(a[k]==before[k] for k in ['inventory','drive','credits'])
            assert all(j['delta']==0 for j in x['economy']['ledger'][-2:])
            assert any(v['kind']=='upgrade' and v['key']=='hold' for v in x['economy']['ledger'])
            disk=json.loads(load(dest)['payload'])
            assert assets(disk)==a
            accept('industrial_bulk','大宗工程物资')
        elif mode=='new':
            t.press('大宗');snap('short','24U','32U',photo=True)
            t.press('冷链');snap('cold','故障升温',photo=True)
            t.press('暂存');t.press('采样');snap('survey','无样品匣',photo=True)
            t.press('暂存单');snap('pinned','整批冷链')
            t.press('移除');t.press('自运');snap('split','2趟','1趟')
            assert assets(c.action('state')['data'])==before
            t.press('勘探采掘');snap('red-tool',photo=True)
            t.press('船坞');t.press('船队');t.press('雪鸮');t.press('换船')
            snap('leaving',photo=True)
            t.press('确认换船',1.42)
            assert active(snap('owl'))==OWL
            t.press('勘探采掘');snap('owl-tool','采样需红隼',photo=True)
            accept('cold_bulk','整批冷链')
        elif mode=='fit':
            assert before['credits']==3227 and before['inventory'][-1][RED]['rack']==47
            t.press('大宗')
            snap('doors','26U','差2U','余4U')
            t.press('冷链')
            snap('rates','叠载架','保冷机','故障升温0.11','故障升温0.18',photo=True)
            t.press('货位与船装');snap('gear','叠载架','保冷机')
            t.press('任务对照');t.press('雪鸮')
            assert not any(b['text'].startswith('换船') for b in t.buttons())
            snap('chartered')
            t.press('经营与收船');t.press('航次账')
            snap('statement')
            t.press('结清收船',1.3)
            settled=snap('returned')
            assert settled['credits']==3227+2920 and not settled['economy'].get('charter',{}).get('state',{}).get('Active')
            before=assets(settled)
            t.press('船坞');t.press('船队');t.press('雪鸮')
            snap('ready','故障升温0.11','故障升温0.18','换船可接')
            t.press('换船')
            snap('park','叠载架','保冷机',photo=True)
            t.press('确认换船',1.42)
            x=snap('other')
            assert active(x)==OWL and x['economy']['rigs']==before['inventory'][-1]
            t.press('红隼');t.press('换船');t.press('确认换船',1.42)
            t.press('冷链')
            a=assets(snap('recovered','26U','叠载架','保冷机','故障升温0.11','故障升温0.18'))
            assert a['fleet']['active']==RED and a['entries']==before['entries']+2
            assert a['inventory']==before['inventory'] and a['credits']==6147
            assert a==assets(json.loads(load(dest)['payload']))
        else:
            assert active(initial)==OWL and before['credits']==6147
            t.press('自运');snap('full','32U',photo=True)
            t.press('红隼');x=snap('blocked',photo=True)
            assert '换船×'in marks['blocked']['menu'] and '清空货舱'in words(c.action('state'))
            assert assets(x)==before
    checkend(client)

if __name__=='__main__':run(*sys.argv[1:])
