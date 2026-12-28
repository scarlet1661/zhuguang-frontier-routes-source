"""Use the old 0 CR arrival, two ordinary bores and a third uncommitted selection.
No pointer or keyboard injection outside the offscreen client's own test harness.
"""
from onramp_trial346 import BASE,active,has,economy
from bay_trial306 import board,Dealer,Cockpit,OUT,SLOT,load
import hashlib,uuid,sys,json,shutil,re

def trial(tag):
    assert __debug__ and tag=="crossing371"
    key='sleeve'+tag[8:]+'-'+uuid.uuid4().hex[:6]
    print(key,flush=True)
    origin=OUT/'tests'/'desk189-e84d1c'/'prospector.json'
    assert origin.resolve()==origin and hashlib.sha256(origin.read_bytes()).hexdigest()==BASE
    run=Cockpit(tag,key,key,720,3,timeout=204)
    target=run.user/SLOT
    assert not any(run.user.iterdir()) and target.resolve()==target and target.is_relative_to(run.user)
    target.parent.mkdir(parents=True)
    shutil.copyfile(origin,target)
    with run as c:
        t=Dealer(c)
        records=[]
        def record(name,pic=False):
            s=c.action('state')
            e=economy(s)
            row=dict(label=name,buttons=active(s),words=s['words'],port=s['dock'],money=s['credits'],
                     tray=e.get('survey_tray'),box=e.get('strata'),assay=e.get('assay'),
                     receipts=[i for i in e['ledger']if i['kind'] in ('assay_ping','assay_work','field_action')])
            records.append(row)
            (c.target/'field371.json').write_text(json.dumps(dict(rows=records,source=BASE),ensure_ascii=False),encoding='utf8')
            print(name, [r for r in row['words'] if any(j in r for j in ('可作对照','与主样同岩','样品匣','可留主样'))][:6],flush=True)
            if pic:t.photo(name)
            assert s['dock']=='belt_mine' and s['stage']=='available' and not s['save'],s['message']
            assert s['credits']==sum(x['delta']for x in e['ledger'])==0
            return row
        def step(label,name,pic=False):
            t.press(label,.52)
            return record(name,pic)
        def bore(site):
            step('取芯',site+'-probe')
            t.wait(lambda s:has(s,'分析样芯'),'read sample',26)
            sample=step('分析样芯',site+'-result')
            assert sample['assay']['phase']==2 and sample['assay']['line']==4
            assert all(any(lbl.startswith(act) for lbl in sample['buttons']) for act in ('卖断资料','分成开采','留作科研样本'))
            return step('留作科研样本',site+'-confirm')
        try:
            board(c,t)
            step('勘探采掘','belt')
            start=step('A07','primary',True)
            assert not start['box'] and not start['tray']
            first=bore('A07')
            assert any(x.startswith('封存主样') and '放弃 A07 采权' in x for x in first['buttons'])
            stowed=step('封存主样','single')
            one=stowed['box']['first_core']
            assert one==dict(id=1,rock=0,trace=4,face=0)
            step('换采点','again')
            control=step('B03','control',True)
            assert control['box']==stowed['box'] and control['receipts']==stowed['receipts']
            step('航行','helm')
            chart=step('航线与船务','chart',True)
            assert chart['box']==stowed['box'] and chart['receipts']==stowed['receipts']
            c.key('Escape');t.pause(.64)
            if not any(a['text'].startswith('勘探采掘') for a in t.buttons()):t.press('靠港',.66)
            step('勘探采掘','belt-again')
            z=step('B03','choice')
            assert z['receipts']==control['receipts'] and z['tray']==control['tray']
            second=bore('B03')
            assert any(x.startswith('封存对照样') and '放弃 B03 采权' in x for x in second['buttons'])
            joined=step('封存对照样','joined')
            after=joined['box']
            assert after['first_core']==one and after['control']==dict(id=2,rock=1,trace=4,face=0)
            assert not after['ready'] and not after['result'] and not any(a.startswith('封存')for a in joined['buttons'])
            assert [x['picked']for x in joined['receipts']if x['kind']=='field_action']==[1,2]
            step('勘探采掘','with-pair')
            full=step('C00','full',True)
            assert full['receipts']==joined['receipts'] and full['box']==after and full['tray']==joined['tray']
            assert any(a.startswith('取芯')for a in full['buttons'])
            assert '样品匣已满' in ' '.join(full['words'])
        except BaseException:
            if c.p.poll() is None:
                row=record('failure',True)
                print(row['buttons'][-14:],flush=True)
            raise
    end=load(run.target/'end.json')
    assert not end['exit'] and end['requested']==end['ack'] and not end['closeTimeout']
    assert json.loads(load(target)['payload'])['economy']['strata']==after
    assert hashlib.sha256(origin.read_bytes()).hexdigest()==BASE
    print(key,'ok',end['ack'],flush=True)
if __name__=='__main__':trial(*sys.argv[1:])