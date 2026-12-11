"""Matched client runs for the serving revision and passage fittings."""
import json,sys
from accept1042 import assembly, root, read, take, sha, base

def pair(tag, before, after, count):
    ref, a, exe, _=take(tag,before)
    actual, b, exe2, frames=take(tag,after)
    assert a==b and len(a)==len(frames)==count
    assert exe==exe2==sha(root/'client1042/WayfarerCandidate-Win64-Shipping.exe')
    return {'before':str(ref.relative_to(root)), 'after':str(actual.relative_to(root)), 'exe':exe,
        'samples':list(frames),'phase':[sha(p/'phase-108.json') for p in (ref,actual)]}

def main(z):
    data=assembly(z)
    prev=base+'19B22C21C22DEF23'
    serving='23E' in z
    passage='24A' in z
    before=prev+('D' if passage else 'C')
    info=read(root/z/'changes.json')
    if serving:
        before=prev+'D24A'
        ref=root/('probe43-M02R2-'+base+'19B22C21C22DEF-C02')/'geometry.json'
        assert info['serving']['originalTriangles']==249040 and info['serving']['probeSHA256']==sha(ref)
        assert info['diningLibrary']['kept']==258914 and info['diningLibrary']['replaced']==2732
        assert info['diningLibrary']['count']==29
        assert info['passageLibrary']==read(root/before/'changes.json')['passageLibrary']
        assert next(r for r in read(root/z/'spec.json')['modules'] if r['name']=='DiningFactory9')['triangles']==249040
        assert .004<info['serving']['minGapToBowlCm']<.006
    else:
        assert info['serving']['extraGrains']==316
        assert info['serving']['rim']=='EggWhite825'
        assert info['diningLibrary']['kept']==9874
    data['tour']=pair('tour20D',before,z,18)
    if passage and not serving:
        assert info['passageLibrary']['count']==66
        assert info['passageLibrary']['addedTriangles']==5500
        assert info['serving']==read(root/before/'changes.json')['serving']
        data['passage']=pair('pass43',before,z,10)
        data['newParts']=info['passageLibrary']
    else:
        data['meal']=pair('meal42',prev+'D' if serving else before,z,6)
        data['serving']=info['serving']
    (root/z/'acceptance1043.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    print(z,data['objects'],data['triangles'],data['modules'],len(data['tour']['samples'])+len((data.get('meal') or data.get('passage'))['samples']))

if __name__=='__main__': main(sys.argv[1])

