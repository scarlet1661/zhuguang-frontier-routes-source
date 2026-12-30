"""T0039 • UI proof from a disposable, sealed 24 U trader profile, no OS input."""
import sys,sqlite3,uuid
from pathlib import Path
from contextlib import closing
from watch_trial389 import version,enabled,flat,digest,Cockpit,OUT,SLOT
from bay_trial306 import board,Dealer,attach,ledger
from origin_play350 import checkend
from rig import now

def authorized(ticket):
    if not __debug__:raise RuntimeError('Verification requires assertions')
    with closing(sqlite3.connect((OUT.parents[1]/'HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=2)) as db:
        assert db.execute("select 1 from dispatch where id=? and active=1 and phase='running'",(ticket,)).fetchone()
        assert db.execute("select id from tasks where state='W'").fetchall()==[('T0039',)]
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


def trial(n,ticket,height):
    authorized(ticket)
    assert height in ('720','1080')
    v,h=version(n)
    name='quote'+n+'-'+uuid.uuid4().hex[:6]
    print(name,h,flush=True)
    Run.ticket=ticket
    c=Run(v,name,name,int(height),5,timeout=142)
    authorized(ticket)
    assert c.user.parent==OUT/'profiles'
    attach(c)
    receipt=dict(tag=name,version=v,game=h,synthetic=True,source=digest(c.user/SLOT),height=int(height),steps={})
    with c:
        assert c.settings['existing'] and not c.settings['osInput'] and not c.settings['screenCaptured']
        c.deferred['prices.json']=receipt
        t=Dealer(c)
        board(c,t)
        def snap(label,photo=True):
            t.pause(.32)
            s=c.action('state','model')
            c.deferred.pop('state-%03d.json'%c.ask,None)
            assert s['sit'] and not s['move'] and s['dock']=='haven'
            e=s['data']['economy']
            d=e['district']
            receipt['steps'][label]=dict(words=s['words'],enabled=enabled(s),credits=s['credits'],slot=s['slot'],
                shift=d['shift'],asof=d['wire']['asof'],ledger=len(e['ledger']),stage=s['data'].get('stage'))
            if photo:t.photo(label)
            print(label,flat(s)[-124:],flush=True)
            return s
        try:
            t.press('净水')
            start=snap('browse',False)
            assert start['credits']==4647 and not sum(start['slot'])
            t.press('买入')
            first=snap('single',False)
            t.press('最多')
            s=snap('water')
            assert '确认买入' in enabled(s) and all(x in flat(s) for x in ('24U','1,031','+671','+739','第91班行情','预估差价'))
            assert receipt['steps']['water']['asof']==91 and receipt['steps']['water']['shift']==92
            t.press('取消报价')
            x=snap('cancel',False)
            assert ledger(start)==ledger(first)==ledger(s)==ledger(x) and '确认买入'not in enabled(x)
            t.press("委托    2")
            q=snap('contract')
            assert '签约净收入' in flat(q) and '接取委托' in enabled(q),enabled(q)
            t.press("接取委托")
            r=snap("signed")
            assert '签约净收入' in flat(r) and '接取委托' not in enabled(r) and '预估差价' not in flat(r)
            assert q['data']['stage']=='available' and r['data']['stage']!='available'
            assert '1,130' in flat(q) and '1,130' in flat(r)
        except Exception:
            authorized(ticket)
            t.photo('failure')
            raise
    checkend(c)
    authorized(ticket)

if __name__=='__main__':trial(*sys.argv[1:])
