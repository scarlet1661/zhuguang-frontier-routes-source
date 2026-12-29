"""T0066. One signed batch through ordinary controls on two private station fixtures."""
import json
import sqlite3
import sys
import time
import uuid
from contextlib import closing
from watch_trial389 import OUT, SLOT, Cockpit, Roster, certified, digest, enabled, envelope, flat, load, version
from bay_trial306 import board

PIN='0d92a38863a0342b894e1282e862b2260c412072787127ceb9a76a0a04e928ab'


def gate(ticket):
    path=OUT.parents[1]/'HarborDesk/desk.sqlite3'
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=3)) as db:
        assert db.execute("SELECT 1 FROM dispatch WHERE id=? AND active=1 AND phase='running'",(ticket,)).fetchone()
        assert db.execute("SELECT id FROM tasks WHERE state='W'").fetchall()==[('T0066',)]
    assert not (OUT.parents[1]/'stop-shipping-acceptance').exists()


def seed(case):
    raw=certified(OUT/'tests/field204-ac66d0/submission.json',PIN)
    d=json.loads(raw['payload'])
    e=d['economy']
    assert case in ('public','private')
    assert d['stage']=='available' and e['strata']['result']==2 and d['credits']==575
    assert d['flight']['dock']==d['destination']==e['market']['last_port']=='outer_hub'
    assert e['ledger'][-1]==dict(kind='market_tick',delta=0,port='outer_hub',cycle=5)
    if case=='public':return raw
    # Counterfactual last arrival at Stone Ridge. No sample, money or research edit.
    d['flight'].update(dock='mine_surface',scene_context='mine_surface',pos=[4200,-650,-4200])
    d['destination']=e['market']['last_port']=e['ledger'][-1]['port']='mine_surface'
    return envelope(raw,d)


class Reader(Roster):
    def wait(self,pred,reason,seconds=8):
        return super().wait(pred,reason,seconds)

    def mark(self,name,photo=True):
        return self.read()

    def check(self):
        if time.monotonic()>self.next_check:
            gate(self.ticket)
            self.next_check=time.monotonic()+.5
        self.c.check()

    def panel(self,key,need=(),photo=False):
        s=self.read()
        d=s['data']
        e=d['economy']
        text=flat(s).replace(',','')
        msg=dict(labels=s['words'],buttons=enabled(s),box=e['strata'],credit=d['credits'],
                 dock=d['flight']['dock'],ledger=[r for r in e['ledger'] if r['kind']=='field_action'])
        self.report['steps'][key]=msg
        print(key,msg['dock'],msg['credit'],msg['box']['revision'],flush=True)
        if photo:self.photo(key)
        for token in need:assert token in text,(key,token,text)
        return msg


def play(t,case):
    sale=case=='private'
    fee,op=(820,5) if sale else (580,4)
    sign='确认卖断' if sale else '确认公开'
    menu=['北辰·公开','石脊·独家','+580','+820','仅船内可查','回收线投资资格','可预查两地租金']
    board(t.c,t)
    t.press('科研档案')
    original=t.panel('before',menu+['交付…'],True)
    assert original['box']['revision']==6 and original['credit']==575
    assert original['dock']==('mine_surface' if sale else 'outer_hub')
    def same(row):
        for k in ('box','credit','ledger'):assert row[k]==original[k],k
    t.press('交付…')
    same(t.panel('offer',menu+['到账+'+str(fee),sign,'留在船上'],True))
    t.press('留在船上')
    held=t.panel('kept',['交付…'])
    same(held)
    assert sign not in held['buttons']
    t.press('旧图')
    same(t.panel('cabin',['未交报告性状有别','北辰公报尚无结论'],True))
    t.press('地质组')
    t.press('交付…')
    same(t.panel('again',[sign,'到账+'+str(fee)]))
    t.press(sign)
    paid=t.panel('paid')
    assert paid['credit']==575+fee and paid['box']['journal']==2 and paid['box']['revision']==7
    assert paid['ledger'][:-1]==original['ledger']
    row=paid['ledger'][-1]
    assert row['op']==op and row['delta']==fee and row['port']==original['dock']
    assert row['primary']==original['box']['first_core'] and row['secondary']==original['box']['control']
    assert paid['box']['grant']==int(not sale) and paid['box']['exclusive']==int(sale)
    t.press('地质组')
    closed=t.panel('closed')
    assert not any(s.startswith(('交付…',sign)) for s in closed['buttons'])
    t.press('旧图')
    news=t.panel('news',['船上留档性状有别','北辰公报'+('尚无结论' if sale else '性状有别')],True)
    for r in (closed,news):
        for k in ('box','credit','ledger'):assert r[k]==paid[k],k


def trial(n,ticket,case):
    gate(ticket)
    v,stamp=version(n)
    raw=seed(case)
    tag=f'compare{n}-{case}-'+uuid.uuid4().hex[:6]
    print(tag,stamp,flush=True)
    c=Cockpit(v,tag,tag,720,4,timeout=198)
    path=c.user/SLOT
    assert c.user.parent==OUT/'profiles' and not any(c.user.iterdir()) and path.resolve()==path
    path.parent.mkdir(parents=True)
    with path.open('x',encoding='utf8') as out:json.dump(raw,out,separators=(',',':'),ensure_ascii=False)
    gate(ticket)
    with c:
        t=Reader(c,ticket)
        c.deferred['compare.json']=c.deferred.pop('roster.json')
        t.report.update(case=case,source=PIN,seed=digest(path))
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
