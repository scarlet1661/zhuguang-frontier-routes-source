"""T0067. Unedited legacy receipt and isolated pre-purchase fork. Ordinary client controls."""
import json
import sqlite3
import sys
import time
import uuid
from contextlib import closing
from watch_trial389 import OUT, SLOT, Cockpit, Roster, certified, digest, enabled, envelope, flat, load, version
from bay_trial306 import board
from trial391 import PIN as SAMPLE

PIN='b840b9e31020314f3db8eedbb7e8edec64b9dc82c322aa32e1b37c6d2407e33c'


def gate(ticket):
    path=OUT.parents[1]/'HarborDesk/desk.sqlite3'
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=3)) as db:
        assert db.execute("SELECT 1 FROM dispatch WHERE id=? AND active=1 AND phase='running'",(ticket,)).fetchone()
        assert db.execute("SELECT id FROM tasks WHERE state='W'").fetchall()==[('T0067',)]
    assert not (OUT.parents[1]/'stop-shipping-acceptance').exists()


def seed(case):
    root=OUT/'tests/field204-ac66d0'
    old=certified(root/'grant.json',PIN)
    if case=='legacy':return old
    assert case=='sign'
    # Same two validated ledgers. Stop at arrival before charging or progressing
    # any shift. The client must authorize the transaction and produce the receipt.
    pre=certified(root/'submission.json',SAMPLE)
    d=json.loads(pre['payload'])
    g=json.loads(old['payload'])
    e=d['economy']
    ge=g['economy']
    rows=ge['ledger']
    assert rows[:-4]==e['ledger'] and [r['kind'] for r in rows[-4:]]==['field_action','market_tick','field_action','district_shift']
    assert rows[-4]['op']==4 and rows[-2]['op']==6 and rows[-1]['count']==5
    for k in ['flight','destination']:d[k]=g[k]
    d['credits']+=rows[-4]['delta']
    d['journal']=g['journal'][:-1]
    d['district_elapsed']=90.
    e['ledger']=rows[:-2]
    e['market']=ge['market']
    e['strata']=dict(ge['strata'],revision=7,grant=1,made=0)
    assert d['credits']==1155 and not e['district']['shift']
    return envelope(pre,d)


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

    def panel(self,key,need,photo=True):
        s=self.read()
        d=s['data']
        e=d['economy']
        text=flat(s).replace(',','')
        row=dict(labels=s['words'],buttons=enabled(s),credit=d['credits'],box=e['strata'],
                 shift=e['district']['shift'],elapsed=d['district_elapsed'],mine=e['mining'],
                 ledger=[r for r in e['ledger'] if r['kind'] in ('field_action','district_shift')])
        self.report['steps'][key]=row
        print(key,row['credit'],row['shift'],row['box']['support'],row['box']['made'],flush=True)
        if photo:self.photo(key)
        for word in need:assert word in text,(key,word,text)
        return row


def verify(row):
    expenses=[r for r in row['ledger'] if r.get('op')==6]
    assert row['credit']==915 and len(expenses)==1 and expenses[0]['delta']==-240
    assert row['box']['grant']==0 and row['box']['support']+row['box']['made']==4
    assert not any(b.startswith('投资') for b in row['buttons'])


def play(t,case):
    board(t.c,t)
    t.press('科研档案')
    t.press('记录')
    if case=='sign':
        pre=t.panel('terms',['待投报告002/003','1U×4次','投资−240CR'])
        assert pre['credit']==1155 and pre['box']['grant']==1
        t.press('投资')
        paid=t.panel('paid',['报告002/003','余4次','等首班开工'])
        verify(paid)
        assert paid['shift']==0 and not paid['box']['made']
        deadline=time.monotonic()+47
        while time.monotonic()<deadline:
            if t.read()['data']['economy']['district']['shift']>0:break
            t.pause(.5)
        t.press('记录')
        row=t.panel('delayed',['报告002/003','余4次','第1班顺延·缺备件'])
        assert row['shift']==1 and not row['box']['made'] and row['ledger'][-1]['kind']=='district_shift'
    else:
        row=t.panel('finished',['报告002/003','4/4U','已完成','第2、3、4、5班各入仓1U','第1班顺延·缺备件'])
        assert row['box']['made']==4 and row['shift']==5
    verify(row)
    t.press('作业')
    t.press('值班')
    radio=t.panel('radio',['石脊回收002/003']+(['第1班·缺备件','余4次'] if case=='sign'
                                      else ['第5班·入矿仓+1U','已收齐4U']))
    verify(radio)
    assert row['box']==radio['box'] and radio['ledger']==row['ledger']


def trial(n,ticket,case):
    gate(ticket)
    v,stamp=version(n)
    raw=seed(case)
    tag=f'recover{n}-{case}-'+uuid.uuid4().hex[:6]
    print(tag,stamp,flush=True)
    c=Cockpit(v,tag,tag,720,4,timeout=198)
    path=c.user/SLOT
    assert c.user.parent==OUT/'profiles' and not any(c.user.iterdir()) and path.resolve()==path
    path.parent.mkdir(parents=True)
    with path.open('x',encoding='utf8') as out:json.dump(raw,out,separators=(',',':'),ensure_ascii=False)
    gate(ticket)
    with c:
        t=Reader(c,ticket)
        c.deferred['returns.json']=c.deferred.pop('roster.json')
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
