"""T0007. Exercise the real port UI with virtual Slate events, never OS input."""
from slot_trial333 import version, WATER, Dealer, Cockpit, OUT, SLOT, digest, load, board, ledger, enabled, store
import sys, uuid

def verify(c,n,same,rec):
    p=c.target;end=load(p/'end.json')
    assert end['exit']==0 and end['requested']==end['ack'] and end['normalWindowChecks']>0
    assert not end['exception'] and not end['closeTimeout']
    assert load(p/'controls.json')==rec
    boot=load(p/'start.json')
    assert not boot['osInput'] and not boot['screenCaptured']
    assert boot['programme']==same and boot['exe']==load(OUT/('crossing'+n+'-fixture/inputs.json'))['exe']
    log=load(p/'events.json')
    pics={e['photo']:e['hash'] for e in log if 'photo'in e}
    assert all(digest(p/(key+'.png'))==h for key,h in pics.items())
    assert len(pics)==(5 if int(n)>=334 else 2)
    store(p/'verified.json',dict(tag=p.name,events=digest(p/'events.json'),photos=pics,controls=digest(p/'controls.json'),
         realPeople=0,activeOS=False,game=same,recordedInput='virtual Slate and in-process application activation',
         explicitPurchase=int(int(n)>=334)))
    print('verified',p.name,flush=True)

def trial(n):
    v,same=version(n);after=int(n)>=334
    tag='deal'+n+'-'+uuid.uuid4().hex[:6]
    print('profile',tag,flush=True)
    c=Cockpit(v,tag,tag,720,4,timeout=160)
    raw,pin,credits=WATER
    assert digest(raw)==pin and credits==4647
    dest=c.user/SLOT
    assert c.user.parent==OUT/'profiles' and not any(c.user.iterdir()) and dest.resolve()==dest
    dest.parent.mkdir(parents=True)
    with dest.open('xb') as out:out.write(raw.read_bytes())
    assert digest(dest)==pin and dest.stat().st_nlink==1
    rec=dict(seed=pin,game=same,steps={},pointer=[],zone='haven',elapsedShift=False)
    with c:
        assert not c.settings['osInput'] and not c.settings['screenCaptured']
        c.deferred['controls.json']=rec
        t=Dealer(c);board(c,t)
        def view():
            a=c.action('state')
            c.deferred.pop('state-%03d.json'%c.ask,None)
            return a
        t.press('净水');t.pause(.18);c.key('Right');t.pause(.25)
        initial=view();baseline=ledger(initial)
        old=initial['data']['economy']['ledger']
        s0=initial['data']['economy']['district']['shift']
        # StepDistrict folds adjacent shifts into the final zero-value entry.
        assert old[-1]==dict(kind='district_shift',rules=1,delta=0,through=s0,count=20)
        renewed=old[:-1]+[dict(old[-1],through=s0+1,count=21)]
        assert '试装 2 U'in initial['words'] and not initial['busy']
        def look(label,market=True,photo=False,paid=False):
            t.pause(.32)
            s=view();keys=[b['text']for b in s['menu'] if b.get('focus333')]
            e=s['data']['economy']
            money=s['credits']
            buys=[q for q in e['ledger'][len(old):] if q.get('kind')=='buy']
            rec['steps'][label]=dict(words=s['words'],keys=keys,credit=money,buys=buys,enabled=enabled(s),
              shift=e['district']['shift'],units=s['pending']+sum(s['slot']),entryCount=len(e['ledger']))
            assert s['dock']=='haven' and s['sit']
            expected=renewed if rec['elapsedShift'] else old
            assert e['ledger'][:len(old)]==expected
            rec['steps'][label]['districtRow']=e['ledger'][len(old)-1]
            rec['steps'][label]['appended']=e['ledger'][len(old):]
            if not paid:assert e['ledger']==expected
            if not paid:
                assert money==credits and not buys and not s['busy'] and not sum(s['slot']) and not s['pending']
                if not rec['elapsedShift']:assert ledger(s)==baseline
            if market:assert '净水'in s['words'],(label,s['words'][-12:])
            print(label,keys,money,e['district']['shift'],len(buys),flush=True)
            if photo:t.photo(label)
            return s
        def touch(kind,buy=False,x=.49,y=.47):
            data=c.action('state','pointer',gesture=kind,sx=x,sy=y,right=0,overBuy=int(buy),wheel=0)
            c.deferred.pop('state-%03d.json'%c.ask,None)
            z=data.get('pointer',{})
            rec['pointer'].append(dict(step=kind,**z))
            assert z['shown'] and z['eventUser']==z['user'] and z['user']>0 and z['indexed'],z
            assert z['buy']==buy and (buy or z['hit']),z
            if after:assert z['selected']=='water',z
            if kind not in ('hover','up'):assert z['handled'],(kind,z)
            if kind=='down':assert z['held'],z
            if kind in ('lost','up','deactivate'):assert not z['held'],z
            return z
        t.press('买入')
        q=look('quote')
        assert '确认买入' in enabled(q) and '2 U'in q['words']
        if after:assert touch('activate')['active']
        origin=touch('down')
        out=touch('move',True)
        assert out['held'] and not out['hit'] and out['turn']!=origin['turn']
        up=touch('up',True)
        assert up['before'] and up['handled'] and not up['hit']
        assert '确认买入' in enabled(look('cross',photo=True))
        touch('double')
        touch('down')
        touch('lost')
        assert '确认买入' in enabled(look('released'))
        if after:
            # Crossing the threshold is sticky. Returning to the original control cannot commit it.
            touch('hover',True)
            touch('down',True)
            assert touch('move')['held']
            touch('move',True)
            touch('up',True)
            assert '确认买入' in enabled(look('roundtrip'))
            touch('hover',True)
            touch('down',True)
            assert touch('deactivate',True)['deactivated']
            active=touch('activate',True)
            assert active['active'] and not active['deactivated']
            touch('up',True)
            assert '确认买入' in enabled(look('reactivated'))
        c.key('Escape')
        first=look('escape',photo=True)
        assert '确认买入'not in enabled(first) and '买入'in enabled(first)
        if after:assert rec['steps']['escape']['keys']==[x for x in enabled(first) if x.startswith('净水')]
        c.key('Escape')
        helm=look('helm',market=False)
        assert '买入' not in enabled(helm) and '确认买入'not in enabled(helm)
        c.key('F2')
        back=look('back')
        assert '2 U'in back['words'] and '净水'in back['words'] and '买入'in enabled(back)
        if after:
            assert rec['steps']['back']['keys']==[x for x in enabled(back) if x.startswith('净水')]
            t.press('买入')
            look('reopened',photo=True)
            touch('hover',True)
            down=touch('down',True)
            assert down['offer']['qty']==2
            rec['elapsedShift']=True
            touch('shift',True)
            t.pause(.85)
            # Release the same pointer over the new button. It owns no press.
            touch('up',True)
            changed=look('replacement',photo=True)
            assert down['offer']['districtShift']==s0
            assert '报价已更新' in changed['words'] and '确认买入'in enabled(changed)
            assert changed['data']['economy']['district']['shift']==s0+1
            fresh=touch('hover',True)
            bid=fresh['offer']
            assert bid['districtShift']==s0+1
            assert fresh['renewed'] and bid['good']=='water' and bid['qty']==2 and bid['buying']
            assert not fresh['held'] and str(bid['total']) in changed['words']
            # A new click must pay on release only. Keep the same virtual Slate user.
            deliberate=touch('down',True)
            assert deliberate['offer']==bid and deliberate['renewed']
            look('depressed')
            paid=touch('up',True)
            assert paid['before'] and paid['handled']
            final=look('purchase',photo=True,paid=True)
            t.pause(.32)
            check=look('settled',paid=True)
            for state in [final,check]:
                assert state['credits']==credits-bid['total'] and '确认买入'not in enabled(state)
                assert state['pending']+sum(state['slot'])==2
                sales=[row for row in state['data']['economy']['ledger'][len(old):] if row.get('kind')=='buy']
                assert len(sales)==1 and sales[0]['delta']==-bid['total'] and sales[0]['good']=='water'
    assert digest(raw)==pin
    verify(c,n,same,rec)

if __name__=='__main__' and len(sys.argv)==2:
    assert __debug__ and sys.argv[1].isdigit()
    trial(sys.argv[1])
