"""Navigate only the outer belt and inspect an existing pending E04 vs held B03.
No route confirmation, new drilling or synthetic writes into the campaign.
"""
from onramp_trial346 import economy
from bay_trial306 import board,Dealer,Cockpit,OUT,SLOT,load
import hashlib,uuid,sys,json,shutil

SOURCE='54873ff5272b8d13da75b574d7942678e331867730c6ae82ab9a7717d6ac0ffc'
def check(tag):
    assert __debug__ and tag=='crossing371'
    key='samplemap371-'+uuid.uuid4().hex[:6]
    print(key,flush=True)
    src=OUT/'tests/field197-bc9244/pair.json'
    assert src.resolve()==src and hashlib.sha256(src.read_bytes()).hexdigest()==SOURCE
    old=json.loads(load(src)['payload'])
    run=Cockpit(tag,key,key,720,3,timeout=123)
    target=run.user/SLOT
    assert not any(run.user.iterdir()) and target.resolve()==target and target.is_relative_to(run.user)
    target.parent.mkdir(parents=True)
    shutil.copyfile(src,target)
    with run as c:
        t=Dealer(c)
        board(c,t)
        t.press('航行',.51)
        t.press('航线与船务',.57)
        rows=[]
        def snap():
            s=c.action('state')
            assert '航线与船务' in s['words'] and s['stage']=='available'
            assert s['dock']=='belt_mine' and s['credits']==old['credits']==575 and not s['save']
            e=economy(s)
            rows.append(dict(words=s['words'],dock=s['dock'],credits=s['credits'],to=s['to'],
                             menu=[[b['i'],b['x'],b['y']] for b in s['menu'] if b['on'] and not b['text']],
                             box=e.get('strata'),assay=e.get('assay'),tray=e.get('survey_tray'),ledger=e['ledger']))
            (c.target/'map371.json').write_text(json.dumps(dict(source=SOURCE,rows=rows),ensure_ascii=False),encoding='utf8')
            print(s['words'][:7],rows[-1]['menu'],flush=True)
            return rows[-1]
        def tap(entry):
            assert entry in rows[-1]['menu'] and entry[2]>174
            c.action('click','',index=entry[0])
            t.pause(.55)
            return snap()
        overview=snap()
        # Rightmost marker at default camera = outer mining belt.
        points=[b for b in overview['menu']if b[2]>174]
        assert len(points)==8
        local=tap(max(points,key=lambda b:b[1]))
        assert len(local['menu'])==8
        # Ordered from the catalogue. In local space: outer hub, mine, silent relay.
        at=tap(local['menu'][2])
        t.photo('selected')
        assert '砾环采掘点' in at['words'] and any('可作对照' in x and 'E04' in x for x in at['words'])
        assert all(all(row[k]==overview[k] for k in ('to','box','tray','assay','ledger')) for row in rows)
        assert at['box']['first_core']==dict(rock=1,face=0,trace=3,id=2)
        assert at['box']['revision']==3 and at['box']['journal']==1 and not at['box']['control']['id']
        assert all(at[a]==old['economy'][b] for a,b in
                   [('box','strata'),('tray','survey_tray'),('ledger','ledger'),('assay','assay')])
    end=load(run.target/'end.json')
    assert not end['exit'] and end['requested']==end['ack'] and not end['closeTimeout']
    assert hashlib.sha256(src.read_bytes()).hexdigest()==SOURCE
    print(key,'ok',end['ack'])
if __name__=='__main__':check(*sys.argv[1:])