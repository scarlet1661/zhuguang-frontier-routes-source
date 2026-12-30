"""T0041. Check one old save, two intake views and page stability, no actual voyage."""
import sys,sqlite3,uuid,json
from contextlib import closing
from watch_trial389 import version,digest,Cockpit,OUT,SLOT,certified
from rig import now,put,read_u
from seat import Dealer
from origin_play350 import checkend

def authorized(ticket):
    if not __debug__:raise RuntimeError('Verification requires assertions')
    with closing(sqlite3.connect((OUT.parents[1]/'HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=2)) as db:
        assert db.execute("select 1 from dispatch where id=? and active=1 and phase='running'",(ticket,)).fetchone()
        assert db.execute("select id from tasks where state='W'").fetchall()==[('T0041',)]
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


def trial(n,ticket,mode):
    authorized(ticket)
    assert n=='434' and mode in ('ledger','room')
    v,h=version(n)
    original=OUT/'profiles/supply408-reopen-9f4a18'/SLOT
    pin='1e9a31c39f1dc8cf27e1a50c9d8e65fa6f19c4b313d01b19b0a004210f8d0319'
    donor=certified(original,pin)
    d=json.loads(donor["payload"])
    assert d["flight"]["dock"]=="haven" and d["crew_view"]["seated"]
    rows=d["economy"]["ledger"]
    paid=[r for r in rows if r['kind'] in ('trade_rack','port_rack')]
    assert len(paid)==29 and [i['to'] for i in paid[-3:]]==[8,16,20] and paid[-1]['id']=='BR-004'
    name='intake'+n+'-'+uuid.uuid4().hex[:6]
    print(name,h,flush=True)
    Run.ticket=ticket
    c=Run(v,name,name,720,4,timeout=153)
    dest=c.user/SLOT
    assert dest.resolve()==dest and c.user.parent==OUT/'profiles' and not any(c.user.iterdir())
    authorized(ticket)
    if mode=='room':
        # Same first-launch render config as the shared district launcher.
        # Keep the standalone cold case too. No installed profiles are touched.
        from pathlib import Path
        sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'Server'))
        from room_entry import initial_renderer
        assert initial_renderer(c.user)
    dest.parent.mkdir(parents=True)
    with dest.open('xb')as file:file.write(original.read_bytes())
    assert digest(dest)==pin and dest.stat().st_nlink==1
    rec=dict(profile=name,programme=h,version=v,seed=pin,firstRenderer=mode,players=0,views={})
    with c:
        assert c.settings['existing'] and c.settings['programme']==h and not c.settings['osInput'] and not c.settings['screenCaptured']
        t=Dealer(c)
        c.deferred['readback.json']=rec
        def read(label,photo=False):
            authorized(ticket)
            s=c.action('state')
            words=s['words']+[x['text']for x in s['menu']if x['on']]
            assert s["dock"]=="haven" and s["sit"] and not s["move"] and s["credits"]==d["credits"]
            assert [r for r in s["data"]["economy"]["ledger"]if r["kind"]in("trade_rack","port_rack")]==paid
            rec["views"][label]=dict(credits=s["credits"],words=words,lines=len(paid))
            if photo:t.photo(label)
            return ''.join(''.join(words).split())
        try:
            t.wait(lambda a:a['title'] and not a['cover'],'entry',65)
            t.pause(.82);t.press('继续游戏')
            t.wait(lambda a:a['started'] and not a['cover'] and a['sit'],'resume',36)
            t.pause(1.65)
            if not any(b['text'].startswith('账本') for b in t.buttons()):t.press('靠港')
            t.press('账本')
            assert '入库回单' in read('ledger')
            t.press('入库回单',.75)
            mine=read('personal',True)
            assert 'BR-004' in mine and '20U' in mine and '班船' not in mine and '更早' in mine,mine[-245:]
            t.press('更早');old=read('previous')
            assert 'BR-004' not in old and '较新' in old and 'M22' in old,old[-245:]
            t.press('较新');assert 'BR-004' in read('latest')
            t.press('本港全部')
            local=read('station',True)
            assert '班船' in local and '库存' in local and 'BR-004' not in local,local[-216:]
            t.press('返回账本')
            assert '入库回单' in read('back')
            c.drain()
        except Exception:
            authorized(ticket)
            t.photo('failure')
            raise
        finally:
            for k in list(c.deferred):
                if k.startswith("state-"):del c.deferred[k]
    authorized(ticket)
    checkend(c)
    assert digest(original)==pin
    print("OK", name, len(paid))

if __name__=='__main__':trial(*sys.argv[1:])
