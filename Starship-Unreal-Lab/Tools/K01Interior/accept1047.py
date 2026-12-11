"""Check H22 fitted replacement against H25B real frames, retaining the rest of the assembly."""
from accept1043 import assembly,root,read,pair,base,sha
import json,sys

def check(z):
    src=base+'19B22C21C22DEF23E24B25AB'
    p=root/z
    data=assembly(z)
    a=read(root/src/'changes.json')
    b=read(p/'changes.json')
    lib=b['clothLibrary']
    assert data['objects']==a['parts']+2 and data['triangles']==a['triangleDelta']+89816-73328
    assert lib['count']==5 and len(lib['deleted'])==3 and len(lib['weights'])==3
    assert a['serving']==b['serving'] and a['contactMapping']==b['contactMapping']
    assert {i['object'] for i in a['changes']}-set(lib['deleted'])=={i['object'] for i in b['changes'] if not i['object'].startswith('H22 | ')}
    if '47CD' in z:
        fit=read(p/'cloth-fit.json')
        assert all(r['self']==0 for r in fit.values())
        for k,v in fit.items():
            if 'towel' in k:
                assert v['railHits']==0 and v['minToBarCm']<.03
            else:
                for anchor in ('waist tab','belt back'):
                    assert not v[anchor]['hits'] and v[anchor]['gapCm']<.03
        data['fit']=fit
    assert all(i['sleeveOffsetCm']==(.009 if '47CD' in z else .032) for i in b['changes'] if i['zone']=='Rail towel')
    zones={v['name']:v['triangles'] for v in read(p/'spec.json')['modules']}
    assert 'Roll towel' not in zones and zones['Rail towel']==46316 and zones['Sleep curtain']==43500
    data['folds']=pair('folds47',src,z,10)
    data['room']=pair('tour20D',src,z,18)
    data['cloth']=lib
    data['shapeWeightsDriven']=False
    (p/'acceptance1047.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    print(data['objects'],data['triangles'],data['modules'],28)
if __name__=='__main__':check(sys.argv[1])
