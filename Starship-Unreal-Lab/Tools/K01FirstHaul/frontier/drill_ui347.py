"""Same organic zero-credit arrival as T0044. Read Slate at normal quality, no input to the desktop."""
import hashlib
import json
import re
import shutil
import sys
import uuid
from onramp_trial346 import BASE, active, has, economy, lot
from bay_trial306 import board,Dealer,Cockpit,OUT,SLOT,load

def quote_test(tag,*,compare_only=False):
    assert __debug__ and re.fullmatch('crossing[0-9]{3,4}',tag)
    key='bid'+tag[8:]+'-'+uuid.uuid4().hex[:6]
    print(key,flush=True)
    origin=OUT/'tests'/'desk189-e84d1c'/'prospector.json'
    assert origin.resolve()==origin and hashlib.sha256(origin.read_bytes()).hexdigest()==BASE
    run=Cockpit(tag,key,key,720,2,timeout=270)
    target=run.user/SLOT
    assert not any(run.user.iterdir()) and target.resolve()==target and target.is_relative_to(run.user)
    target.parent.mkdir(parents=True)
    shutil.copyfile(origin,target)
    with run as c:
        pilot=Dealer(c)
        readings=[]
        def record(label,pic=False):
            s=c.action('state')
            e=economy(s)
            assert s['dock']=='belt_mine' and s['stage']=='available' and not s['save'],s['message']
            assert 'rigs' not in e and s['credits']==sum(x['delta'] for x in e['ledger'])
            v=lot(s)
            readings.append(dict(point=label,credits=s['credits'],batch=v.get('batch'),phase=v.get('phase'),
                        busy=s['busy'],buttons=active(s),words=s['words'],trace=v.get('line'),rock=v.get('rock')))
            if pic:pilot.photo(label)
            print(label,s['credits'],v.get('phase'),flush=True)
            return s
        def act(label,name,pic=False,timeout=18):
            pilot.wait(lambda x:has(x,label),label,timeout)
            pilot.press(label,.60)
            return record(name,pic)
        board(c,pilot)
        s=record("arrival")
        assert not s['credits'] and s['sit']
        act('勘探采掘','desk')
        for k,site in enumerate(('B03','C00','A07','E04')):
            name=site.lower()
            act(site,'site-'+name)
            act('取芯','core-'+name)
            sample=act('分析样芯','all-'+name,True,28)
            assert lot(sample)['line']==4 and lot(sample)['phase']==2 and has(sample,'卖断资料')
            assert has(sample,'分成开采') and not has(sample,'自采')
            assert '本班预估净得' in sample['words']
            changed=act('精选','narrow-'+name,k in (0,3))
            assert '本班预估净得' in changed['words']
            plain=act('整批','reset-'+name)
            assert lot(plain)==lot(changed)==lot(sample)
            assert plain['credits']==changed['credits']==sample['credits']
            if k<3:
                act('卖断资料及采权','posted-'+name)
        if compare_only:
            assert int(tag[8:])>=348 and all('留存金属' in row['words'] for row in readings if row['point'].startswith(('all-','narrow-','reset-')))
            assert plain['credits']==198 and lot(plain)['phase']==2
            last=plain
        else:
            expected=next(b for b in active(plain) if b.startswith('租机自采'))
            fee=int(re.search(r'(\d+)\s*CR',expected).group(1))
            hired=act('租机自采','rented',True)
            assert lot(hired)['cost']==fee and hired['credits']==plain['credits']-fee
            moved=act('装入货舱','loaded',False,50)
            assert lot(moved)['units']>0 and moved['busy']
            pilot.wait(lambda s:not s['busy'],'off forklift',80)
            pilot.pause(.65)
            ready=record('ready',True)
            income=act('本港交售','paid',True)
            assert income['credits']>ready['credits'] and lot(income)['due']==lot(moved)['units']
            pilot.wait(lambda s:not s['busy'],'off conveyor',85)
            pilot.pause(.65)
            last=record('posted')
            assert not lot(last)['due'] and income['credits']==last['credits']
        c.deferred['bids.json']=dict(rows=readings,source=BASE,ledger=economy(last)['ledger'])
    end=load(run.target/'end.json')
    assert end['exit']==0 and end['ack']==end['requested'] and not end['closeTimeout']
    print(key,'ok',flush=True)
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('tag')
    parser.add_argument('--compare-only',action='store_true',help='stop on the last sample after comparing both cuts')
    quote_test(**vars(parser.parse_args()))
