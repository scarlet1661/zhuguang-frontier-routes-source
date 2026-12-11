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
    assert sw['model']==data['model'] and not sw['hits'] and len(sw['poses'])==25
    assert min(r['vertexToDuvetCm'] for r in sw['poses'])>0
    slots=[o['mesh'] for o in read(p/'cooked.json')['audit'] if 'MI_Sway1048' in o['slots']]
    assert len(slots)==1 and slots[0].startswith('SM_Sleep_curtain_')
    exe=sha(root/'client1048/WayfarerCandidate-Win64-Shipping.exe')
    sc,keys,h,f=take('fabric48full',z)
    assert exe==h and len(keys)==len(f)==24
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
