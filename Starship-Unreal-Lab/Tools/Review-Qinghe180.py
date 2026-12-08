"""Independent near-r2/far source admission. No author scripts or GPU."""
from pathlib import Path
import importlib.util,json,itertools,collections,datetime
import numpy as np
LAB=Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location('q',LAB/'Tools/Review-Qinghe177.py');q=importlib.util.module_from_spec(s);s.loader.exec_module(q)
ROOT=q.ROOT;OUT=LAB/'Automation/Evidence/QingheAcceptance-20261026'
def run():
    checks=[];rows=[];terrain={};seams=[];packages=[];near=q.h.read(ROOT/'staging-near/manifest.json');fix=q.h.read(ROOT/'staging-near-r2/manifest.json');far=q.h.read(ROOT/'staging-far/manifest.json')
    def check(name,ok,**kw):checks.append(dict(name=name,passed=bool(ok),**kw))
    for folder in ('staging-near','staging-near-r2','staging-far'):packages.append(q.h.verify_package(ROOT/folder))
    for dep in far['dependsOn']:
        folder=ROOT/dep['staging'];check(dep['staging']+' dependency pinned',q.h.sha(folder/'manifest.json')==dep['manifestSha256'] and q.h.sha(folder/'SHA256SUMS.txt')==dep['sha256sumsSha256'])
    for rel,key in [('coordinateContract','coordinateContractSha256'),('productionHandoff','productionHandoffSha256')]:
        for m in (near,fix,far):check(m['deliveryId']+' '+key,q.h.sha(LAB.parent/m[rel])==m[key])
    parts=[(ROOT/'staging-near-r2',p,ROOT/'staging-near') for p in fix['parts']]+[(ROOT/'staging-far',p,ROOT/'staging-far') for p in far['parts']]
    proposals=q.h.read(ROOT/'staging-far/data/collision_proposals.json');mapping=q.h.read(ROOT/'staging-far/data/element-map.json')['lods'];planes={}
    for p in proposals:
        if p['shape']=='convex':
            pts=np.array(p['pointsSiteM']);faces=np.array(p['hullFaces']);tri=pts[faces];n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);length=np.linalg.norm(n,axis=1);n/=length[:,None];d=(n*tri[:,0]).sum(1)
            edges=collections.Counter(tuple(sorted((int(a),int(b)))) for f in faces for a,b in ((f[0],f[1]),(f[1],f[2]),(f[2],f[0])))
            check(p['id']+' closed convex',(length>1e-10).all() and set(edges.values())=={2} and len(set(faces.ravel()))-len(edges)+len(faces)==2 and np.max(pts@n.T-d)<1e-7);planes[p['id']]=(n,d)
        elif p['shape']=='box':
            x=np.array(p['axisX']);z=np.array(p['axisZ']);axes=np.array([x,np.cross(z,x),z]);check(p['id']+' orthonormal positive box',np.allclose(axes@axes.T,np.eye(3),atol=1e-8) and min(p['half'])>0)
    solid=deco=0
    for folder,part,objroot in parts:
        path=folder/part['fbxFile'];assert q.h.sha(path)==part['fbxSha256'];tree=q.parse_fbx(path);objects=next(n for n in tree if n['name']=='Objects');gs=q.children(objects,'Geometry');assert len(gs)==1;g=gs[0]
        v=np.array(q.value(g,'Vertices')).reshape(-1,3);raw=np.array(q.value(g,'PolygonVertexIndex'),int);loops=np.where(raw<0,-raw-1,raw);faces=[];face=[]
        for a,i in zip(raw,loops):
            face.append(int(i))
            if a<0:
                for j in range(1,len(face)-1):faces.append([face[0],face[j],face[j+1]])
                face=[]
        f=np.array(faces);site=v[:,[1,0,2]]*[-1,1,1]+part['pivotSiteM'];tri=site[f];norm=q.attr(g,'LayerElementNormal','Normals','NormalsIndex',3,loops);uv=q.attr(g,'LayerElementUV','UV','UVIndex',2,loops)
        op=objroot/'obj'/path.with_suffix('.obj').name;assert q.h.sha(op)==part['reviewObjSha256'];ov,of=q.obj_geometry(op)
        # OBJ text and FBX float32 vertices encode the same source at different
        # precision. Bound the conversion per coordinate, not by a widened
        # world-space collision tolerance. Native contacts keep their own gate.
        roundoff=np.abs(np.spacing(v.astype(np.float32))).astype(float)*.5+5.1e-6
        site_roundoff=roundoff[:,[1,0,2]]
        objerr=np.abs(tri-ov[of]);conversion_ok=np.all(objerr<=site_roundoff[f])
        check(part['id']+' actual geometry and OBJ triangle identity',len(f)==part['triangleCount'] and len(f)==len(of) and conversion_ok and np.isfinite(v).all() and (np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)>1e-10).all(),maxObjDifferenceM=float(objerr.max()),maxPerCoordinateRoundoffM=float(site_roundoff.max()))
        check(part['id']+' finite normalized normals and UV',np.isfinite(norm).all() and np.isfinite(uv).all() and np.max(np.abs(np.linalg.norm(norm,axis=1)-1))<1e-4)
        mats=[n['props'][1].split('\x00')[0] for n in q.children(objects,'Material')];check(part['id']+' slots and units',mats==part['materialSlots'] and q.propmap(next(x for x in tree if x['name']=='GlobalSettings'))['UnitScaleFactor']==[100.])
        if folder.name=='staging-near-r2':
            old=q.parse_fbx(ROOT/'staging-near'/part['fbxFile']);og=q.children(next(n for n in old if n['name']=='Objects'),'Geometry')[0]
            attrs=lambda gg:[n for n in gg['kids'] if n['name']!='LayerElementNormal']
            check(part['id']+' r2 only changes geometry normals',attrs(g)==attrs(og))
        if part['collisionRole']=='surface':
            colors=q.attr(g,'LayerElementColor','Colors','ColorIndex',4,loops);check(part['id']+' terrain color range and site UV',np.isfinite(colors).all() and colors.min()>=-1e-6 and colors.max()<=1.000001 and np.max(np.abs(uv-site[loops,:2]/10))<.0002)
            boundary=(np.isclose(site[:,0],site[:,0].min(),atol=1e-7,rtol=0)|np.isclose(site[:,0],site[:,0].max(),atol=1e-7,rtol=0)|np.isclose(site[:,1],site[:,1].min(),atol=1e-7,rtol=0)|np.isclose(site[:,1],site[:,1].max(),atol=1e-7,rtol=0));ids=np.where(boundary[loops])[0];record={};consistent=True
            for j in ids:
                i=loops[j];key=tuple(site[i,:2]);value=(site[i],norm[j],colors[j],uv[j])
                if key in record:consistent&=all(np.array_equal(a,b) for a,b in zip(record[key],value))
                else:record[key]=value
            check(part['id']+' all raw edge corners agree without averaging',consistent);terrain[part['id']]=record
        elif part['collisionRole']!='none' and 'River' not in part['id']:
            data=mapping[path.stem];owner=[None]*len(f)
            for e in data['elements']:
                for lo,hi in e['triangleRanges']:
                    for i in range(lo,hi):assert owner[i] is None;owner[i]=e
            assert all(x is not None for x in owner);fail=[]
            for i,(t,e) in enumerate(zip(ov[of],owner)):
                if e['role']=='decoration':deco+=1;continue
                solid+=1;ps=[p for p in proposals if part['id'] in p['partIds'] and p.get('elementId')==e['id']];best=float('inf')
                for p in ps:
                    if p['shape']=='box':err=np.max(np.abs((t-p['centre'])@np.array([p['axisX'],np.cross(p['axisZ'],p['axisX']),p['axisZ']]).T)-p['half'])
                    else:n,d=planes[p['id']];err=np.max(t@n.T-d)
                    best=min(best,float(err))
                if best>2e-6:fail.append(dict(triangle=i,element=e['id'],outsideM=best))
            check(part['id']+' each solid triangle in its own element proxy',not fail,failures=fail)
        rows.append(dict(id=part['id'],vertices=len(v),triangles=len(f),sourceSha256=q.h.sha(path)))
    counts=collections.Counter()
    for (a,A),(b,B) in itertools.combinations(terrain.items(),2):
        shared=A.keys()&B.keys()
        if not shared:continue
        AA=[A[k] for k in shared];BB=[B[k] for k in shared];same=[all(np.array_equal(x[j],y[j]) for x,y in zip(AA,BB)) for j in range(4)]
        an=np.array([x[1] for x in AA]);bn=np.array([x[1] for x in BB]);an/=np.linalg.norm(an,axis=1)[:,None];bn/=np.linalg.norm(bn,axis=1)[:,None];angle=float(np.rad2deg(np.arccos(np.clip((an*bn).sum(1),-1,1))).max())
        neara=any(p['id']==a for p in fix['parts']);nearb=any(p['id']==b for p in fix['parts']);kind='near-near' if neara and nearb else 'near-far' if neara or nearb else 'far-far';counts[kind]+=len(shared)
        check(a+'/'+b+' exact shared boundary',all(same) and angle<=.01)
        seams.append(dict(a=a,b=b,kind=kind,shared=len(shared),bitIdentical=same,maxAngleDeg=angle))
    check('all expected near/far seams present',dict(counts)=={'near-near':526,'near-far':1060,'far-far':4264})
    report=dict(task='MAIN180',passed=all(c['passed'] for c in checks),packages=packages,checks=checks,meshes=rows,seams=seams,sharedCounts=dict(counts),solidTriangles=solid,decorativeTriangles=deco,nativeVerified=False,gpuVerified=False,installed=False)
    out=OUT/('source-main180-'+datetime.datetime.now().strftime('%H%M%S')+'.json');q.h.write(out,report);print(json.dumps(dict(report=str(out),passed=report['passed'],checks=len(checks),failed=[c['name'] for c in checks if not c['passed']],sharedCounts=dict(counts)),ensure_ascii=False))
if __name__=='__main__':run()
