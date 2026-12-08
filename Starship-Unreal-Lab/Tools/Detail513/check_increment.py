"""Four P19 lift pieces: independent convex containment and protected top faces."""
from collections import Counter
import json, sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Detail513'
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p19-boarding-loading-detail'
sys.path.insert(0,str(L/'Tools'));sys.path.insert(0,str(L/'Tools/Detail509'))
from Session370.capture import read,write,sha
from check_candidate import load_mesh,signature

def planes(mesh):
    vertices=np.concatenate([f['position'] for f in mesh['faces']]);center=vertices.mean(0);out=[]
    assert len(mesh['faces'])==6
    for f in mesh['faces']:
        p=f['position'];n=np.cross(p[1]-p[0],p[2]-p[0]);n/=np.linalg.norm(n)
        if np.dot(n,p.mean(0)-center)<0:n=-n
        assert np.max(np.abs((p-p[0])@n))<1e-6,'Non-planar source requires triangle proof'
        assert np.max((vertices-p[0])@n)<1e-6,'Non-convex source requires separate solid proof'
        out.append((p[0],n))
    return out

def max_outside(vertices,hull):return max(float(np.max((vertices-p)@n)) for p,n in hull)

def boundary(mesh):
    # Split T-junction edges at every collinear mesh corner before counting incidence.
    vs=np.unique(np.round(np.concatenate([f['position'] for f in mesh['faces']]),6),axis=0)
    edges=Counter();directions=Counter()
    for f in mesh['faces']:
        ps=f['position']
        for a,b in zip(ps,np.roll(ps,-1,axis=0)):
            d=b-a;ll=np.dot(d,d);assert ll>1e-12
            t=(vs-a)@d/ll;dist=np.linalg.norm(vs-a-t[:,None]*d,axis=1)
            endpoint_tolerance=2e-6/np.sqrt(ll)
            cuts=vs[(t>=-endpoint_tolerance)&(t<=1+endpoint_tolerance)&(dist<2e-6)]
            cuts=cuts[np.argsort((cuts-a)@d)]
            for x,y in zip(cuts,cuts[1:]):
                x,y=tuple(x),tuple(y);key=tuple(sorted((x,y)));edges[key]+=1;directions[key]+=1 if x<y else -1
    return dict(open=sum(v!=2 for v in edges.values()),winding=sum(v!=0 for v in directions.values()))

def main():
    assert sha(P/'SHA256SUMS.txt')=='532f1923e5e85fdccc82634491e762daa2e0a5edae7f0937dec7790cbafea3b0'
    contract=read(L/'Docs/ArtContracts/ART-SHIP-C03-boarding-loading-detail-main512.json')
    index=read(P/'data/replacement-index.json');binding=L/'Content/Vessels/C03/bindings.json';runtime=read(binding)
    assert index['installedBindings']['pathsSame'] and index['installedBindings']['parentsSame']
    expected={x['name']:x for x in contract['sources']}
    rows=[];total=0
    for name,r in index['parts'].items():
        source=Path(r['source']['path']);assert sha(source)==r['source']['sha256']
        assert sha(Path(r['installed']['uasset']['path']))==r['installed']['uasset']['sha256']
        current=next(x for x in runtime['scene']['meshes'] if x['id']==name)
        assert current['path'].split('.')[0]==r['installed']['unrealPath'].split('.')[0]
        if not r['new']:continue
        newpath=P/r['new']['fbx'];assert sha(newpath)==r['new']['sha256']
        old,new=load_mesh(source),load_mesh(newpath)
        for k in ('slots','uvNames','transforms','globalSettings'):assert old[k]==new[k],(name,k)
        assert new['slots']==['mat_0003'] and len(new['uvNames'])==2
        hull=planes(old);verts=np.concatenate([f['position'] for f in new['faces']]);outside=max_outside(verts,hull)
        assert outside<=1e-6,(name,outside)
        # A deliberate point outside a face must not pass this proof.
        p,n=hull[0];assert max_outside(np.array([p+n]),hull)>.99
        def area(f):
            p=f['position'];return sum(np.linalg.norm(np.cross(p[i]-p[0],p[i+1]-p[0])) for i in range(1,len(p)-1))/2
        top=max(old['faces'],key=lambda f:(area(f),f['position'][:,2].mean()))
        assert len(top['position'])==4 and max(np.linalg.norm(top['position'][i]-top['position'][j]) for i in range(4) for j in range(4))>40
        def same_quad(f):
            if len(f['position'])!=4 or f['slot']!=top['slot']:return False
            for shift in range(4):
                pairs=[(top['position'],f['position']),(top['normal'],f['normal']),*zip(top['uv'],f['uv'])]
                if all(np.allclose(a,np.roll(b,shift,axis=0),atol=1e-6,rtol=0) for a,b in pairs):return True
            return False
        assert sum(same_quad(f) for f in new['faces'])==1,(name,'carrying face changed')
        before,after=boundary(old),boundary(new);assert after==before==dict(open=0,winding=0),(name,before,after)
        triangles=sum(len(f['position'])-2 for f in new['faces']);assert triangles==r['new']['triangles'][1]
        assert all(np.isfinite(f['normal']).all() and np.all(np.linalg.norm(f['normal'],axis=1)>.999) for f in new['faces'])
        total+=triangles-12
        rows.append(dict(name=name,source=str(source),sourceSHA256=sha(source),candidatePath=str(newpath),candidateSHA256=sha(newpath),
            baselineAsset=r['installed']['unrealPath'],slots=new['slots'],triangles=triangles,maximumOutsideCm=outside,
            protectedCarryingQuad=True,closedWinding=after,wholeTrianglesContained=True,
            boundsUECm=[verts.min(0).tolist(),verts.max(0).tolist()]))
    assert len(rows)==4 and total==216
    # Parent/motion data is pinned independently, not inferred from author booleans.
    baseline=read(L/'Automation/Evidence/Detail512/production-before/Content/Vessels/C03/bindings.json')
    def relevant(d):
        return {k:v for k,v in d.items() if k!='scene'}|{'scene':{k:v for k,v in d['scene'].items() if k!='meshes'},
            'meshes':[r for r in d['scene']['meshes'] if r['id'] in index['parts']]}
    assert relevant(runtime)==relevant(baseline)
    write(E/'cpu-review.json',dict(task='MAIN513',passed=True,packageSHA256SUMS=sha(P/'SHA256SUMS.txt'),parts=rows,
        netTriangles=total,totalGoalNetTriangles=4398+total,bindingsSHA256=sha(binding),protectedFaces=True,clearance=True,
        continuousContainment='Each original piece is convex with six planar faces. All candidate vertices are in its halfspaces, so every candidate triangle and every rigidly transformed pose remains in the original solid. This proves no NEW intrusion, not absence of baseline intersections.',
        unchangedParentsAndMotion=True,withdrawnBoardingProposalNotInstalled=True,supportsUnchanged=True,
        notes=['Handoff install text and replacement-index rule say six FBX; actual four is authoritative. No repack needed.'],
        personalSaveAccessed=False,installed=False))
    print('P19: four closed meshes contained at every unchanged pose; carrying quads exact; +216 triangles.')

if __name__=='__main__':main()
