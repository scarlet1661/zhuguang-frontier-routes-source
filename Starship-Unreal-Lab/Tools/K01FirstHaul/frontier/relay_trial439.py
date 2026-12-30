"""T0042. Short readback from the same BR-001 dock. Separate detached station replay."""
import sys,sqlite3,uuid,json
from contextlib import closing
from watch_trial389 import version,digest,Cockpit,OUT,SLOT,certified
from rig import now,put,read_u
from pathlib import Path
from dock_trial305 import Trial,checkpoint,menu,open_save,blake3,load
from slot_trial333 import flat
from berth_trial383 import receipt
import re,time
from origin_play350 import checkend

def authorized(ticket):
    if not __debug__:raise RuntimeError('Verification requires assertions')
    with closing(sqlite3.connect((OUT.parents[1]/'HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=2)) as db:
        assert db.execute("select 1 from dispatch where id=? and active=1 and phase='running'",(ticket,)).fetchone()
        assert db.execute("select id from tasks where state='W'").fetchall()==[('T0042',)]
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


class Dock(Trial):
    def wait(self,test,reason,seconds=9):
        limit=time.monotonic()+seconds
        while time.monotonic()<limit:
            if test(self.c.latest):return self.c.latest
            self.pause(.06)
        raise TimeoutError((reason,menu(self.c.latest)))

    def mark(self,name,photo=False):
        s=super().mark(name,photo)
        d=s['data'];b=d['economy']['dispatch']
        self.record[name].update(words=s['words'],bins=b['observe'],cash=d['receipt'],legs=[
            v for v in d['economy']['ledger'] if v['kind'] in ('contract','port_rack')])
        assert s['sit'] and s['dock']=='relay' and not s['move']
        return s

    def tour(self):
        s=open_save(self)
        assert s['stage']=='rendezvous' and not s['busy'] and not s['credits']
        if '装卸' not in menu(s):self.hit('F3')
        self.pause(.6)
        before=self.mark('empty',True)
        assert '观测组料架' in flat(before) and '待交接12U' in flat(before)
        assert '装卸' in menu(before) and '卸货并结算' in menu(before)
        self.hit('卸货并结算',.78)
        paid=self.mark('paid',True)
        invoice=receipt(paid['data'])
        assert paid['pending']==12 and paid['busy']
        def posted(a):
            return a['data']['economy']['dispatch']['observe']['own']
        self.until(lambda a:posted(a)==8,48)
        self.pause(.58)
        part=self.mark('first',True)
        self.until(lambda a:posted(a)==12,48)
        self.pause(.49)
        tail=self.mark('park',True)
        self.until(lambda a:not a['busy'],24)
        self.pause(1.12)
        done=self.mark('ready',True)
        for snap,n in ((before,0),(paid,0),(part,8),(tail,12),(done,12)):
            if snap is not before:
                assert receipt(snap['data'])==invoice
            bins=snap['data']['economy']['dispatch']['observe']
            assert [bins[x] for x in ('water','food','medicine')]==[min(4,max(n-i,0))for i in (0,4,8)]
            assert posted(snap)==n and bins['feeder']==0
            w=flat(snap)
            assert '观测组料架' in w and '净水' in w and '药包' in w and '口粮' in w,w[-490:]
            assert ('可值4班' in w)==(n==12),w[-450:]
            assert ('等药包4U' in w)==(n==8),w[-450:]
            assert ('待交接12U' in w)==(n==0),w[-450:]
            assert ('暂缓收货' in w)==(n==12)
            if n!=12 or snap['busy']:assert not any(x.startswith('回启明港')for x in menu(snap))
        assert '空船启航' in flat(done) and not done['busy']
        back,=[x for x in menu(done)if x.startswith('回启明港')]
        self.hit(back,.81)
        candidate=self.mark('quote',True)
        compact=flat(candidate).replace(',', '')
        expected=''.join(back.split()).replace(',','')
        assert expected=='回启明港工程物资20U预计+1630CR',back
        assert '工程物资'in compact and '1630'in compact and '启明港'in compact,compact[:1200]
        assert candidate['stage']=='available' and candidate['credits']==1130 and candidate['data']['serial']==2
        assert candidate['data']['economy']==done['data']['economy']
        assert not candidate['data'].get('contract_terms')
        assert receipt(candidate['data'])==invoice
        assert '接取委托' in flat(candidate)
        self.c.deferred['choice.json']=dict(label=back,first=invoice,credits=1130,orderNotAccepted=True,
            preview=flat(candidate),serial=candidate['data']['serial'])

def drycases(c):
    c.wait(lambda a:a['title'] and not a['cover'],65,'ready')
    packet=c.action('state','relay439')['relay439']
    c.deferred['cases.json']=packet
    tab=packet['cases']
    print('detached',packet['detached'],[r.get('failed','ok')for r in tab],flush=True)
    assert packet['detached'] and len(tab)==6 and all(x.get('ok')for x in tab)
    for n,row in enumerate(tab):
        assert row['initial']['net']==row['initial']['count']==0
        lines=row['records']
        receipts=[e for e in lines if e['kind']=='contract']
        landed=[e for e in lines if e['kind']=='port_rack']
        assert len(receipts)==int(n!=0)
        entries=row['intake']
        pilot='BR-001'
        boat='Z9'
        stream=[[],[(pilot,8)],[(pilot,8),(pilot,4)],[(boat,6),(pilot,8),(pilot,4)],
            [(pilot,8),(boat,6),(pilot,4)],[(pilot,4),(boat,6),(pilot,8)]][n]
        assert [(x['ticket'],x['units']) for x in entries]==stream,entries
        expected=0
        for x in entries:
            assert x['from']==expected
            expected+=x['units']
            assert x['through']==expected
        if n==0:
            assert not landed
            continue
        assert (receipts[0]['id'],receipts[0]['delta'])==('BR-001',1130)
        assert row['paid']['bins']==row['initial']['bins']
        assert row['paid']['pending']==12 and row['paid']['net']==1130
        assert [e['to'] for e in landed]==([8] if n==1 else [4 if n==5 else 8,12])
        assert row['piece']['shifts']==row['initial']['shifts']
        if n==1:continue
        done=row['stored']
        assert done['shifts']==(4 if n==2 else 6) and done['bins']['own']==12
        assert row['used']['shifts']==done['shifts']-2
        assert row['used']['net']==1130 and row['used']['count']==1
        assert row['initial']['bins']['feeder']==(6 if n==3 else 0)
        if n>=4:
            assert row['between']['bins']['feeder']==row['between']['bins']['shuttle']==6
            receipt_mark,=[e for e in lines if 'watch_posted' in e]
            assert receipt_mark['through']==9 and receipt_mark['count']==1
            assert receipt_mark['watch_posted']==row['piece']['bins']['own']
        else:assert not any('watch_posted'in e for e in lines)

def trial(n,ticket,mode):
    authorized(ticket)
    assert re.fullmatch(r'4[3-9][0-9]',n) and mode in ('dock','cases','combined')
    v,source=version(n);tag='farwatch'+n+'-'+uuid.uuid4().hex[:6]
    assert not (OUT/'profiles'/tag).exists()
    print(tag,flush=True)
    Run.ticket=ticket
    c=Run(v,tag,tag,720,4,timeout=201)
    sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'Server'))
    from room_entry import initial_renderer
    assert initial_renderer(c.user)
    if mode!='cases':
        # Both seeders independently require empty roots. Transfer only the verified
        # synthetic arrival slot, never the Saved directory of another client.
        from tempfile import TemporaryDirectory
        from types import SimpleNamespace
        with TemporaryDirectory(dir=c.user) as tmp:
            seed=SimpleNamespace(user=Path(tmp),deferred=c.deferred)
            assert checkpoint(seed,'unload')=='relay'
            target=c.user/SLOT
            assert target.resolve()==target and target.is_relative_to(c.user)
            target.parent.mkdir()
            with target.open('xb') as fp:fp.write((seed.user/SLOT).read_bytes())
            assert digest(target)==c.deferred['origin.json']['testHash']
    authorized(ticket)
    with c:
        assert not c.settings['osInput'] and not c.settings['screenCaptured'] and c.settings['programme']==source
        t=Dock(c)
        try:
            if mode!='dock':drycases(c)
            if mode!='cases':t.tour()
            c.drain()
        except Exception:
            authorized(ticket)
            if mode!='cases':t.photo('failure')
            raise
        finally:
            for k in list(c.deferred):
                if k.startswith('state-'):del c.deferred[k]
    authorized(ticket)
    checkend(c)
    if mode!='cases':
        saved=load(c.user/SLOT)
        assert blake3(saved['payload'].encode()).hexdigest()==saved['blake3']
        d=json.loads(saved['payload'])
        assert d['stage']=='available' and d['serial']==2 and receipt(d)==load(c.target/'choice.json')['first']
        assert d['economy']['dispatch']['observe']['own']==12
    print('verified',tag,source,flush=True)

if __name__=='__main__':trial(*sys.argv[1:])
