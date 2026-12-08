"""Check the neutral, parked T2 against the three private K-01 roof revisions in ship cm."""
import hashlib
import json
from pathlib import Path
import re
import sys

import numpy as np

LAB=Path(__file__).resolve().parents[3]
TOOLS=LAB/'Tools'; EV=LAB/'Automation/Evidence'; OUT=EV/'K01RoofTurret841Scope/geometry'
sys.path.insert(0,str(TOOLS/'TL26Survey'))
from measure import native_function
sys.path.insert(0,str(LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-port-section-p0/source'))
import k1_fbx

KEY='part_02484'
read=lambda path: json.loads(path.read_bytes())
digest=lambda path: hashlib.sha256(path.read_bytes()).hexdigest()


def turret():
    top=EV/'Turret250-20261030'; mesh_path=Path(read(top/'native-run.json')['evidence'])
    socket_equivalence=Path(read(EV/'Deliveries251-20261030/native-run.json')['evidence'])/'reload-result.json'
    verify=read(socket_equivalence)
    assert any(c['name']=='LOD0 geometry UV normals material buffers exactly preserved' and c['passed'] for c in verify['checks'])
    assert read(top/'native-buffer-review.json')['passed']
    cpp=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerInterceptor317.inl'
    code=cpp.read_text('utf8'); lines=[s for s in code.splitlines() if 'Add(TEXT("/Game/Turret' in s];assert len(lines)==5
    names=['base_T2','yaw','arm','carrier','barrels']; transforms=[]; meshes={}; angle0=[0.,0.,0.]
    relative=[]
    for line,name in zip(lines,names,strict=True):
        local=[0.,0.,0.] if 'FVector::ZeroVector' in line else list(map(float,re.search(r'FVector\(([-\d.,]+)\)',line).group(1).split(',')))
        assert 'SM_K01Def_'+name in line
        relative.append(local);offset=np.array(relative).sum(0);transforms.append(dict(part=name,local=local,ship=offset.tolist(),rotation=angle0))
        source=mesh_path/('reload-SM_K01Def_'+name+'_LOD0-render.json');buf=read(source)
        meshes[name]=np.ascontiguousarray((np.asarray(buf['verticesCm'])+offset)[np.asarray(buf['triangles']).reshape(-1,3)])
    return meshes,transforms,dict(turretBuffers=str(mesh_path.relative_to(LAB)),barrelGeometryEquality=str(socket_equivalence.relative_to(LAB)),runtime=str(cpp.relative_to(LAB)),runtimeSHA256=digest(cpp))


def roof(folder):
    spec=read(folder/'manifest.json')['parts'][KEY];source=folder/spec['fbx'];assert digest(source)==spec['sha256']
    m=k1_fbx.batch_models(source,{KEY})[KEY]
    pos=m['V']*[100.,-100.,100.]+spec['pivot'];tris=pos[m['corners'][k1_fbx.triangles(m)]]
    assert len(tris)==spec['triangles']
    return np.ascontiguousarray(tris),spec


def height(tris,xs,ys,take_top):
    """Project actual triangle interiors onto a 1 cm grid. Keep the roof top or plinth underside."""
    field=np.full((len(ys),len(xs)),-np.inf if take_top else np.inf)
    for a,b,c in tris:
        xmin,ymin=np.min([a[:2],b[:2],c[:2]],axis=0);xmax,ymax=np.max([a[:2],b[:2],c[:2]],axis=0)
        left,right=np.searchsorted(xs,[xmin-1.e-6,xmax+1.e-6]);bottom,top=np.searchsorted(ys,[ymin-1.e-6,ymax+1.e-6])
        if left==right or top==bottom:continue
        e,g=b-a,c-a;den=e[0]*g[1]-g[0]*e[1]
        if abs(den)<1.e-9:continue
        x=xs[None,left:right]-a[0];y=ys[bottom:top,None]-a[1]
        u=(x*g[1]-y*g[0])/den;v=(y*e[0]-x*e[1])/den
        valid=(u>=-1.e-8)&(v>=-1.e-8)&(u+v<=1.00000001);z=a[2]+u*e[2]+v*g[2]
        data=field[bottom:top,left:right];op=np.maximum if take_top else np.minimum
        data[:]=np.where(valid,op(data,z),data)
    return field


def main():
    meshes,pivots,inputs=turret();distance=native_function()
    baseline,spec839=roof(TOOLS/'K01Roof839/model')
    labels=np.full(len(baseline),'deck',dtype='<U56')
    for name,span in spec839['features'].items():
        i=span['firstTriangle'];labels[i:i+span['triangles']]=name
    keep=~(np.char.find(labels,' 08 ')>=0)
    source_before,_=roof(TOOLS/'K01Cowl835/model')
    reports={};base=meshes['base_T2'];x0,y0=base.min((0,1))[:2];x1,y1=base.max((0,1))[:2]
    xs=np.arange(np.ceil(x0),x1,1.);ys=np.arange(np.ceil(y0),y1,1.);base_height=height(base,xs,ys,False)
    clean_eye=((-300.,0.),(-360.,0.),(-240.,0.),(-300.,60.),(-300.,-60.))
    for version in ('baseline835','839','840','840r1'):
        if version=='baseline835':faces=source_before; names=np.full(len(faces),'deck',dtype='<U56');sha=spec839['baseSHA256'] if 'baseSHA256' in spec839 else digest(TOOLS/'K01Cowl835/model/part_02484.fbx')
        elif version=='839':faces=baseline;names=labels;sha=spec839['sha256']
        else:
            faces,spec=roof(TOOLS/f'K01Roof{version}/model');sha=spec['sha256']; names=np.full(len(faces),'deck',dtype='<U56'); k=int(keep.sum());names[:k]=labels[keep]
            assert np.allclose(faces[:k],baseline[keep],atol=1.e-6,rtol=0)
            for name,span in spec['features'].items():
                start=span['firstTriangle'];names[start:start+span['triangles']]=name
        visible={}
        if version!='baseline835':
            for zone in ('07','08'):
                for side in ('port','starboard'):
                    selected=np.char.startswith(names,side+' '+zone+' '); subset=faces[selected]; group_names=names[selected]
                    for part,mesh in meshes.items():
                        d,i,j=distance(mesh,subset)
                        visible.setdefault(part,{})[side+zone]=dict(distanceCm=round(d,5),feature=str(group_names[j]),turretTri=i,roofGroupTri=j,overlapOrContact=bool(d<1.e-5))
        # The old and current cumulative skins, including both vents and covers, at the footprint.
        locally=(faces.min(1)[:,0]<=x1+12)&(faces.max(1)[:,0]>=x0-12)&(faces.min(1)[:,1]<=y1+12)&(faces.max(1)[:,1]>=y0-12)&(faces.max(1)[:,2]>=base.min((0,1))[2]-14)
        skin=faces[locally]; d,i,j=distance(base,skin); support_height=height(skin,xs,ys,True)
        valid=np.isfinite(base_height)&np.isfinite(support_height);deltas=np.full_like(base_height,np.nan);deltas[valid]=base_height[valid]-support_height[valid]
        def sample(iy,ix):
            return dict(x=float(xs[ix]),y=float(ys[iy]),roofZ=float(support_height[iy,ix]),plinthBottomZ=float(base_height[iy,ix]),verticalGapCm=float(deltas[iy,ix]))
        samples=[sample(np.searchsorted(ys,y),np.searchsorted(xs,x)) for x,y in clean_eye]
        reports[version]=dict(roofSHA256=sha,geometryByPiece=visible,baseToLocalHull=dict(nearestSurfaceCm=d,closestRoofGroup=str(names[locally][j]),pairsTouchingOrCrossing=bool(d<1.e-5),gridStepCm=1,gridCount=int(valid.sum()),interpenetratingGridPoints=int((deltas[valid]<-.001).sum()),missingRoofUnderBase=int((np.isfinite(base_height)&~np.isfinite(support_height)).sum()),minVertical=sample(*np.unravel_index(np.nanargmin(deltas),deltas.shape)),maxVertical=sample(*np.unravel_index(np.nanargmax(deltas),deltas.shape)),meanVerticalCm=float(np.mean(deltas[valid])),selectedSamples=samples))
    # Independent broad-phase on the other visual ship parts to identify any alternative support near the plate.
    lo=base.min((0,1));hi=base.max((0,1)); parts=read(LAB/'SourceData/import-manifest.json')['parts']; candidates=[]
    for row in parts:
        if row['kind']!='visual':continue
        box_d=float(np.linalg.norm(np.maximum(0,np.maximum(np.array(row['boundsMin'])-hi,lo-np.array(row['boundsMax'])))))
        candidates.append((box_d,row['id'],row['sourcePath']))
    near=sorted(candidates)[:8]
    result=dict(units='ship cm',pose='docked, yaw/pitch 0°, no simulation',inputs=inputs,relativeTransforms=pivots,meshTriangles={k:len(v) for k,v in meshes.items()},roofSource='verified FBX meshes with the native-reopened section counts, axis witnesses and pivots; not a UE render-buffer dump of the roof',priorFixtureEvidence='Automation/Evidence/K01Roof839/review/fixture-clearance.json',meshManifestNearbyAabbLowerBounds=near,versions=reports)
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'roof-mount-geometry.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    for ver,r in reports.items():
        m=r['baseToLocalHull'];print(ver,m['nearestSurfaceCm'],m['minVertical']['verticalGapCm'],m['maxVertical']['verticalGapCm'],r['geometryByPiece'].get('base_T2', {}),flush=True)


if __name__=='__main__':main()
