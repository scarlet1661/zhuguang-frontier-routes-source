"""Verify loaded shader, client samples, original framing, spatial clearance and recovery."""
import sys,json
from accept1042 import root,read,sha,take,assembly
from PIL import Image
import numpy as np

def check(z):
    p=root/z
    data=assembly(z)
    base=z.split('48B')[0]
    src=root/base
    old,new=[read(d/'changes.json') for d in (src,p)]
    assert {o['object']:o for o in old['changes'] if o['zone']!='Rail towel'}=={o['object']:o for o in new['changes'] if o['zone']!='Rail towel'}
    lay=[r['lay'] for r in new['changes'] if r['zone']=='Rail towel']
    assert len(lay)==2 and 1.4<lay[0]['hemReliefCm']<3
    fit=read(p/'cloth-fit.json')
    assert all(not v['self'] and not v.get('railHits') for v in fit.values())
    assert all(.001 < v['minToBarCm'] < .03 for k,v in fit.items() if 'towel' in k)
    sw=read(p/'swing-check.json')
    pleats='48B3' in z
    assert sw['model']==data['model'] and not sw['hits'] and len(sw['poses'])==(37 if pleats else 25)
    assert min(r['vertexToDuvetCm'] for r in sw['poses'])>0
    slots=[o['mesh'] for o in read(p/'cooked.json')['audit'] if 'MI_Sway1048' in o['slots']]
    assert len(slots)==1 and slots[0].startswith('SM_Sleep_curtain_')
    exe=sha(root/('client1049' if pleats else 'client1048')/'WayfarerCandidate-Win64-Shipping.exe')
    sc,keys,h,f=take('fabric48full',z)
    assert exe==h and len(keys)==len(f)==24
    if pleats:
        assert lay[0]['maxLengthErrorCm']<.01 and read(p/'spec.json')['pleatResponse']
        live={v['axis']:v for v in sw['poses'] if v['tilt']=='live'}
        assert len(live)==12 and live['whole-420']['travelCm']==0
        assert max(max(v['hemSpreadCm']) for v in live.values())>.4
        for k,v in live.items():
            assert v['rate']==[f[k]['rateX'],f[k]['rateY']]
            assert v['rate']==[f[k.replace('whole','hem')]['rateX'],f[k.replace('whole','hem')]['rateY']]
        before=base+'48B2'
        if '48B3R' in z:assert fit['H22 | Rail towel | overlocked selvedges']['maxSeamGapCm']<.003
        for name,n in [('folds47',10),('fabric48full',24),('tour20D48',18)]:
            p0,a,exe0,f0=take(name,before)
            p1,b,exe1,f1=take(name,z)
            assert a==b and len(a)==n and exe0==sha(root/'client1048/WayfarerCandidate-Win64-Shipping.exe') and exe1==exe
            if name=='fabric48full':
                assert all([f0[k][s] for s in ['swingX','swingY']]==[f1[k][s] for s in ['swingX','swingY']] for k in f0)
                changed={}
                for k in f0:
                    a,b=[np.array(Image.open(d/(k+'.png')).convert('RGB'),dtype=np.int16) for d in (p0,p1)]
                    changed[k]=int((np.max(np.abs(a-b),axis=2)>25).sum())
                assert max(changed['hem-000'],changed['hem-420'])<300
                assert max(changed.values())>1500
                data['pleatVsRigidPx25']=changed
    diff={}
    for view in ('whole','hem'):
        assert len({str(k[1:]) for k in keys if k[0].startswith(view+'-')})==1
        def image(tick):return np.array(Image.open(sc/f'{view}-{tick:03d}.png').convert('RGB'),dtype=np.int16)
        orig=image(0)
        def angles(tick):
            item=f[f'{view}-{tick:03d}']
            return item['swingX'],item['swingY']
        assert angles(0)==angles(420)==(0,0)
        assert angles(44)[1]>.06 and angles(88)[0]<-.04 and angles(128)[1]<-.06 and angles(175)[1]>.005
        assert all(np.hypot(v['swingX'],v['swingY'])<np.deg2rad(6.001) for v in f.values())
        for n in (44,88,128,420):
            d=np.max(np.abs(image(n)-orig),axis=2)>25
            diff[f'{view}-{n}']=int(d.sum())
            assert d.sum()<100 if n==420 else d.sum()>1500
            if view=='whole':assert d[:350].sum()<100
    data.update(exe=exe,fit=fit,lay=lay,swing=sw,material=slots,changedPx25=diff,fixture='60Hz speed/heading input, no live pilot',angles={k:[v['swingX'],v['swingY']] for k,v in f.items()})
    for tag,n in [('folds47',10),('tour20D',18)]:
        before,a,oldexe,oldframes=take(tag,base)
        after,b,newexe,frames=take('tour20D48' if tag=='tour20D' else tag,z)
        assert a==b and len(a)==n and newexe==exe
        data[tag]=dict(previous=oldexe,current=newexe,views=list(frames),phase=[sha(t/'phase-108.json') for t in (before,after)])
    (p/'acceptance1048.json').write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding='utf8')
    print(diff,len(keys)+28)
if __name__=='__main__':check(sys.argv[1])
