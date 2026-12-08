"""MAIN187 read-only CPU acceptance: exact package, references, static surfaces and concept rays.
Never launch an engine, edit art, access player saves or the Unity backup.
"""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
import ctypes, hashlib, importlib.util, itertools, json, math, re, sys, traceback
from pathlib import Path
from datetime import datetime
sys.dont_write_bytecode=True
if os.name=='nt':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    assert not ctypes.windll.shell32.IsUserAnAdmin(), 'No elevated token'
import numpy as np
from PIL import Image
LAB=Path(__file__).resolve().parents[1]; ROOT=LAB.parent
ART=ROOT/'Starship-Interior/artifacts/gameplay-art'
PACK=ART/'ART-FUT-TRANSIT-01-concept-r4/staging'
E=LAB/'Automation/Evidence/TransitR4-20261027'
R=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
def W(p,j):p.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def inventory(p,expected):
    assert sha(p/'SHA256SUMS.txt')==expected
    entries={}
    for row in (p/'SHA256SUMS.txt').read_text(encoding='utf-8-sig').splitlines():
        h,n=row.split(maxsplit=1);n=n.lstrip('*');target=(p/n).resolve()
        assert target.is_relative_to(p.resolve()) and n not in entries
        assert sha(target)==h,n
        entries[n]=h
    assert {f.relative_to(p).as_posix() for f in p.rglob('*') if f.is_file()}==set(entries)|{'SHA256SUMS.txt'}
    fl=R(p/'FILELIST.json');assert fl['count']==len(fl['files'])==len(entries)-1
    for f in fl['files']:assert f['sha256']==entries[f['file']] and f['bytes']==(p/f['file']).stat().st_size
    assert {f['file'] for f in fl['files']}==set(entries)-{'FILELIST.json'}
    return entries
def load_module(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def clipped_extreme(tris,ranges,axis,maximum):
    keep=np.ones(len(tris),bool)
    for a,(lo,hi) in ranges.items():keep&=(tris[:,:,a].max(1)>=lo)&(tris[:,:,a].min(1)<=hi)
    vals=[]
    for tri in tris[keep]:
        poly=list(tri)
        for a,(lo,hi) in ranges.items():
            for border,sign in [(lo,1),(hi,-1)]:
                if not poly:break
                prev=poly[-1];nxt=[]
                for point in poly:
                    ap=(prev[a]-border)*sign>=0;bp=(point[a]-border)*sign>=0
                    if ap!=bp:nxt.append(prev+(point-prev)*((border-prev[a])/(point[a]-prev[a])))
                    if bp:nxt.append(point)
                    prev=point
                poly=nxt
        if poly:vals.extend(point[axis] for point in poly)
    return (max(vals) if maximum else min(vals)) if vals else None

def grid_extreme(tris,axes,us,vs,maximum):
    ua,va,wa=axes;result=np.full((len(vs),len(us)),np.nan)
    keep=(tris[:,:,ua].max(1)>=us[0])&(tris[:,:,ua].min(1)<=us[-1])&(tris[:,:,va].max(1)>=vs[0])&(tris[:,:,va].min(1)<=vs[-1])
    for tri in tris[keep]:
        cols=np.where((us>=tri[:,ua].min()-1e-9)&(us<=tri[:,ua].max()+1e-9))[0]
        rows=np.where((vs>=tri[:,va].min()-1e-9)&(vs<=tri[:,va].max()+1e-9))[0]
        if not len(cols) or not len(rows):continue
        u,v=np.meshgrid(us[cols],vs[rows]);a,b,c=tri
        det=(b[va]-c[va])*(a[ua]-c[ua])+(c[ua]-b[ua])*(a[va]-c[va])
        if abs(det)<1e-12:continue
        w0=((b[va]-c[va])*(u-c[ua])+(c[ua]-b[ua])*(v-c[va]))/det
        w1=((c[va]-a[va])*(u-c[ua])+(a[ua]-c[ua])*(v-c[va]))/det;w2=1-w0-w1
        hit=(w0>=-1e-8)&(w1>=-1e-8)&(w2>=-1e-8)
        z=w0*a[wa]+w1*b[wa]+w2*c[wa];ix=np.ix_(rows,cols);old=result[ix]
        take=hit&(~np.isfinite(old)|((z>old) if maximum else (z<old)))
        old[take]=z[take];result[ix]=old
    return result

class RayMesh:
    def __init__(self,tris):self.v=tris[:,0];self.e1=tris[:,1]-tris[:,0];self.e2=tris[:,2]-tris[:,0]
    def hit(self,origin,direction):
        h=np.cross(np.broadcast_to(direction,self.e2.shape),self.e2);det=np.einsum('ij,ij->i',self.e1,h)
        inv=np.divide(1.,det,out=np.zeros_like(det),where=np.abs(det)>1e-10)
        s=origin-self.v;u=inv*np.einsum('ij,ij->i',s,h);q=np.cross(s,self.e1)
        v=inv*(q@direction);t=inv*np.einsum('ij,ij->i',self.e2,q)
        mask=(np.abs(det)>1e-10)&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(t>1e-7)
        ids=np.flatnonzero(mask)
        if not len(ids):return None
        i=int(ids[np.argmin(t[ids])]);return float(t[i]),i
def ray_box(o,d,lo,hi):
    a,b=0.,float('inf')
    for i in range(3):
        if abs(d[i])<1e-12:
            if o[i]<lo[i] or o[i]>hi[i]:return None
            continue
        x,y=sorted([(lo[i]-o[i])/d[i],(hi[i]-o[i])/d[i]]);a=max(a,x);b=min(b,y)
        if b<a:return None
    return a,b

def main():
    E.mkdir(parents=True,exist_ok=False)
    digest='4b6480ff2d7d94e8d355d3113887f8a779b27f1b29cc19eaf059aa49ae431133'
    before=inventory(PACK,digest);assert len(before)==18
    manifest=R(PACK/'manifest.json');clear=R(PACK/'data/clearance-r4.json');persp=R(PACK/'data/perspective-r4.json')
    assert manifest['conceptOnly'] and not manifest['installable'] and not manifest['unrealVerified']
    assert manifest['runtimeKeysStage6'] is None and not manifest['main183ContractChanged'] and not manifest['stage6Started']
    old=LAB/'Automation/Evidence/TransitR3-20261026';eng=R(old/'engineering-data.json')
    work=ART/'ART-FUT-TRANSIT-01-concept/work';deps=[]
    for group,items in manifest['dependencies'].items():
        for name,value in items.items():
            if name=='KestrelExterior.blend':deps.append(dict(name=name,status='protected Unity dependency not read',declared=value));continue
            if isinstance(value,dict):
                p=ART/value['path'].split('/gameplay-art/')[-1]
                inventory(p,value['sha256sumsSha256']);actual=value['sha256sumsSha256']
            else:
                p=(old/name) if group.startswith('Codex') else (Path('C:/Windows/Fonts')/name if name=='msyh.ttc' else ART/name)
                actual=sha(p);assert actual==value,(group,name)
            deps.append(dict(name=name,status='hash-matched',sha256=actual))
    for rel,h in eng['sourceHashes'].items():assert sha(ROOT/rel)==h,rel
    t=np.load(work/'k01_tris.npz')['tris'].astype(float);objects=R(work/'k01.json')['objects']
    imported=R(LAB/'SourceData/import-manifest.json')['parts'];bound={n['actor'] for n in R(LAB/'SourceData/runtime-bindings.json')['actors']}
    sidparts={p['sourceId']:p for p in imported};names={p['name'] for p in imported}
    mb=R(old/'reference-membership.json')['objects'];assert len(objects)==len(mb)
    sets={k:[] for k in ['E','currentImportMatched','fullReferenceUnion','legacyExcluded']};owner=[];offset=0;setobjects={k:0 for k in sets}
    for i,o in enumerate(objects):
        count=o['triangles'];coll=o['collections'][0];match=re.match(r'(n\d{5}) ',o['name']);sid=match[1] if match else None
        current=bool(sid in sidparts and sidparts[sid]['id'] in bound) if sid else o['name'] in names
        assert mb[i]['referenceObject']==o['name'] and mb[i]['currentImportedAndBound']==current
        exp=coll in ['02 Exterior P2 - export','05 Drives P4a - export'];full=exp or coll in ['01 Reference - current ship (do not export)','01b Reference - current exterior (do not export)','01c Reference - corridor sample interior (do not export)']
        for key,yes in [('E',exp),('currentImportMatched',current),('fullReferenceUnion',full),('legacyExcluded',not current)]:
            if yes:sets[key].extend(range(offset,offset+count));setobjects[key]+=1
        owner.extend([i]*count);offset+=count
    assert offset==len(t);owner=np.array(owner);sets={k:np.array(v) for k,v in sets.items()}
    for key,ids in sets.items():assert clear['geometrySets'][key]['triangles']==len(ids) and clear['geometrySets'][key]['objects']==setobjects[key]
    cur=t[sets['currentImportMatched']]
    sat=load_module('main185_geometry',LAB/'Tools/Review-TransitR3.py').hit_indices
    boxes={n.split()[0].replace('JC-',''):v for n,v in clear['candidates'].items() if v['status'] in ['preferredProvisional','alternate','alternateFlatVariant']}
    surface={}
    for name,b in boxes.items():
        lo=np.array([b['boxM'][a][0] for a in 'xyz']);hi=np.array([b['boxM'][a][1] for a in 'xyz']);surface[name]={}
        for key in ['E','currentImportMatched','fullReferenceUnion']:
            ids=sets[key];hits=ids[sat(t[ids],lo,hi)]
            counts={objects[int(i)]['name']:int(n) for i,n in zip(*np.unique(owner[hits],return_counts=True))}
            values=dict(trianglesIntersecting=len(hits),within2cmInclusive=len(sat(t[ids],lo-.020001,hi+.020001)),closerThan2cm=len(sat(t[ids],lo-.019999,hi+.019999)),objects=counts)
            assert values==b['exactSurfaceIntersection'][key],(name,key,values,b['exactSurfaceIntersection'][key])
            surface[name][key]=values
    print('Package, dependency, reference membership and SAT checks passed',flush=True)
    seat=clipped_extreme(cur,{0:(-.8,.8),1:(-8.35,-4.95)},2,True)
    aft=clipped_extreme(cur,{0:(-1.1,1.1),2:(.3,2.1)},1,False)
    assert abs(seat-3.75)<1e-8 and abs(aft+11.45)<1e-6
    closure=np.load(PACK/'data/closure-r4.npz');grid={}
    for name,axes,us,vs,maximum,expected in [
        ('A2',(0,1,2),closure['a2_x'],closure['a2_y'],True,closure['a2_top_current']),
        ('C2',(0,2,1),closure['c2_x'],closure['c2_z'],False,closure['c2_aftface_current'])]:
        actual=grid_extreme(cur,axes,us,vs,maximum)
        assert np.isfinite(actual).all() and np.allclose(actual,expected,rtol=0,atol=1e-7,equal_nan=True),name
        grid[name]=dict(points=actual.size,coverage=1.,minimum=float(actual.min()),maximum=float(actual.max()),maxDifferenceM=float(np.max(np.abs(actual-expected))))
    print('Seat and full 1cm closure grids independently reproduced',flush=True)
    # Independent Moller-Trumbore rays (two-sided reference surfaces); not the author's heightmap.
    rm=RayMesh(cur);curids=sets['currentImportMatched']
    fixture=RayMesh(np.array([[[-1,-1,0],[1,-1,0],[0,1,0]]],float))
    assert abs(fixture.hit(np.array([0,0,1.]),np.array([0,0,-1.]))[0]-1)<1e-8
    assert fixture.hit(np.array([2,0,1.]),np.array([0,0,-1.])) is None
    assert ray_box(np.array([0,0,2.]),np.array([0,0,-1.]),np.array([-1,-1,-1.]),np.array([1,1,1.]))==(1.,3.)
    gp=R(ART/'ART-GP-007-interceptor-concept/staging/data/gp007-spec.json')['k01Turret']
    pair={};rays=[]
    # Radius derived from the delivered deployed barrel's end corners, including thickness.
    barrel_radius=math.sqrt(1.8**2+.06**2+.06**2)
    for name,b in boxes.items():
        lo=np.array([b['boxM'][a][0] for a in 'xyz']);hi=np.array([b['boxM'][a][1] for a in 'xyz']);pair[name]={}
        for turret,q in gp['candidates'].items():
            p=np.array([0,q['yM'],q['pivotZM']]);delta=np.maximum(np.maximum(lo-p,p-hi),0);dist=float(np.linalg.norm(delta))
            assert round(dist,3)==b['impacts']['turrets (ART-GP-007 concept)'][turret]['distanceToPivotM']
            pair[name][turret]=dict(pivotBlenderM=p.tolist(),closestBoxDistanceM=dist,
                suppliedDeployedBarrelBoundingRadiusM=barrel_radius,boundingSphereGapM=dist-barrel_radius,
                reading='Conditional bound for the supplied straight deployed barrel only, regardless of its orientation. Not mount/head/retraction/heat/allowed-angle approval.')
    tests=[('T1','A2',-1),('T1','A2f',-2),('T2','A2',-5),('T2','A2f',-6),('T1','C2',-10),('T2','C2',-17)]
    for tid,bname,elevation in tests:
        q=next(v for k,v in gp['candidates'].items() if k.startswith(tid));p=np.array([0,q['yM'],q['pivotZM']]);angle=math.radians(elevation)
        direction=np.array([0,-math.cos(angle),math.sin(angle)]);box=boxes[bname]['boxM'];lo=np.array([box[a][0] for a in 'xyz']);hi=np.array([box[a][1] for a in 'xyz'])
        hit=ray_box(p,direction,lo,hi);hull=rm.hit(p,direction)
        record=dict(turret=tid,hardware=bname,azimuthDeg=180,elevationDeg=elevation,pivotBlenderM=p.tolist(),direction=direction.tolist(),
                    hardwareEntryDistanceM=hit[0] if hit else None,hardwareExitDistanceM=hit[1] if hit else None,
                    hullFirstDistanceM=hull[0] if hull else None,hullFirstObject=objects[int(owner[curids[hull[1]]])]['name'] if hull else None,
                    hardwareIsNewFirstBlocker=bool(hit and (not hull or hit[0]<hull[0]-1e-6)))
        if hit:record['hardwareEntryBlenderM']=(p+direction*hit[0]).tolist()
        rays.append(record)
    print('Turret/barrel bounds and independent line-of-sight rays checked',flush=True)
    # Camera-surface samples support, but do not reproduce all 1600x900 pixel counts.
    glass=np.array([objects[int(i)]['name'].startswith(('n01810 ','n01811 ','n01812 ')) for i in owner[curids]])
    opaque=RayMesh(cur[~glass]);camera_samples={}
    for cname,cam in persp['cameras'].items():
        eye=np.array(cam['eyeBlenderM']);forward=np.array(cam['lookDirBlender']);camera_samples[cname]={}
        for name,b in boxes.items():
            lo=np.array([b['boxM'][a][0] for a in 'xyz']);hi=np.array([b['boxM'][a][1] for a in 'xyz']);corners=np.array(list(itertools.product(*zip(lo,hi))))
            if np.max((corners-eye)@forward)<0:
                camera_samples[cname][name]=dict(behindEye=True,rays=0,visible=0);continue
            seen=0;count=0
            for a in range(3):
                if lo[a]<=eye[a]<=hi[a]:continue
                plane=lo[a] if eye[a]<lo[a] else hi[a];others=[i for i in range(3) if i!=a]
                for u,v in itertools.product([.2,.5,.8],repeat=2):
                    point=np.zeros(3);point[a]=plane;point[others[0]]=lo[others[0]]+u*(hi[others[0]]-lo[others[0]]);point[others[1]]=lo[others[1]]+v*(hi[others[1]]-lo[others[1]])
                    d=point-eye;distance=float(np.linalg.norm(d));d/=distance;first=opaque.hit(eye,d)
                    seen+=int(first is None or first[0]>distance-1e-5);count+=1
            camera_samples[cname][name]=dict(behindEye=False,rays=count,visible=seen)
        print('Camera samples complete: '+cname,flush=True)
    # Current default camera is checked against source-backed MAIN185 data, not guessed from a screenshot.
    orbit=next(v for n,v in persp['cameras'].items() if n.startswith('default'));pilot=next(v for n,v in persp['cameras'].items() if n.startswith('pilot'))
    assert np.allclose(orbit['ue']['eye'],eng['camera']['defaultOrbitEyeCm']) and orbit['hfovDeg']==eng['camera']['orbitFovDegrees']
    assert pilot['ue']['eye']==eng['camera']['seatEye'] and pilot['ue']['forward']==eng['camera']['seatForward'] and pilot['hfovDeg']==eng['camera']['seatFovDegrees']
    assert persp['frame']==[1600,900] and not persp['orthographicR3PercentagesReused']
    assert inventory(PACK,digest)==before
    baseline=R(LAB/'Automation/Evidence/QingheR5-20261026/20261026-222711-68c63f4a/production-after.json')
    changed=[n for n,h in baseline.items() if not (LAB/n).is_file() or sha(LAB/n)!=h];assert not changed,changed
    report=dict(task='MAIN187',time=datetime.now().astimezone().isoformat(),status='CPU checks complete; pending reviewer decision',
        package=dict(path=str(PACK.relative_to(ROOT)),sha256Sums=digest,entries=len(before),actualFiles=len(before)+1,sourceUnchanged=True),
        dependencies=deps,referenceSets={k:dict(objects=setobjects[k],triangles=len(ids)) for k,ids in sets.items()},
        surfaceIntersections=surface,seatTopM=seat,tailFaceM=aft,closureGrids=grid,turretHardwareBounds=pair,lineOfSightExamples=rays,
        rayScope='Exact static reference-triangle rays from unfrozen concept pivots; witness angles, not actual weapon/aim limits or complete firing arcs. Hardware boxes exclude authored closure collars.',
        cameraSurfaceSamples=camera_samples,cameraScope='Source parameters and independent surface rays only. Full pixel counts not independently rerendered; no GPU/HUD/axis-constraint or collision-camera validation.',
        gp007RepairStatus='not delivered at initial inventory; previous package retained, not reapproved',
        protection=dict(productionFilesUnchanged=len(baseline),unityAccessed=False,personalSaveAccessed=False,desktopChanged=False,sourceArtWritten=False),
        engineRun=False,gpuUsed=False,artInstalled=False,newGameplayStageStarted=False,activeBackgroundTasks=[],findings=[])
    W(E/'review.json',report)
    print(json.dumps(dict(result='CPU evidence ready',rays=rays,cameraSamples=camera_samples),ensure_ascii=True),flush=True)

if __name__=='__main__':
    try:main()
    except Exception as error:
        if E.is_dir():W(E/'review-failure.json',dict(error=type(error).__name__,reason=str(error),traceback=traceback.format_exc()))
        raise
