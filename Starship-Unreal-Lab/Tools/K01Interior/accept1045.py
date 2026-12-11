"""Match distance, optics, door poses and compare actual point-of-use maps."""
import json,sys
import numpy as np
from PIL import Image
from accept1043 import assembly,root,read,base,pair,take,sha

def check(z):
    prev=base+'19B22C21C22DEF23E24B'
    data=assembly(z)
    p=root/z
    before=root/prev
    src=read(p/'changes.json')
    ref=read(before/'changes.json')
    assert src['contactMapping']=={'walk':5,'rocker':3,'grip':4}
    assert data['triangles']==ref['triangleDelta'] and data['objects']==ref['parts']
    assert src['serving']==ref['serving']
    for a,b in zip(src['changes'],ref['changes'],strict=True):
        assert a['object']==b['object'] and a.get('triangles')==b.get('triangles')
        for k in ('boundsMin','boundsMax'):
            if k in b:assert np.allclose(a[k],b[k],atol=1e-4,rtol=0)
    data['zoom']=pair('use45',prev,z,11)
    data['walk']=pair('tour20D',prev,z,18)
    for k in ['Basin1032','Coat1035','Walk1045','Touch1045']:
        assert '/Game/K01HabitatNative/MI_'+k in read(p/'spec.json')['materials'].values()
        for ch in ('ORM','Normal','BaseColor'):
            f=p/('T_'+k+'_'+ch+'.png')
            assert f.exists()
            if (before/f.name).exists():assert sha(f)!=sha(before/f.name)
    # Surface control samples. Values describe the textures, not observed screen brightness.
    touch=np.array(Image.open(p/'T_Touch1045_ORM.png'))[:,:,1]
    walk=np.array(Image.open(p/'T_Walk1045_ORM.png'))[:,:,1]
    data['roughness']={k:round(float(r.mean())/255,4) for k,r in {
        'grip':touch[437:577,12:177],'collar':touch[111:165,12:177],
        'aisle':walk[420:620,50:-50],'edge':walk[133:199,50:-50]}.items()}
    r=data['roughness']
    assert r['grip']<r['collar'] and r['aisle']<r['edge']
    q0=take('use45',prev)[0]
    q1=take('use45',z)[0]
    data['meanAbsoluteRGB']={}
    for name in data['zoom']['samples']:
        a,b=[np.asarray(Image.open(q/(name+'.png')).convert('RGB'),dtype='i2') for q in (q0,q1)]
        data['meanAbsoluteRGB'][name]=round(float(np.abs(b-a).mean()),3)
    (p/'acceptance1045.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    print(r,data['meanAbsoluteRGB'])

if __name__=='__main__':check(sys.argv[1])
