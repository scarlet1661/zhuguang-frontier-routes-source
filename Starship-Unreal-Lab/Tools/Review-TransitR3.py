"""MAIN185 source-level static engineering handoff, no engine/GPU/art writes."""
from pathlib import Path
import hashlib,json,math,os,re,sys
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1');sys.dont_write_bytecode=True
import numpy as np
LAB=Path(__file__).resolve().parents[1];A=LAB.parent/'Starship-Interior/artifacts/gameplay-art';E=LAB/'Automation/Evidence/TransitR3-20261026';SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
R=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def W(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def hit_indices(t,lo,hi):
    # Triangle/box separating axes: box normals, triangle normal, 9 edge crosses.
    ids=np.flatnonzero(np.all(t.max(1)>=lo,1)&np.all(t.min(1)<=hi,1));v=t[ids]-(lo+hi)/2;half=(hi-lo)/2
    f=np.stack([v[:,1]-v[:,0],v[:,2]-v[:,1],v[:,0]-v[:,2]],1)
    axes=[np.cross(f[:,0],f[:,1])]+[np.cross(f[:,i],b) for i in range(3) for b in np.eye(3)]
    keep=np.ones(len(ids),dtype=bool)
    for axis in axes:
        p=np.einsum('nvc,nc->nv',v,axis);radius=np.abs(axis)@half
        keep&=(p.min(1)<=radius+1e-10)&(p.max(1)>=-radius-1e-10)
    return ids[keep]
def main():
    E.mkdir(parents=True,exist_ok=True);pack=A/'ART-FUT-TRANSIT-01-concept-r3/staging';work=A/'ART-FUT-TRANSIT-01-concept/work'
    T=np.load(work/'k01_tris.npz')['tris'].astype('float64');ob=R(work/'k01.json')['objects'];clear=R(pack/'data/clearance-r3.json')
    assert sum(o['triangles'] for o in ob)==len(T)
    # A crossing triangle with no vertex in box must hit; a bbox-only near miss must not.
    cases=np.array([[[-2,0,0],[2,0,0],[0,2,0]],[[2,0,0],[0,2,0],[2,2,0]],[[2,2,2],[3,2,2],[2,3,2]]],float)
    assert hit_indices(cases,np.array([-.5]*3),np.array([.5]*3)).tolist()==[0]
    ship=R(LAB/'SourceData/ship.json');imp=R(LAB/'SourceData/import-manifest.json');bindings=R(LAB/'SourceData/runtime-bindings.json')
    imported={x['sourceId']:x for x in imp['parts']};bound={x['actor']:x for x in bindings['actors']};parts={x['sourceId']:x for x in ship['parts']};current_names={x['name'] for x in imp['parts']}
    sets={n:[] for n in ('E','authorU','fullReferenceUnion','currentImportMatched')};owners=[];offset=0;excluded=[]
    author_sets=clear['geometrySets']['U'];export_sets=clear['geometrySets']['E'];collections={}
    for i,o in enumerate(ob):
        c=o['collections'][0];n=o['triangles'];ids=np.arange(offset,offset+n);offset+=n;owners.extend([i]*n);collections[c]=collections.get(c,0)+1
        isexport=c in export_sets;isref=c.startswith(('01 Reference','01b Reference','01c Reference'))
        match=re.match(r'(n\d{5}) ',o['name']);sid=match[1] if match else None
        current=bool(sid in imported and imported[sid]['id'] in bound) if sid else o['name'] in current_names
        if isexport:sets['E'].extend(ids)
        if c in author_sets:sets['authorU'].extend(ids)
        if isexport or isref:sets['fullReferenceUnion'].extend(ids)
        if current:sets['currentImportMatched'].extend(ids)
        if isref and c not in author_sets:excluded.append(dict(name=o['name'],collection=c,triangles=n))
    owners=np.array(owners);sets={k:np.array(v,dtype=int) for k,v in sets.items()};measure={}
    for name,c in clear['candidates'].items():
        lo=np.array([c['boxM'][a][0] for a in 'xyz']);hi=np.array([c['boxM'][a][1] for a in 'xyz']);res={}
        for label,ids in sets.items():
            hits=ids[hit_indices(T[ids],lo,hi)];margin=ids[hit_indices(T[ids],lo-.02,hi+.02)]
            counts={}
            for idx,n in zip(*np.unique(owners[hits],return_counts=True)):counts[ob[int(idx)]['name']]=int(n)
            res[label]=dict(trianglesIntersecting=int(len(hits)),within2cm=int(len(margin)),objects=counts)
        measure[name]=dict(boxBlenderMetres=c['boxM'],boxUnrealCm=dict(min=[lo[1]*100,lo[0]*100,lo[2]*100],max=[hi[1]*100,hi[0]*100,hi[2]*100]),surfaceIntersection=res)
    refs=[]
    for sid in ['n01763','n01894']+['n%05d'%i for i in range(1815,1832)]:
        p=parts[sid];refs.append(dict(sourceId=sid,id=p['id'],path=p['path'],sourceVisible=p['visible'],imported=sid in imported,bound=p['id'] in bound,boundsCm={k:imported[sid][k] for k in ('boundsMin','boundsMax')} if sid in imported else None))
    # Import actor mesh coverage, explicitly not runtime live enumeration.
    wb=R(LAB/'SourceData/RuntimeWorld/bindings.json');wm=R(LAB/'SourceData/RuntimeWorld/import-manifest.json');wn={n['source']:n for n in wb['nodes'] if n.get('source')}
    hangars={}
    for h in wb['hangars']:
        m=np.array(wn[h['root']]['world']).reshape(4,4);center=m[[2,0,1],3]*100
        contacts=[x for x in wm['colliders'] if '/'+h['port']+'/FreightHangar/' in x['sourcePath']]
        out=[]
        for c in contacts:
            low=np.array(c['boundsMin'])-center;high=np.array(c['boundsMax'])-center
            out.append(dict(id=c['id'],sourceId=c['sourceId'],min=low.tolist(),max=high.tolist()))
        underneath=[x for x in out if x['min'][0]<=0<=x['max'][0] and x['min'][1]<=0<=x['max'][1] and x['max'][2]<=-163.49]
        above=[x for x in out if x['max'][0]>=-1243 and x['min'][0]<=1067.8 and x['max'][1]>=-641.972 and x['min'][1]<=641.971 and x['min'][2]>411.286]
        floor=max(x['max'][2] for x in underneath);ceiling=min(x['min'][2] for x in above)
        hangars[h['port']]=dict(rootSource=h['root'],rootWorldCm=center.tolist(),contactsLocalCm=out,floorAtBerthOriginCm=floor,lowestOverheadContactInCurrentHullFootprintCm=ceiling,staticHeadroomCm=ceiling-floor,scope='imported collider AABBs at berth datum; not whole hangar/gate dynamic traversal clearance')
    current=sets['currentImportMatched'];xy=(-.8,.8,-8.35,-4.95)
    # Exact clip of triangles to the A2 xy footprint; unlike sparse point sampling.
    def clipped_top(tris):
        vals=[]
        for tri in tris:
            if tri[:,0].max()<xy[0] or tri[:,0].min()>xy[1] or tri[:,1].max()<xy[2] or tri[:,1].min()>xy[3]:continue
            poly=list(tri)
            for axis,b,sign in [(0,xy[0],1),(0,xy[1],-1),(1,xy[2],1),(1,xy[3],-1)]:
                prev=poly[-1] if poly else None;nxt=[]
                for point in poly:
                    ap=(prev[axis]-b)*sign>=0;bp=(point[axis]-b)*sign>=0
                    if ap!=bp:nxt.append(prev+(point-prev)*((b-prev[axis])/(point[axis]-prev[axis])))
                    if bp:nxt.append(point)
                    prev=point
                poly=nxt
            if poly:vals.append(max(p[2] for p in poly))
        return max(vals) if vals else None
    top=clipped_top(T[current]);fov=52.;dist=3100.;yaw=-.68;elev=.36
    orbit=[dist*math.cos(yaw)*math.cos(elev),dist*math.sin(yaw)*math.cos(elev),100+dist*math.sin(elev)]
    report=dict(task='MAIN185',scope='CPU source/geometry only; no new Unreal run',candidateDecision='C2 preferred for next concept review, not approved for installation',units='Blender x,y,z metres -> Unreal y,x,z centimetres; ship-relative',geometrySets={k:len(v) for k,v in sets.items()},collections=collections,authorUnionOmittedCollections=sorted(set(x['collection'] for x in excluded)),omittedObjectCount=len(excluded),candidateMeasurements=measure,currentImportReferences=refs,exactCurrentMatchedTopAtA2M=top,exactCurrentMatchedA2fAvailableHeightM=clear['runtimeReference']['surfaceHullCm']['max'][2]/100-top-.02,hangars=hangars,camera=dict(coordinateSystem='Unreal ship-relative cm, forward +X',seatEye=[725,0,187],seatForward=[1,0,0],seatFovDegrees=76,focusFovDegrees=42,orbitCenter=[0,0,100],defaultOrbitEyeCm=orbit,orbitFovDegrees=fov,orbitDistanceRangeCm=[2200,16000],orbitElevationRangeRadians=[-1.25,1.25],collisionSphereRadiusCm=22,collisionSweepCanShortenDistance=True),mechanismContract=bindings['motion'],pending=['D1 deployed boarding/lift lowest point not remeasured here','D2 continuous sweep geometry not exported; source motion contract and prior discrete audit only','D5 no propulsion plume/thermal keepout contract in current runtime sources, cannot certify thermal safety','D7 no service-port/mounting-load semantic contract; cannot label a hull panel an approved repair hatch','GPU visibility percentages not verified; author orthographic figures do not apply to default perspective camera'],sourceHashes={str(p.relative_to(LAB.parent)):sha(p) for p in [LAB/'SourceData/ship.json',LAB/'SourceData/runtime-bindings.json',LAB/'SourceData/import-manifest.json',LAB/'SourceData/RuntimeWorld/import-manifest.json',LAB/'SourceData/RuntimeWorld/bindings.json',SRC/'Private/WayfarerCharacter.cpp',SRC/'Public/WayfarerCharacter.h',SRC/'Private/WayfarerSurfacePort.cpp',SRC/'Private/WayfarerMechanisms.cpp',work/'k01_tris.npz',work/'k01.json']},artInstalled=False,stage6Started=False)
    W(E/'engineering-data.json',report)
    matches=[]
    for o in ob:
        m=re.match(r'(n\d{5}) ',o['name']);sid=m[1] if m else None
        admitted=bool(sid in imported and imported[sid]['id'] in bound) if sid else o['name'] in current_names
        matches.append(dict(referenceObject=o['name'],collection=o['collections'][0],triangles=o['triangles'],sourceId=sid,currentImportedAndBound=admitted,matchMethod='sourceId' if sid else 'name',note='identity match only, not proof that reference geometry equals current native mesh'))
    W(E/'reference-membership.json',dict(objects=matches,scope='explicit reference-to-current-import membership; no ambiguous all-01 union'))
    print(json.dumps(dict(geometrySets=report['geometrySets'],omittedCollections=report['authorUnionOmittedCollections'],omittedObjects=len(excluded),topAtA2=top,A2fHeight=report['exactCurrentMatchedA2fAvailableHeightM'],hits={k:v['surfaceIntersection'] for k,v in measure.items()},hangarCounts={k:len(v['contactsLocalCm']) for k,v in hangars.items()}),ensure_ascii=True))
if __name__=='__main__':main()
