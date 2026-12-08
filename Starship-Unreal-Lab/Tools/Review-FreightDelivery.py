"""Read-only preflight of the fixed Claude freight-art delivery; no engine/import.

Only writes its report below Automation/Evidence. Authored geometry/visibility
reports are checked for consistency, not relabelled as independent UE results.
"""
from pathlib import Path
import datetime, hashlib, json, re

LAB=Path(__file__).resolve().parents[1]
STAGE=LAB.parent/'Starship-Interior/artifacts/freight-art-v132/staging'
read=lambda p:json.loads(p.read_text('utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    source=LAB/'SourceData/FreightArt132';delivery=read(STAGE/'manifest.json');installed=read(source/'manifest.json')
    for item in delivery['files']:
        p=(STAGE/item['path']).resolve();assert p.is_relative_to(STAGE.resolve()),item['path']
        assert p.stat().st_size==item['bytes'] and sha(p)==item['sha256'],item['path']
    for field,relative in [('sourceShipJson','ship.json'),('runtimeCabinBindings','runtime-cabin-bindings.json')]:
        assert sha(LAB/'SourceData'/relative)==delivery['baseline'][field]['sha256'],field
    ship=read(LAB/'SourceData/ship.json');parts={p['id']:p for p in ship['parts']};labels={p['id'] for p in ship['labels']}
    colliders={c['node'] for c in ship['colliders']};bindings=read(LAB/'SourceData/runtime-cabin-bindings.json')
    active={h for t in bindings['texts'] for h in t['hide']}
    old={s['name']:s for s in installed['signs']};new={s['name']:s for s in delivery['signs']}
    assert len(new)==len(delivery['signs']) and len({s['labelId'] for s in new.values()})==len(new)
    assert not set(old)-set(new),'Delivery removes installed signs; manual review required'
    recipes=read(STAGE/'signage/materials/sign-material-recipes.json')['recipes'];current=read(source/'signage/materials/sign-material-recipes.json')['recipes']
    # New cabin details add four aliases; installed sign recipes must stay byte-equivalent as data.
    assert all(k in recipes and recipes[k]==v for k,v in current.items()),'Existing sign material changes need a separate reviewed plan'
    additions={k:v for k,v in recipes.items() if k not in current}
    approved={'MI_Detail_ShelfDark':'mat_0250','MI_Detail_PipeTan':'mat_0012','MI_Detail_CargoPipe':'mat_0134','MI_Detail_MetalRail':'mat_0002'}
    assert set(additions)<=set(approved),'Unknown material additions need review'
    shipMaterials={m['id']:m for m in ship['materials']}
    for key,recipe in additions.items():
        mid=approved[key];m=shipMaterials[mid]
        assert recipe['parent']=='existing '+mid and recipe['opaque'] and not recipe['twoSided'],key
        assert recipe['Emission']==[0,0,0],key
        assert max(abs(recipe['Tint'][i]-m['color'][c]) for i,c in enumerate('rgb'))<.0001,key
        assert abs(recipe['Roughness']-m['roughness'])<.0001 and abs(recipe['Metallic']-m['metallic'])<.0001,key
    authored=read(STAGE/'signage/data/checks.json')['signs'];fbx=read(STAGE/'signage/data/fbx-verify.json');rows=[]
    for name in sorted(set(new)-set(old)):
        s=new[name];node=parts[s['labelId']];parent=parts[node['parent']]
        assert s['labelId'] in labels and s['labelId'] not in colliders and not node['mesh']
        assert node['path']==s['labelPath'] and parent['sourceId']==s['sourceId']
        assert s['hideActors']==['text_'+s['labelId']] and not set(s['hideActors'])&active
        m=node['matrix'];pivot=[m[11]*100,m[3]*100,m[7]*100];error=max(abs(a-b) for a,b in zip(pivot,s['pivot_ue_cm']))
        assert error<.01,(name,error)
        assert sha(STAGE/'signage'/s['fbx'])==s['sha256'] and set(s['slots'])<=set(current)
        c=authored[name];f=fbx[name]
        assert f['objectsInFile']==1 and f['triangles']==s['triangles'] and set(f['slots'])==set(s['slots'])
        assert f['declared_cm']==[s['boundsMinLocal_ue_cm'],s['boundsMaxLocal_ue_cm']]
        assert f['maxAbsError_m']<1e-5 and c['coplanarFacesWithin0.3mm']==0 and c['plateNonManifoldEdges']==0
        assert c['visibleInkFraction']['fromBehind_2m']==0 and all(p in parts for p in c['mountSupport']['mountObjects'])
        rows.append(dict(name=name,labelId=s['labelId'],sourceId=s['sourceId'],pivotCm=s['pivot_ue_cm'],pivotErrorCm=error,hideActors=s['hideActors'],triangles=s['triangles'],slots=s['slots'],mountObjects=c['mountSupport']['mountObjects'],worldMinCm=[a+b for a,b in zip(s['pivot_ue_cm'],s['boundsMinLocal_ue_cm'])],worldMaxCm=[a+b for a,b in zip(s['pivot_ue_cm'],s['boundsMaxLocal_ue_cm'])],authoredVisibility=c['visibleInkFraction'],authoredMountSamples=c['mountSupport'],authoredDoorSweepDistanceM=c['minDistanceToDoorSweep_m']))
    header=(LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerFreightArt.h').read_text('utf-8')
    retired=set(re.findall(r'TEXT\("(text_part_\d+)"\)',header.split('Retired()',1)[1]))
    newRetired={'text_'+i for i in delivery['retiredLabels']}-retired
    kept={'text_'+i for i in delivery['keptLabels']}
    assert not newRetired&active and not newRetired&kept
    for tag in newRetired:
        part=tag.removeprefix('text_');assert part in labels and part not in colliders and not parts[part]['mesh']
    for tag in kept:assert tag.removeprefix('text_') in labels
    sourceDrift={}
    for field in ['cabinPresentationCpp','clientHudCpp']:
        b=delivery['baseline'][field];sourceDrift[field]=sha(LAB/b['path'])!=b['sha256']
    report=dict(task='MAIN-138-third-wave-preflight',passed=True,installed=False,unrealGeometryVerified=False,gpuVerified=False,manifestSha256=sha(STAGE/'manifest.json'),verifiedDeliveryFiles=len(delivery['files']),currentSigns=len(old),futureSigns=len(new),newSigns=rows,newRetired=sorted(newRetired),keptLabels=sorted(kept),preserveCurrentExtraRetired=sorted(retired-{'text_'+i for i in delivery['retiredLabels']}),existingReexportedFbx=sorted(n for n in old if old[n]['sha256']!=new[n]['sha256']),deliveryCodeBaselineStale=sourceDrift,existingMaterialRecipesUnchanged=True,newMaterialAliases={k:approved[k] for k in additions},requiredReview=['HOME lamp hot spot','Habitat header near-view occlusion: authored visibility 84.8% at 1.5m','PERSONAL bottom 24.7cm: actual standing look-down view','C-02 pump bottom 53.5cm, tilted mount: actual standing view','Console labels: seated eye and controls unobstructed; authored straight-on view is partly occluded','Galley/Thermal: latest dark plate + light ink; older instructions are obsolete'],limits='Source identities and hashes checked independently. Mount, FBX and visibility metrics are Claude-authored reports, not a fresh engine/Blender run. No assets, code, saves, windows or desktop entry modified.',reviewedAt=datetime.datetime.now().astimezone().isoformat())
    out=LAB/'Automation/Evidence'/('freight-third-wave-preflight-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.json')
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8');print(json.dumps({'passed':True,'newSigns':len(rows),'newRetired':len(newRetired),'report':str(out),'installed':False}))

if __name__=='__main__':main()
