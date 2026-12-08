"""Install the R13 console shoulder and rear cabin fittings in a sibling R12 Shipping copy."""
from pathlib import Path

import stage as base

GROUPS={'R13 | Console-to-wall shoulder closures','R13 | Cabin finish interfaces'}
RETIRED=[f'part_{number:05d}' for number in (*range(1172,1176),*range(2283,2287))]


def make_plan(helm):
    plan=helm.make_plan()
    if 'R13 | Cabin finish interfaces' not in {m['name'] for m in plan['modules']}:
        raise ValueError('No R13 seat and lamp mounting group to replace old visible hardware')
    bindings={a['actor']:a for a in base.load(base.LAB/'SourceData/runtime-bindings.json')['actors']}
    if set(plan['retire'])&set(RETIRED) or any(bindings[k]['kind']!='visual'
            or bindings[k]['mechanism'] or bindings[k]['collisionEnabled'] or bindings[k]['blocksPawn'] for k in RETIRED):
        raise ValueError('Old lamp rims or seat core identifies a retained interactive or physical part')
    return dict(plan,retire=[*plan['retire'],*RETIRED])


def stage():
    helm=base.helm
    native=helm.OUT/'native-r13'
    prior=helm.OUT/'native-r12'
    source=base.load(helm.OUT/'craft-r13/assembly.json')
    new=base.load(native/'cooked.json')
    old=base.load(prior/'cooked.json')
    delta=base.load(native/'detail-verified.json')
    fit=base.load(native/'installed-fit.json')
    old_release=base.load(base.OUT/'normal-r12/static.json')
    src=Path(old_release['root'])
    destination=base.LAB/'Builds/Wayfarer-Playable-1009-R13/Windows'
    old_plan=base.load(src/base.CONFIG)
    helm.NATIVE=native
    plan=make_plan(helm)
    if (new['source']!=source['sha256'] or old['source']!=source['baseSourceSHA256']
        or delta['verifiedBaseSHA']!=old['glbSHA256'] or delta['newFinishes'] or delta.get('updatedMaterials')
        or old['modules']!=56 or new['modules']!=58 or set(source['collections'])!=GROUPS
        or source['retire']!=RETIRED or base.digest(Path(source['source']))!=source['sha256']
        or {row['name'] for row in plan['modules'][56:]}!=GROUPS or plan['modules'][:56]!=old_plan['modules']
        or dict(plan,modules=[],retire=old_plan['retire'])!=dict(old_plan,modules=[])
        or plan['retire']!=old_plan['retire']+RETIRED or set(fit['addedParts'])!=set(source['objects'])
        or fit['compiledSourceGLB']!=new['glbSHA256'] or fit['intersections'] or min(fit['closestDoorSweptBoundsCm'].values())<=0):
        raise ValueError('R13 geometry or its approved mounts do not correspond to the frozen source and ordinary client')
    assembly=native/'shipping-flightdeck.json'
    helm.write(assembly,plan)
    delta_files={base.CONFIG:(assembly,base.digest(assembly))}
    for name,info in new['patch'].items():
        delta_files['WayfarerCandidate/Content/Paks/'+name]=(native/'cooked_patch'/name,info['sha256'])
    if len(delta_files)!=4 or not delta_files.keys()<=old_release['hashes'].keys():
        raise ValueError('Native package must replace three containers and the cockpit manifest')
    hashes={}
    for key,h in old_release['hashes'].items():
        origin,sha=delta_files.get(key,(src/key,h))
        base.staged_link(origin,destination/key,sha)
        hashes[key]=sha
    base.write(base.OUT/'normal-r13/static.json',dict(old_release,root=str(destination),exe=str(destination/base.EXE),
              launcher=str(destination/'逐光.exe'),hashes=hashes))
    print('Staged',new['modules'],'assemblies in the R13 ordinary candidate',flush=True)


if __name__=='__main__':
    stage()
