"""Payroll on isolated accounts. The observer can only synthesize fixed cases."""
import json,re,sys,uuid
from bay_trial306 import Dealer,Cockpit,OUT,SLOT,load,certified
from origin_play350 import checkend
from mixed_check import envelope
from isolate import store

def capture(tag,mode='seed',source=None):
    assert __debug__ and tag in ('crossing360','crossing361')
    assert mode in ('seed','returned','short','air','exact','switch') and (mode!='seed' or tag=='crossing360')
    name='pay'+mode+tag[8:]+'-'+uuid.uuid4().hex[:6]
    run=Cockpit(tag,name,name,1080 if mode!='seed' else 720,5 if mode!='seed' else 0,timeout=180)
    print(name,flush=True)
    if mode!='seed':
        if mode=='switch':
            raw=certified(OUT/'profiles/mixed227-048b0ba'/SLOT,
                '7176e244ca0d64c06f059b92d81dce1c0e892e056b3b3266b41bff47ae39cba9')
            d=json.loads(raw['payload'])
            assert not d.get('engineer') and d['economy']['fleet']['active']=='legacy-kestrel-0001' and d['credits']==1027
        else:
            assert re.fullmatch('payseed360-[a-f0-9]{6}',source)
            src=OUT/'tests'/source/(mode+'.json')
            assert src.resolve()==src
            raw=load(src);d=json.loads(raw['payload'])
            assert d['engineer']['employed'] and d['credits']==dict(short=79,exact=80,air=0,returned=0)[mode]
        view=json.loads(certified(OUT/'tests/roster189-3264e8/stopped.json',
            'cc5c9be00f3f7558a41007257b8ba448df2bdfcf4a151e1ed8a542dbf97f3ca0')['payload'])['crew_view']
        assert view['seated'] and view['ship']=='legacy-kestrel-0001'
        d['crew_view']=view
        dest=run.user/SLOT
        assert not any(run.user.iterdir()) and not dest.exists() and dest.resolve()==dest
        dest.parent.mkdir(parents=True)
        store(dest,envelope(raw,d))
    with run as c:
        t=Dealer(c)
        t.wait(lambda s:s['title'] and not s['cover'],'title',54)
        if mode=='seed':
            assert not c.settings['existing']
            r=c.action('state','pay360')['pay360']
            for key in ('short','exact','pickup','fitting'):
                g=r.get(key,{})
                for k in list(g):
                    if k in ('dock','air','returned','new','before','after','finish'):
                        file=key if k=='dock' else (k if key=='exact' else key+'_'+k)
                        store(c.target/(file+'.json'),json.loads(g.pop(k)))
                        g[k]=file
            if 'duty' in r:store(c.target/'duty.json',json.loads(r.pop('duty')))
            store(c.target/'fixtures.json',r)
            print(r,flush=True)
            assert r.get('isolated') and r.get('handover') and r['short']['unchanged'] and not r['short']['depart']
            assert all(r['exact'].get(x) for x in ('held','continued','failed','reject','depart','new'))
            for k in ('pickup','fitting'):assert r[k]['still'] and r[k]['notEarly']
        else:
            assert c.settings['existing']
            t.pause(.7);t.press('继续游戏')
            t.wait(lambda s:s['started'] and not s['cover'],'control',32);t.pause(1.5)
            marks={}
            c.deferred['views.json']=marks
            def snap(tag):
                t.pause(.37);row=c.action('state')
                data=row['data']
                marks[tag]={k:data[k]for k in ('credits','engineer','flight')}
                marks[tag]['words']=row.get('words',[])
                marks[tag]['hull']=data['economy'].get('fleet',{}).get('active','legacy-kestrel-0001')
                marks[tag]['message']=row.get('message','')
                marks[tag]['crew']=[e for e in data['economy']['ledger'] if e['kind'].startswith('crew_')]
                print(tag,data['credits'],data['engineer']['employment'],marks[tag]['message'][:50],flush=True)
                t.photo(tag)
                return data
            if mode=='switch':
                t.press('靠港');t.press('船员');t.press('雇佣轮机员')
                t.press('授权泵芯');t.press('撤销授权')
                snap('cancelled')
                t.press('船坞');t.press('船队')
                for name,hull,key in [('雪鸮','commissioned-1','snow'),('红隼','legacy-kestrel-0001','red')]:
                    t.press(name);t.press('换船');t.press('确认换船',1.4)
                    x=snap(key)
                    assert x['credits']==1027 and x['economy']['fleet']['active']==hull
                    assert not x['engineer']['parts'] and not x['engineer']['budget'] and not x['engineer']['leg']
                t.press('船员');snap('back')
            elif mode=='air':
                t.press('作业')
                if 'district' in c.action('state')['data']['economy']:t.press('值班')
                else:t.press('维修')
                a=snap('escrow')
                assert a['engineer']['escrow']==80 and not a['flight']['dock'] and a['credits']==0
            else:
                t.press('靠港');t.press('船员')
                a=snap(mode)
                if mode=='returned':
                    assert a['engineer']['paid']==1 and a['credits']==0
                    t.press('授权泵芯');assert snap('allowed')['engineer']['parts']
                    t.press('撤销授权');b=snap('revoked')['engineer']
                    assert not b['parts'] and not b['budget']
                    t.press('解约');assert not snap('left')['engineer']['employed']
                    t.press('雇佣轮机员');d=snap('hired')
                    assert d['credits']==0 and d['engineer']['employment']==2 and not d['engineer']['parts']
                else:
                    t.press('航行');t.pause(.5);c.key('C');t.pause(.57)
                    if mode=='exact':
                        t.wait(lambda s:not s['dock'],'left berth',15)
                    b=snap('depart')
                    if mode=='exact':
                        assert b['credits']==0 and b['engineer']['leg']==1 and b['engineer']['escrow']==80
                        assert sum(g['delta'] for g in marks['depart']['crew'])==-80
                    if mode=='short':
                        assert b['flight']['dock']=='haven' and b['credits']==79 and '还差 1 CR' in marks['depart']['message']
    checkend(run)
if __name__=='__main__':capture(*sys.argv[1:])
