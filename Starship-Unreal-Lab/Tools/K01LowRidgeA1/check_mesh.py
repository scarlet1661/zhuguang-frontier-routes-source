"""Compare the two exported hull surfaces and the genuine equipment footprints."""
import json
from pathlib import Path
import sys
import numpy as np

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-port-section-p0/source'))
import k1_fbx

KEY='part_02484'
ROOT=LAB/'Automation/Evidence/K01LowRidgeA1/model'
EVID=LAB/'Automation/Evidence/K01FacetedShell828'
R2='--r2' in sys.argv
R3='--r3' in sys.argv
if R2:
    ROOT=ROOT.with_name('model-r2')
elif R3:
    ROOT=ROOT.with_name('model-r3')


class Roof:
    def __init__(self, mesh, pivot):
        vertices=mesh['V']*[100,-100,100]+pivot
        triangles=vertices[mesh['corners'][k1_fbx.triangles(mesh)]]
        a,b,c=triangles[:,0],triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0]
        d=b[:,0]*c[:,1]-b[:,1]*c[:,0]
        ids=np.flatnonzero((abs(d)>1.e-6)&(triangles[:,:,2].max(1)>220))
        self.a,self.b,self.c,self.d=a[ids],b[ids],c[ids],d[ids]
        self.cells={}
        lo=np.floor(triangles[ids,:,:2].min(1)/40).astype(int)
        hi=np.floor(triangles[ids,:,:2].max(1)/40).astype(int)
        for i,(m,n) in enumerate(zip(lo,hi)):
            for x in range(m[0],n[0]+1):
                for y in range(m[1],n[1]+1):
                    self.cells.setdefault((x,y),[]).append(i)

    def hit(self,x,y):
        ii=self.cells.get((int(np.floor(x/40)),int(np.floor(y/40))))
        if ii is None:
            return None
        a,b,c,d=self.a[ii],self.b[ii],self.c[ii],self.d[ii]
        u=((x-a[:,0])*c[:,1]-(y-a[:,1])*c[:,0])/d
        v=(b[:,0]*(y-a[:,1])-b[:,1]*(x-a[:,0]))/d
        valid=(u>=-1.e-6)&(v>=-1.e-6)&(u+v<=1.000001)
        return float((a[:,2]+u*b[:,2]+v*c[:,2])[valid].max()) if np.any(valid) else None


def main():
    meta=json.loads((ROOT/'geometry.json').read_bytes())['parts'][KEY]
    paths=[EVID/'stern-r1/fbx/part_02484.fbx',ROOT/'fbx/part_02484.fbx']
    before,after=[k1_fbx.batch_models(p)[KEY] for p in paths]
    assert before['slots']==after['slots'] and list(before['UV'])==list(after['UV'])
    old,new=[Roof(m,meta['pivot']) for m in (before,after)]
    def delta(x,y):
        a,b=old.hit(x,y),new.hit(x,y)
        assert (a is None)==(b is None),(x,y,a,b)
        return None if a is None else b-a
    def area(x0,x1,y0,y1,dx,dy):
        vals=[delta(x,y) for x in np.arange(x0,x1+.001,dx) for y in np.arange(y0,y1+.001,dy)]
        values=[v for v in vals if v is not None]
        return {'samples':len(values),'maxAbsShiftCm':round(max(map(abs,values)),6)}
    grille=k1_fbx.batch_models(EVID/'roof/fbx/part_02467.fbx')['part_02467']
    gdata=json.loads((EVID/'roof/geometry.json').read_bytes())['parts']['part_02467']
    verts=grille['V']*[100,-100,100]+gdata['pivot']
    tris=verts[grille['corners'][k1_fbx.triangles(grille)]]
    sites=np.vstack([verts[:,:2],tris[:,:,:2].mean(1)])
    gdelta=[delta(*p) for p in sites]
    checks={
        'aftGrilleApronAndHemActualFBX':{'samples':len(gdelta),'maxAbsShiftCm':round(max(map(abs,gdelta)),6)},
        'turretBaseBoundingSquare':area(-385.5859,-214.4141,-85.5859,85.5859,4,4),
        'existingForeSpineRail':area(-100,400,-45,45,10,5),
        'cockpitJoint':area(658.1,659.9,-200,200,.5,5),
    }
    for key,item in checks.items():
        assert item['maxAbsShiftCm']<.002,(key,item)
    symmetry=[];changes=[]
    for x in np.arange(-1142.3,660,11.17):
        for y in np.arange(1.27,360,7.39):
            left,right=delta(x,-y),delta(x,y)
            if left is not None and right is not None:
                changes.extend([left,right])
                symmetry.append(abs(left-right))
    assert max(symmetry)<.003,max(symmetry)
    if R3:
        assert min(changes)>-22 and max(changes)<=23.005
    else:
        assert min(changes)>=(-.001 if R2 else -4.005) and max(changes)<=(29.005 if R2 else 21.005)
    # The individual vanes remain out in the open from the ordinary stern
    # camera. Check rays up to each vane's forward/top edge against the entire
    # hull before and after, using the fixed installed louver positions.
    all_hits={}
    eye=np.array([-3000,2100,1000])
    for model,m in [('base',before),('sample',after)]:
        v=m['V']*[100,-100,100]+meta['pivot']; tri=v[m['corners'][k1_fbx.triangles(m)]]
        a,u,w=tri[:,0],tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]
        mask=[]
        for x in [-992.,-965.,-938.,-911.,-884.]:
            for y in [-80.,0.,80.]:
                vec=np.array([x-2.,y,380.1])-eye
                p=np.cross(vec,w);den=np.einsum('ij,ij->i',u,p)
                direction=np.where(abs(den)>1.e-7,den,1)
                t=eye-a;v1=np.einsum('ij,ij->i',p,t)/direction
                q=np.cross(t,u);v2=q@vec/direction
                dist=np.einsum('ij,ij->i',w,q)/direction
                mask.append(bool(np.any((abs(den)>1.e-7)&(v1>=0)&(v2>=0)&(v1+v2<=1)&(dist>=0)&(dist<.99998))))
        all_hits[model]=mask
    assert not any(all_hits['base']) and not any(all_hits['sample']),all_hits
    mats=dict(zip(after['slots'],map(int,np.bincount(after['mat'],minlength=len(after['slots'])))))
    report=dict(checkedAgainst=paths[0].as_posix(),equipment=checks,
                leftRightPairs=len(symmetry),maximumMirroredDeltaErrorCm=round(max(symmetry),7),
                sternViewGrilleRays={'eyeCm':eye.tolist(),'points':len(all_hits['base']),
                                    'baseBlocked':sum(all_hits['base']),'candidateBlocked':sum(all_hits['sample'])},
                roofHeightSamplesChangingOverOneCm=sum(abs(x)>1 for x in changes),
                sampledDeltaCm=[round(min(changes),5),round(max(changes),5)],sections=mats)
    if R3:
        g=json.loads((ROOT/'geometry.json').read_bytes())['sternSlope']
        origin=np.array(meta['pivot'])
        corners=k1_fbx.triangles(after)
        triangles=(after['V']*[100,-100,100]+origin)[after['corners'][corners]]
        px,py,pz=triangles.transpose(2,0,1)
        z=g['zAnchorCm']+g['tangentDzDx']*(px-g['xAnchorCm'])+np.maximum(0,abs(py)-g['halfWidthCm'])*g['returnDzDy']
        slope=(abs(pz-z).max(1)<.00022)&(px.max(1)<-1007)
        centre=slope&(abs(py).max(1)<g['halfWidthCm']+.001)
        faces=triangles[centre]
        ar=np.linalg.norm(np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0]),axis=1)/2
        nn=after['N'][corners[centre]]*[1,-1,1]
        nn/=np.linalg.norm(nn,axis=2,keepdims=True)
        axis=np.array([-g['tangentDzDx'],0.,1]);axis/=np.linalg.norm(axis)
        cosine=nn@axis
        # Geometric triangles tessellate the one visible sheet (all
        # nondegenerate central facets use the same shading normal).
        large=ar>.1
        deviation=np.degrees(np.arccos(np.clip(cosine[large].min(),-1,1)))
        assert ar.sum()>39000 and deviation<.1,(ar.sum(),deviation)
        extent=triangles[slope]
        bounds=[extent.min((0,1)),extent.max((0,1))]
        parts=json.loads((LAB/'SourceData/import-manifest.json').read_bytes())['parts']
        overlapping=[r['id'] for r in parts if r['kind']=='visual' and r['id']!=KEY
                     and np.all(np.asarray(r['boundsMax'])>=bounds[0])
                     and np.all(np.asarray(r['boundsMin'])<=bounds[1])]
        assert not overlapping,overlapping
        report['onePieceSternSlope']=dict(centralAreaM2=round(ar.sum()/10000,5),actualNormalMaxAngleDeg=round(deviation,4),
            maximumVerticalPlanarityErrorCm=round(abs(pz[centre]-z[centre]).max(),7),
            modifiedSlopeBounds=[v.round(4).tolist() for v in bounds],otherManifestMeshesTouchingThatBox=overlapping)
    (ROOT/'fit-check.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report))

if __name__=='__main__':
    main()
