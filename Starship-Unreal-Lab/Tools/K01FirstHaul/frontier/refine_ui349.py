"""T0047. Live projections while waiting on the ore sheet. No edits to clock or save."""
import hashlib,json,shutil,sys,uuid,re
from onramp_trial346 import BASE,OUT,Cockpit,Dealer,board,active,economy,lot,has,SLOT,load

def trial(tag):
    assert __debug__ and re.fullmatch('crossing[0-9]{3,4}',tag)
    key='ore'+tag[8:]+'-'+uuid.uuid4().hex[:6]
    print(key,flush=True)
    origin=OUT/'tests'/'desk189-e84d1c'/'prospector.json'
    assert origin.resolve()==origin and hashlib.sha256(origin.read_bytes()).hexdigest()==BASE
    payload=json.loads(load(origin)['payload'])
    assert payload['credits']==0 and payload['stage']=='available' and 'rigs' not in payload['economy']
    run=Cockpit(tag,key,key,720,3,timeout=285)
    target=run.user/SLOT
    assert not any(run.user.iterdir()) and target.resolve()==target and target.is_relative_to(run.user)
    target.parent.mkdir(parents=True)
    shutil.copyfile(origin,target)
    with run as c:
        p=Dealer(c)
        log=[]
        def sec(s):
            return 120*economy(s)['district']['shift']+int(s['data']['district_elapsed'])
        def record(name,shoot=False):
            s=c.action('state')
            e=economy(s)
            assert s['dock']=='belt_mine' and s['stage']=='available' and not s['save']
            assert s['credits']==sum(x['delta'] for x in e['ledger'])
            log.append(dict(name=name,at=sec(s),credits=s['credits'],assay=lot(s),ore=e['hold']['ore']['units'],
                buttons=active(s),words=s['words'],busy=s['busy'],ack=s.get('ack',0)))
            if shoot:p.photo(name)
            print(name,sec(s),s['credits'],lot(s).get('phase'),flush=True)
            return s
        def click(label,name,wait=17,shoot=False):
            p.wait(lambda s:has(s,label),label,wait)
            p.press(label,.58)
            return record(name,shoot)
        board(c,p)
        initial=record('arrival')
        assert initial['sit'] and not initial['credits'] and not initial['busy']
        assert economy(initial)['ledger'][:len(payload['economy']['ledger'])]==payload['economy']['ledger']
        click('勘探采掘','page')
        for site in ('C00','A07','B03'):
            click(site,'probe-'+site)
            click('取芯','bore-'+site)
            bid=click('分析样芯','terms-'+site,25)
            assert lot(bid)['line']==4
            if site!='B03':click('卖断资料及采权','fee-'+site)
        ore=click('分成开采','share')
        assert lot(ore)['rock']==1 and lot(ore)['share']==6500 and ore['credits']==127
        click('装入货舱','transfer',45)
        p.wait(lambda s:not s['busy'] and has(s,'委托精炼'),'from truck',65)
        p.pause(.7)
        first=record('quote',True)
        assert first['credits']==127 and lot(first)['units']==3 and sec(first)<105
        assert has(first,'自行分选') and has(first,'本港交售')
        for t,name in [(107,'split'),(114,'both')]:
            # Only explicit state replies contain the complete local district clock.
            for _ in range(32):
                left=t-sec(c.action('state'))
                if left<=0:break
                p.pause(min(6.,max(.18,left-.65)))
            else:raise TimeoutError('natural shift')
            p.pause(.28)
            s=record(name,True)
            assert sec(s)<t+3 and lot(s)==lot(first) and s['credits']==first['credits']
        job=click('委托精炼','mill')
        assert lot(job)['phase']==6 and lot(job)['cost']==36 and job['credits']==91
        assert lot(job)['clock']<120<=lot(job)['ready']
        ingot=click('复核并封箱','packed',24,True)
        assert lot(ingot)['phase']==7 and ingot['credits']==91
        sold=click('本港交售','sold',17,True)
        assert sold['credits']>91 and lot(sold)['due']==3 and sold['busy'] and not has(sold,'本港交售')
        p.wait(lambda s:not s['busy'],'rack',67)
        p.pause(.5)
        final=record('account')
        assert lot(final)['due']==0 and not economy(final)['hold']['ore']['units'] and final['credits']==sold['credits']
        rows=economy(final)['ledger']
        assert [r['op']for r in rows if r['kind']=='assay_work']==[3,3,4,6,8,9,10]
        c.deferred['ore.json']=dict(steps=log,original=BASE,ledger=rows)
    end=load(run.target/'end.json')
    assert end['exit']==0 and end['ack']==end['requested'] and not end['closeTimeout']
    print(key,'ok',flush=True)
if __name__=='__main__':trial(*sys.argv[1:])
