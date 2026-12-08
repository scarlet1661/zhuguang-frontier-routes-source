"""Measure the two exported edges together at the outboard end and in the real stern projection."""
import sys,json
from pathlib import Path
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from site_fit import assembly,site,islands
from K01HullJoints866 import clay

def rail(pack):
    trees=[]
    for key in ('part_02488','part_02484'):
        raw=pack[0][key]
        tri=site.survey.fbx.triangles(raw)
        faces=(raw['V']*[100,-100,100]+pack[1][key])[raw['corners'][tri]]
        names=np.array(raw['slots'])[np.repeat(raw['mat'],raw['sizes']-2)]
        if key=='part_02488':
            labels=islands(faces)
            mask=np.isin(labels,np.unique(labels[(names=='K01_Sage')&(faces[:,:,2].max(1)>330)]))
        else:
            p=faces.mean(1)
            mask=(names=='K01_Ivory')&(p[:,0]<-710)&(p[:,1]>398)&(p[:,2]>194)
        f=faces[mask]
        trees.append(site.survey.BVHTree.FromPolygons(f.reshape(-1,3).tolist(),np.arange(f.size//3).reshape(-1,3).tolist(),all_triangles=True))
    stations=[]
    for y in np.arange(521.25,624.5,1.):
        def h(tree,x):
            return tree.ray_cast((x,y,440.),(0,0,-1))[0]
        def bound(tree,a,b,enter):
            for _ in range(12):
                m=(a+b)/2
                if (h(tree,m) is not None)==enter:b=m
                else:a=m
            return (a+b)/2
        xs=np.arange(-930.,-770.,1.)
        lit=[x for x in xs if h(trees[0],x) is not None]
        assert lit
        g=bound(trees[0],lit[0]-1,lit[0],True)
        wx=max(x for x in xs if h(trees[1],x) is not None)
        w=bound(trees[1],wx,wx+1,False)
        gh=h(trees[0],g+1.)
        wh=h(trees[1],w-.2)
        mid=.5*(w+g)
        diff=(h(trees[0],mid).z-h(trees[1],mid).z) if w-g>.1 else None
        stations.append(dict(y=y,runInCm=round(w-g,2),edgeHeightDeltaCm=round(gh.z-wh.z,2),midOverlapTopClearCm=None if diff is None else round(diff,3)))
    return stations

def main():
    packs=[assembly(),assembly(True)]
    if '--shared-edges' in sys.argv:
        # Vertex and UV splits in exported FBX must not open an old shared
        # position into two different coordinates on the altered skins.
        out={}
        for k in ('part_02484','part_02488'):
            corners=[]
            for parts,piv in packs:
                r=parts[k]
                corners.append((r['V']*[100,-100,100]+piv[k])[r['corners'][site.survey.fbx.triangles(r)]].reshape(-1,3))
            a,b=corners
            unique,ids=np.unique(a,axis=0,return_inverse=True)
            ids=ids.ravel()
            lo=np.full_like(unique,np.inf);hi=np.full_like(unique,-np.inf)
            np.minimum.at(lo,ids,b);np.maximum.at(hi,ids,b)
            out[k]=float(np.linalg.norm(hi-lo,axis=1).max())
        print('max new split on shared positions, cm',out)
        assert max(out.values())<.01,out
        (site.survey.LAB/'Automation/Evidence'/HERE.name/'shared-edge-check.json').write_text(json.dumps(out,indent=2))
        return
    cam=site.survey.measure.Camera('stern')
    rect=(899,525,1002,612)
    groups=[]
    for pack in packs:
        tree,labs=site.survey.make_tree(*pack)
        counts={};hole=0
        for y in range(rect[1],rect[3]):
            for x in range(rect[0],rect[2]):
                hit,_,i,_=tree.ray_cast(Vector(cam.eye),Vector(cam.ray(x+.5,y+.5)))
                if hit is None:hole+=1
                else:
                    k,s,_=labs[i];label=k[-2:]+' '+s
                    counts[label]=counts.get(label,0)+1
        groups.append(dict(misses=hole,visible=counts))
    result={'sternFootprint':groups}
    for key,pack in zip(('before','after'),packs):
        st=rail(pack)
        result[key]=st
        print(key,len(st),'run-in range',min(v['runInCm'] for v in st),max(v['runInCm'] for v in st),
              'median end step',np.median([abs(v['edgeHeightDeltaCm']) for v in st]),'crossings',sum(v['midOverlapTopClearCm'] is not None and v['midOverlapTopClearCm']<0 for v in st))
    out=site.survey.LAB/'Automation/Evidence'/HERE.name
    out.mkdir(parents=True,exist_ok=True)
    (out/'fitted-edges.json').write_text(json.dumps(result,indent=2))
    print(groups)
    if '--clay' in sys.argv:
        review=out/'review';review.mkdir(exist_ok=True)
        target=(-8.7,-5.66,2.85)
        views=[('heel-aft',target,(-1,-.68,.54),3.7),('heel-side',target,(.13,-1,.54),4.15)]
        for tag,pack in zip(('before-','after-'),packs):
            clay.main(pack,review,views=[(tag+k,at,d,w) for k,at,d,w in views],solid=True)
if __name__=='__main__':main()
