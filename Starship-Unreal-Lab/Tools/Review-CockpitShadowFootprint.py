"""MAIN205: fixed CPU projection/occluder survey, not a GPU mip measurement."""
from pathlib import Path
import json, hashlib, importlib.util, functools, math
import numpy as np
from PIL import Image
LAB=Path(__file__).resolve().parents[1]
OUT=LAB/'Automation/Evidence/CockpitShadow-20261027'
ENGINE=Path('C:/Program Files/Epic Games/UE_5.8/Engine')
def read(p):
    b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2]==b'\xff\xfe' else 'utf-8-sig'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
inputs={}
def record(p):inputs[str(p)]=sha(p);return p
def load(p):return read(record(p))
def unit(v):return v/np.linalg.norm(v)
def axes(forward):
    x=unit(forward);z=np.array([0.,0.,1.]) if abs(x[2])<.999 else np.array([1.,0.,0.]);y=unit(np.cross(z,x));return x,y,np.cross(x,y)
manifest=load(LAB/'SourceData/import-manifest.json');parts={p['id']:p for p in manifest['parts']};mats={m['id']:m for m in manifest['materials']}
world=load(LAB/'SourceData/RuntimeWorld/ship.json');worldParts={p['id']:p for p in world['parts']}
parser=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-02-cockpit-equipment-v1/staging-p1/source/fbx_raw.py'
receipt=load(LAB/'Automation/Evidence/CockpitP1-20261027/receipt.json');assert sha(parser)==receipt['files']['source/fbx_raw.py']
spec=importlib.util.spec_from_file_location('shadow_fbx',record(parser));raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
# Reuse an audited data parser, cache each read-only source FBX once.
originalParse=raw.parse_fbx
@functools.lru_cache(maxsize=32)
def cachedParse(p):record(p);return originalParse(p)
raw.parse_fbx=cachedParse
@functools.lru_cache(maxsize=None)
def mesh(pid):
    p=parts[pid];m=raw.model_mesh(LAB/'SourceData/FBX'/p['fbx'],pid)
    v=np.array(m['vertices'])*[100,-100,100]+p['origin'];t=np.array(m['polygons'],int)
    assert t.shape[1]==3
    return v[t]
def ray_hits(origin,direction,tris,maxDistance):
    e1=tris[:,1]-tris[:,0];e2=tris[:,2]-tris[:,0];pv=np.cross(direction,e2);det=np.sum(e1*pv,axis=1);valid=abs(det)>1e-10
    inv=np.divide(1.,det,out=np.zeros_like(det),where=valid);tv=origin-tris[:,0];u=np.sum(tv*pv,axis=1)*inv;qv=np.cross(tv,e1);v=np.sum(direction*qv,axis=1)*inv;d=np.sum(e2*qv,axis=1)*inv
    ok=valid&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(d>1e-4)&(d<maxDistance)
    return [(int(i),float(d[i])) for i in np.where(ok)[0]]
def segment_box(a,b,lo,hi):
    d=b-a;near,far=0.,1.
    for k in range(3):
        if abs(d[k])<1e-12:
            if a[k]<lo[k] or a[k]>hi[k]:return False
        else:
            x,y=sorted(((lo[k]-a[k])/d[k],(hi[k]-a[k])/d[k]));near=max(near,x);far=min(far,y)
    return near<=far
def footprint(point,normal,light,forward,halfAngle):
    x,y,z=axes(forward);d=point-light;depth=np.dot(d,x);tan=math.tan(math.radians(halfAngle));uv=np.array([np.dot(d,y),np.dot(d,z)])/depth/tan
    def at(q):
        direction=x+tan*(q[0]*y+q[1]*z);return light+direction*(np.dot(normal,point-light)/np.dot(normal,direction))
    # NDC spans [-1,1]. One mip0 texel is 2/16384 in either axis.
    return np.array([at(uv+[2/16384,0])-point,at(uv+[0,2/16384])-point]),float(depth)
control,_=footprint(np.zeros(3),np.array([0,0,1]),np.array([0,0,100]),np.array([0,0,-1]),45)
assert np.allclose(np.linalg.norm(control,axis=1),200/16384)
player=load(LAB/'Automation/Evidence/ConsolePlayer-20261027/player-run.json')
actual=load(Path(player['evidence'])/'phase-16.json')['presentationMetrics']['images']
shadowImage=record(LAB/'Automation/Evidence/ShippingAcceptance/20261027-215117-b7de5934/shadow-17-00.png')
with Image.open(shadowImage) as im:baselineSize=list(im.size)
views=[next(v for v in actual if v['variant']=='original' and v['view']==i) for i in (1,2)]
eligible=[p for p in parts.values() if p['kind']=='visual' and p.get('shadow') and p.get('fbx') and not any(mats[s]['transparent'] for s in p['slots'])]
results=[]
for v in views:
    eye=np.array(v['eyeCm']);target=np.array(v['targetCm']);direction=unit(target-eye);table=mesh('part_00076');hits=ray_hits(eye,direction,table,1000)
    assert hits,'fixed view does not intersect original console'
    face,d=min(hits,key=lambda q:q[1]);point=eye+direction*d;n=unit(np.cross(table[face,1]-table[face,0],table[face,2]-table[face,0]));n*=1 if n[2]>=0 else -1
    cx,cy,cz=axes(direction);focal=1920/(2*math.tan(math.radians(v['fov']/2)))
    def screen(p):
        q=p-eye;return focal*np.array([q@cy,-q@cz])/(q@cx)
    lamps=[]
    for lamp in world['lights'][:6]:
        p=worldParts[lamp['id']];m=p['matrix'];light=np.array([m[11],m[3],m[7]])*100;forward=np.array([m[10],m[2],m[6]]);to=point-light;angle=math.degrees(math.acos(np.clip(unit(to)@unit(forward),-1,1)));distance=np.linalg.norm(to)
        if angle>=lamp['spotAngle']/2 or distance>=lamp['range']*100:continue
        steps,depth=footprint(point,n,light,forward,lamp['spotAngle']/2);screenSteps=np.array([screen(point+s)-screen(point) for s in steps]);scales=np.linalg.svd(screenSteps,compute_uv=False)
        occluders=[];ray=unit(light-point)
        for part in eligible:
            if part['id']=='part_00076' or not segment_box(point,light,np.array(part['boundsMin']),np.array(part['boundsMax'])):continue
            matches=ray_hits(point,ray,mesh(part['id']),distance)
            if matches:
                f,t=min(matches,key=lambda q:q[1]);tri=mesh(part['id'])[f];nn=unit(np.cross(tri[1]-tri[0],tri[2]-tri[0]));occluders.append(dict(id=part['id'],name=part['name'],distanceFromReceiverCm=t,pointCm=(point+ray*t).tolist(),twoSidedSource=any(mats[s]['twoSided'] for s in part['slots']),faceNormalDotRay=float(nn@ray)))
        lamps.append(dict(id=lamp['id'],positionCm=light.tolist(),forward=forward.tolist(),halfAngleDegrees=lamp['spotAngle']/2,axialDepthCm=depth,receiverAngleDegrees=angle,receiverDistanceCm=float(distance),mip0TexelStepsCm=steps.tolist(),mip0ScreenAxisLengthsPxAt1080p=np.linalg.norm(screenSteps,axis=1).tolist(),mip0ScreenSingularValuesPxAt1080p=scales.tolist(),mip0ScreenSingularValuesPxAtActualBaseline=(scales*baselineSize[0]/1920).tolist(),opaqueSourceOccluders=sorted(occluders,key=lambda q:q['distanceFromReceiverCm'])[:10]))
    results.append(dict(view=v['view'],eyeCm=eye.tolist(),lookAtCm=target.tolist(),actualCameraFov=v['fov'],consoleFace=face,pointCm=point.tolist(),faceNormal=n.tolist(),lamps=lamps))
engineFiles=['Shaders/Shared/VirtualShadowMapDefinitions.h','Shaders/Private/VirtualShadowMaps/VirtualShadowMapProjectionCommon.ush','Shaders/Private/VirtualShadowMaps/VirtualShadowMapProjectionSpot.ush','Source/Runtime/Renderer/Private/VirtualShadowMaps/VirtualShadowMapArray.cpp','Source/Runtime/Engine/Private/SpotLightSceneProxy.cpp']
for p in engineFiles:record(ENGINE/p)
assert all(sha(Path(p))==h for p,h in inputs.items()),'source changed during survey'
report=dict(task='MAIN205',method='Actual MAIN203 camera FOV and source baseline spot transforms; ray/triangle intersection to original console; project full-resolution VSM texel onto receiver plane and camera. Does not read actual GPU mip or rendered texel.',maxVirtualResolution=16384,controlParallelPlanePassed=True,views=results,inputHashes=inputs,limitations=['Source triangles differ from some runtime replacements; hits are double-sided diagnostic geometry, not authoritative raster culling.','Mip0 is a best-resolution estimate, not evidence of allocated mip.','Center-ray samples do not diagnose every edge or prove a lighting fix.','No GPU, engine launch, personal save or art writes.'],nextContrast='Keep baseline. Test local shadow texel dither 2 vs 6 with stationary and 12-frame slow look checks, inspect leaks/noise, no source radius/cone/exposure changes. Log actual light positions, cone, source radius and dither. Do not install or publish without visual evidence.')
report['actualBaselineImageSize']=baselineSize
report['nextContrast']='Keep actual baseline (engine default dither 2, effective value must be logged) vs local texel dither 6; two stationary views and eight slow-look frames each. Fixed source CockpitShadow205-body.inc, not compiled/run. Check leaks, noise and temporal history; no emitter/cone/exposure changes. If improved, test smallest effective value and other cabin/hangar views before production use.'
(OUT/'footprint-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps([dict(view=x['view'],point=x['pointCm'],lights=[dict(id=l['id'],texelPx=l['mip0ScreenSingularValuesPxAt1080p'],hits=[h['name'] for h in l['opaqueSourceOccluders'][:3]]) for l in x['lamps']]) for x in results],ensure_ascii=False))
