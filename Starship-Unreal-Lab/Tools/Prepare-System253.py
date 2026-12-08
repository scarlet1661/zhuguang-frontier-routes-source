"""MAIN253 readonly runtime snapshot and bounded WORLD-01 art handoff. No engine/GPU."""
from pathlib import Path
import hashlib,json,math,re
LAB=Path(__file__).resolve().parents[1];ROOT=LAB.parent
DOC=LAB/'Docs/ArtContracts';SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n','utf-8')
def add(a,b):return [x+y for x,y in zip(a,b)]
def mul(a,n):return [x*n for x in a]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def unit(a):return mul(a,1/math.sqrt(dot(a,a)))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def frame(at,up):
 up=unit(up);seed=[0,0,1] if abs(up[2])<.9 else [1,0,0]
 back=unit(add(seed,mul(up,-dot(seed,up))))
 return dict(origin=at,up=up,back=back,right=cross(up,back))
def main():
 cpp=(SRC/'Private/WayfarerStellar.cpp').read_text('utf-8-sig')
 bodies=[]
 for name,xyz,radius in re.findall(r'\{TEXT\("(agri_world|mining_moon)"\),FVector3d\(([^)]+)\),([0-9.]+)\}',cpp):
  bodies.append(dict(id=name,centerMetres=[float(v) for v in xyz.split(',')],radiusMetres=float(radius),parentId=None,orbit=None))
 assert len(bodies)==2
 green,rock=bodies
 assert green['id']=='agri_world' and rock['id']=='mining_moon'
 def offset(name):
  q=re.search(r'auto '+name+r'=Green.Center\+FVector3d\(([^)]+)\)',cpp);assert q
  return add(green['centerMetres'],[float(x) for x in q[1].split(',')])
 relay=re.search(r'auto Relay=FVector3d\(([^)]+)\)',cpp);assert relay
 mineup=re.search(r'const auto MineUp=FVector3d\(([^)]+)\).GetSafeNormal\(\)',cpp);assert mineup
 mu=unit([float(x) for x in mineup[1].split(',')])
 # Reject changed location formulas instead of quietly exporting stale frames.
 for expression in ['FVector3d(-.2,.97,.1)','FVector3d(.25,.96,-.1)','Green.Radius+1000','Rock.Radius+1000','LocalFrame.Back*50000.','Green.Radius+400000.','Rock.Radius+400000.']:
  assert expression in cpp,expression
 locations=[]
 seeds=[('haven','agri_world',offset('Haven'),[0,1,0],False),
 ('meadow','agri_world',offset('Meadow'),[.25,.96,-.1],False),
 ('relay','',[float(x) for x in relay[1].split(',')],[-.2,.97,.1],False),
 ('agri_surface','agri_world',add(green['centerMetres'],[0,green['radiusMetres']+1000,0]),[0,1,0],True),
 ('mine_surface','mining_moon',add(rock['centerMetres'],mul(mu,rock['radiusMetres']+1000)),mu,True)]
 for name,body,at,up,surface in seeds:
  f=frame(at,up);gate=add(at,mul(up,399000)) if surface else add(at,mul(f['back'],-50000))
  assert abs(dot(cross(f['right'],f['up']),f['back'])-1)<1e-12
  locations.append(dict(id=name,bodyId=body or None,frame=f,quantumGateMetres=gate,surface=surface))
 files=['Private/WayfarerStellar.cpp','Private/WayfarerStellarTransit.cpp','Private/WayfarerQuantum.cpp','Private/WayfarerFlightSpace.cpp','Public/WayfarerFlightSpace.h','Private/WayfarerTransitPresentation.cpp','Private/WayfarerFlight.cpp']
 refs={str((SRC/x).relative_to(ROOT)).replace('\\','/'):sha(SRC/x) for x in files}
 snapshot=DOC/'ART-WORLD-01-system-main253-snapshot.json'
 write(snapshot,dict(task='MAIN253',kind='source-derived prototype, not final astronomy or new gameplay',coordinates=dict(systemUnits='metres',precision='float64',systemUp='+Y',localUE='centimetres, +Z up',localToUECm='100 * (-back, right, up); subtract system origin in double before conversion'),bodies=bodies,locations=locations,star=None,sourceSnapshot=refs,warning='mining_moon is a stable legacy ID, not proof of an established parent/orbit; proposed astronomical changes must remain separate from baseline'))
 contract=DOC/'ART-WORLD-01-system-foundation-main253.json'
 write(contract,dict(id='ART-WORLD-01-system-foundation-main253',date='2026-10-30',phase='P0 editable system layout and motion-reference prototype',priority='Finish COMBAT01 P1 delivery, then this main task before cosmetic polish',destination='Starship-Interior/artifacts/gameplay-art/ART-WORLD-01-system-foundation-v1/staging-p0',
 baseline=dict(path=str(snapshot.relative_to(ROOT)).replace('\\','/'),sha256=sha(snapshot)),
 goals=['One coherent first system with a primary star, existing two body identities and five ports','Ship-scale near objects, planetary limb/mid-distance facilities and distant stars provide distinct motion references','Geographic routes, illumination, body size and celestial occlusion agree; stars are not an ordinary-flight speed particle layer'],
 scope=dict(required=['primary star appearance/direction proposal','agri_world with limb/cloud/night-side candidates, reuse FLIGHT01 atmosphere reference','mining_moon rocky airless appearance, parent relation explicitly proposed not presumed','five existing port anchor proxies retaining runtime IDs and local frames','distant star-field direction layer','editable combined CPU scene and camera/reference layers'],optional='At most one distant body or sparse resource-region proposal if needed to explain system geography; no new destination, market or gameplay rules'),
 spatialContract=dict(baseline='Preserve snapshot under baseline, put all changed physical positions/radii/parents under proposed; supply delta table and rationale',layout='One physical model in double metres; any preview scale must be declared per layer and preserve angular sizes/occlusion. No full-scale enormous FBX scene',near='Port/terrain/buoy proxies are world anchored, not attached to the camera; no fake dense debris everywhere',far='Stars primarily respond to camera attitude at local travel scale. Quantum stream remains a distinct effect layer',time='P0 deterministic frozen epoch; spin/orbit parameters may be proposals, do not create authoritative game clock',parentage='Actual star and mining moon parent are unresolved; propose a coherent choice without changing old location IDs or presenting current coordinates as a physical orbit'),
 editableData=['system-layout.json: baseline/proposed bodies, units, parentId, centre/radius, epoch, spin/orbit candidates, illumination direction and five-port attachments','layer-manifest.json: near/mid/far representation, asset paths, preview transforms, view-distance intent, shared source refs','flight-shots.json: sample time, camera pose, ship pose, source-relative positions, phase, FOV and marked synthetic motion'],
 previews=['Three system overview projections with port IDs and body/route scale, separate true-scale schematic from presentation composite','Same-route cockpit/external pairs at departure, body bypass, quantum exit and approach; reuse existing K01/ports instead of rebuilding','One short deterministic CPU frame sequence showing ship translation and turn, near-object parallax, planetary direction and stable far-star behaviour; small 720p preview sufficient','Mark every image CPU concept; no claim of real Unreal lighting, smooth loading or flight-physics approval'],
 handoff=['README Chinese, unresolved astronomy/scaling and required engine work first','editable scene/scripts, materials/source references with SHA, new output separate from all frozen packages','readonly checker, manifest, FILELIST, SHA256SUMS; nonzero failure stops generation, reports only outside package','Reuse FLIGHT01 star/atmosphere/markers and existing port assets by exact reference where applicable; no redundant export of unchanged resources'],
 engineering=dict(owner='Codex',work=['smooth position/velocity/attitude and swept clearance','manual/one-key control continuity and pause/save failure','versioned routes and old in-flight compatibility','camera-relative large world, rendering/atmosphere and physical sun selection','GPU play-through when player applications are not running'],notArtistAuthority=['old save migration','route timing/economy/physics rules','new collision or installed Unreal assets']),
 restraints=['CPU only, no GPU or OS input/windows','Do not modify Unreal/Unity/real saves/frozen source','No new ship or port rebuild, full planetary surface or multistar system expansion','Do not change COMBAT01 P1 contract to depend on WORLD01','unrealVerified/gpuVerified/installed false'],unrealVerified=False,gpuVerified=False,installed=False))
 print(json.dumps(dict(contract=str(contract),snapshot=str(snapshot),bodies=len(bodies),ports=len(locations),sourceFiles=len(refs)),ensure_ascii=False))
if __name__=='__main__':main()
