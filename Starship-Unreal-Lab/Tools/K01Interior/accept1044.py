"""Check the two mirrored junctions, preserving the meal and door clearances."""
import json,sys
from accept1043 import assembly, root, read, base, pair

def main(z):
    prev=base+'19B22C21C22DEF23'
    assert z==prev+'E24B'
    result=assembly(z)
    src=read(root/(prev+'E24A')/'changes.json')
    changes=read(root/z/'changes.json')
    assert changes['serving']==src['serving']
    assert changes['diningLibrary']==src['diningLibrary']
    a,b=src['passageLibrary'],changes['passageLibrary']
    assert a['sha256']==b['sha256'] and b['count']==66
    assert b['addedTriangles']==5980
    items=[r for r in changes['changes'] if r.get('revision')=='24B']
    assert len(items)==4
    for finish,minEdge in [('Satin1033',90),('mat_0234',0)]:
        rows=[r for r in items if r['finish']==finish]
        assert len(rows)==2
        neg,pos=sorted(rows,key=lambda r:r['boundsMin'][1])
        assert abs(neg['boundsMax'][1]+pos['boundsMin'][1])<.001
        if minEdge: assert pos['boundsMin'][1]>minEdge
    result['tour']=pair('tour20D',prev+'E24A',z,18)
    result['passage']=pair('pass43',prev+'D24A',z,10)
    result['revisions']=items
    result['serving']=changes['serving']
    (root/z/'acceptance1044.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(z,result['objects'],result['triangles'],len(items),28)

if __name__=='__main__':main(sys.argv[1])
