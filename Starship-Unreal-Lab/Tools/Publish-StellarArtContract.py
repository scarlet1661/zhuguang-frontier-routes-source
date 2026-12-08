"""Publish the bounded ART-GP-006 authoring interface from NullRHI evidence.
Does not import assets, change navigation data, access saves, or run an editor.
"""
from pathlib import Path
import argparse,copy,json,hashlib
LAB=Path(__file__).resolve().parents[1]
def read(p):
 b=p.read_bytes();return json.loads(b.decode('utf-16' if b.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--revise-pad-margin',action='store_true',help='Explicitly revise v1 authoring padding, preserving v1 and all runtime coordinates')
args=parser.parse_args()
if args.revise_pad_margin:
 dest=LAB/'SourceData/StellarEnvironment168/contract.json'; old=read(dest)
 assert old['revision']==1, 'Revision 2 already published or incompatible contract'
 assert all(sha(LAB/n)==h for n,h in old['sourceHashes'].items()), 'Runtime baseline changed'
 evidence=LAB/'Automation/Evidence/StellarEnvironment-20261026'
 report=read(evidence/'r2-geometry-contract-v1.json')
 assert report['contractSha256']==sha(dest) and report['originalPadPlaneIntersections'][0]==2
 revised=copy.deepcopy(old);revised['revision']=2
 revised['supersedesSha256']=sha(dest)
 revised['revisionReason']='v1 symmetric 0.5m padding falsely intersected the preserved pad and 46 delivered ground triangles. Clamp only the lower authoring margin to 1mm above the preserved pad. Full actual hull remains included; runtime and route coordinates unchanged.'
 checks=[]
 for p in revised['places']:
  if not p['surface']:continue
  floor=p['existingPadTopUeCm']/100
  for i,(a,b) in enumerate(zip(p['automaticDeparturePolylineBlenderM'],p['automaticDeparturePolylineBlenderM'][1:])):
   box=p['newSolidExclusionVolumesBlenderM'][i]
   was=box['min'][2];box['min'][2]=max(was,floor+.001)
   box['kind']='translation-sweep-0.5m-margin-clamped-above-preserved-pad'
   for k in range(3):
    assert box['min'][k]<=min(a[k],b[k])+p['hullBlenderM']['min'][k]
    assert box['max'][k]>=max(a[k],b[k])+p['hullBlenderM']['max'][k]
   assert box['min'][2]>floor
   checks.append(dict(place=p['id'],segment=i,previousLowerZ=was,revisedLowerZ=box['min'][2],wholeHullStillIncluded=True))
  p['groundMarginPolicy']='Authoring reserve begins at least 1mm above preserved pad; actual hull ground clearance is unchanged. No new pad collision or runtime rule.'
 # Other than this audited lower-padding correction, all contract data stay fixed.
 assert old['navigation']==revised['navigation'] and old['frames']==revised['frames'] and old['sourceHashes']==revised['sourceHashes']
 backup=evidence/'contract-v1-preserved.json';assert not backup.exists()
 backup.write_bytes(dest.read_bytes())
 data=json.dumps(revised,ensure_ascii=False,indent=2)
 dest.write_text(data,encoding='utf-8')
 (evidence/'contract-margin-correction.json').write_text(json.dumps(dict(previousSha256=sha(backup),revisedSha256=sha(dest),checks=checks,runtimeChanged=False),indent=2),encoding='utf-8')
 print(json.dumps(dict(revision=2,segments=len(checks),runtimeChanged=False,backup=str(backup))))
 raise SystemExit(0)
raw=LAB/'Automation/Evidence/stellar-art-interface-verification.json';r=read(raw)
assert r['passed'] and not r['navigationChanged'] and len(r['places'])==5 and len(r['routeSignatures'])==20
candidate=read(LAB/'Automation/Evidence/runtime-candidate.json');build=read(LAB/candidate['buildStatus']);compiled=Path(build['package'])
for f in (LAB/'Plugins/WayfarerRuntime/Source').rglob('*'):
 if f.is_file():assert sha(f)==sha(compiled/f.relative_to(LAB)),f
# Independent asymmetric landmark: a forward/back reflection passes a simple
# vector roundtrip, but cannot match the actual installed hangar assembly.
authored=read(LAB.parent/'Starship-Interior/artifacts/stellar-concepts-main165-r1/data/haven_city_r1.json')['layerBounds_m']['A']
measured=next(p for p in r['places'] if p['id']=='haven')['protectedOriginalAssemblyBlenderM']
assert max(abs(authored[k][i]-measured[['min','max'][k]][i]) for k in range(2) for i in range(3))<.02,'Station authoring frame does not match installed asymmetric assembly'
assert next(p for p in r['places'] if p['id']=='haven')['localGateBlenderM']==[0,300,0]
assert next(p for p in r['places'] if p['id']=='agri_surface')['localGateBlenderM']==[0,-300,120]
sources=['Private/WayfarerStellar.cpp','Private/WayfarerStellarTransit.cpp','Private/WayfarerFlight.cpp','Private/WayfarerSurfaceNavigation.cpp','Private/WayfarerSurfacePort.cpp','Public/WayfarerSurfaceNavigation.h','Private/WayfarerCatalog.cpp']
base=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
contract={'task':'ART-GP-006 / MAIN-168','revision':1,'status':'authoring-interface-frozen-not-installation-approval','evidenceSha256':sha(raw),
 'sourceHashes':{str((base/f).relative_to(LAB)).replace('\\','/'):sha(base/f) for f in sources},
 'units':'Blender metres, gameplay local/system metres with Y up, Unreal centimetres with Z up',
 'frames':{'station165':{'blenderToGameplay':[[1,0,0],[0,0,1],[0,-1,0]],'blenderToUnrealCm':[[0,100,0],[100,0,0],[0,0,100]],'note':'legacy snapshot source Z is not navigation Back'},
           'surface005':{'blenderToGameplay':[[1,0,0],[0,0,1],[0,-1,0]],'blenderToUnrealCm':[[0,100,0],[100,0,0],[0,0,100]]}},
 'navigation':{'saveSchema':9,'transitRules':2,'coordinatesFrozenToCurrentRuntime':True,'adoptClaudeSunPositionSuggestions':False,'routeSignatures':r['routeSignatures']},
 'places':r['places'],'bodies':r['bodies'],
 'sky':{'starAppearanceId':'sky_star_primary','ringedParentCandidateId':'sky_mining_parent_candidate','starAndParentNotNavigationBodies':True,'lightAndAppearanceSeparate':True,'planetCentreMustUseSystemPosition':True,'angularDiameterFormula':'2*asin(radius/distance), only for distance > radius; body direction transformed by active local frame and view','proxyCollider':False,'starDiscCastsShadow':False,'ringOcclusionAndDaylight':'separate review required; no coordinate or sun change in revision 1'},
 'collision':{'authorMeshCollision':'NoCollision; engineering creates reviewed collision proxies at integration','reachableSolidRule':'all manually reachable station/terrain solids need co-located collision regardless of LOD or distance','lodDistancesAreNotSafetyBoundaries':True,'continuousSweepRequired':True,'doNotChangeExistingSixSurfaceBoxes':True,'noInvisibleWallSubstitute':True},
 'lod':{'frozenDistances':False,'reason':'600m/300m/3km are concept grouping only. Final transitions require measured screen coverage and GPU acceptance.','requireSamePivotAcrossLods':True,'maxTriangleBudgets':'not frozen; provide per-piece counts before production','sourceChunking':'split by named function and spatial extent; keep ring, spine, berth groups, terrain and buildings separate'},
 'delivery':{'replaceAllowedAfterReview':['agri_surface/VistaGround','agri_surface/VistaHills'],'protectedSurfacePieces':['Floor','PadMarkings','CargoGuide','WalkGuide','Fence','ServiceDesk','VistaFarm'],'originalStationAssembly':'preserve all current nodes, geometry, signs, door animation, interaction and collision','require':['editable source with complete new geometry','FBX per named piece','sourceFrame id and local transform','per-piece bounds and material slots','LOD variants with same pivot','proposed collision proxy bounds','SHA256SUMS','approach/berth/ground views and 1:1 sections'],'notAnAuthorizationToOverwriteUnreal':True}}
for p in contract['places']:
 if p['surface']:
  # Reference path expands by whole-hull extents, including below the reference.
  hull=p['hullBlenderM']; points=p['automaticDeparturePolylineBlenderM'];keep=[]
  for a,b in zip(points,points[1:]):
   keep.append({'min':[min(a[i],b[i])+hull['min'][i]-.5 for i in range(3)],'max':[max(a[i],b[i])+hull['max'][i]+.5 for i in range(3)],'kind':'translation-sweep-with-0.5m-authoring-margin'})
  # The operational apron includes walking, existing fences, loading vehicle
  # and the mechanism envelope; forbid new solids throughout its headroom.
  keep.append({'min':[-61,-71,p['existingPadTopUeCm']/100+.001],'max':[61,71,16],'kind':'original-apron-no-new-solids'})
 else:
  keep=[dict(p['protectedOriginalAssemblyBlenderM'],kind='original-assembly-preserve'),
        {'min':[-32,48,-10],'max':[32,50000,32],'kind':'automatic-outbound-corridor'},
        {'min':[-32,-700,-10],'max':[32,-48,32],'kind':'legacy-opposite-approach-preserve'}]
 p['newSolidExclusionVolumesBlenderM']=keep
 p['rotationSweepRule']='These boxes are authoring reserves, not full manual clearance. Engineering tests whole-hull angular + translational sweep against collision proxies before import.'
dest=LAB/'SourceData/StellarEnvironment168/contract.json';dest.parent.mkdir(parents=True,exist_ok=True)
assert not dest.exists(),'Existing frozen contract must be explicitly revised, never overwritten silently'
dest.write_text(json.dumps(contract,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'published':str(dest),'places':len(contract['places']),'routes':len(contract['navigation']['routeSignatures']),'runtimeAssetsChanged':False},ensure_ascii=False))
