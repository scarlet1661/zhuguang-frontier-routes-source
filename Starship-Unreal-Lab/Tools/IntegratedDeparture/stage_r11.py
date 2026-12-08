"""Package a cockpit geometry increment over the previous ordinary client."""
from pathlib import Path
import sys

import stage as base

LAB=base.LAB


def stage(revision):
    increments={
        'r11':('r10',53,{'R11 | Wall stowage retention','R11 | Overhead lamp troughs and cabinet returns'}),
        'r12':('r11',55,{'R12 | Starboard gasper well'}),
    }
    old_revision,count,groups=increments[revision]
    native=base.helm.OUT/('native-'+revision)
    prior=base.helm.OUT/('native-'+old_revision)
    destination=LAB/f'Builds/Wayfarer-Playable-1009-{revision.upper()}/Windows'
    out=base.OUT/('normal-'+revision)
    previous=base.load(base.OUT/('normal-'+old_revision)/'static.json')
    prior_root=Path(previous['root'])
    new=base.load(native/'cooked.json')
    old=base.load(prior/'cooked.json')
    additions=base.load(native/'detail-verified.json')
    data=base.load(base.helm.OUT/('craft-'+revision)/'assembly.json')
    config=base.load(prior_root/base.CONFIG)
    runtime=base.load(native/'runtime.json')
    if (new['source']!=data['sha256'] or old['modules']!=count or new['modules']!=count+len(groups)
        or additions['newNativeModules']!=len(groups) or additions['verifiedBaseSHA']!=old['glbSHA256']
        or additions.get('updatedMaterials') or additions['newFinishes'] or runtime['modules'][:count]!=config['modules']
        or {m['name'] for m in runtime['modules'][count:]}!=set(data['collections']) or set(data['collections'])!=groups):
        raise ValueError('Unexpected added geometry, material overrides or baseline')
    base.helm.NATIVE=native
    expected=dict(config,modules=runtime['modules'])
    if base.helm.make_plan()!=expected:
        raise ValueError('The new geometry changes a verified mount, retirement, equipment blocker, light or display')
    manifest=native/'shipping-flightdeck.json'
    base.helm.write(manifest,expected)
    payload={base.CONFIG:(manifest,base.digest(manifest))}
    for name,row in new['patch'].items():
        payload['WayfarerCandidate/Content/Paks/'+name]=(native/'cooked_patch'/name,row['sha256'])
    if len(payload)!=4 or not payload.keys()<=previous['hashes'].keys():
        raise ValueError('An increment must update only the native containers and assembly record')
    hashes={}
    for name,prior_sha in previous['hashes'].items():
        src,sha=payload.get(name,(prior_root/name,prior_sha))
        base.staged_link(src,destination/name,sha)
        hashes[name]=sha
    base.write(out/'static.json',dict(previous,root=str(destination),exe=str(destination/base.EXE),launcher=str(destination/'逐光.exe'),hashes=hashes))
    print(f'{revision} Shipping package: {len(hashes)} program files, {new["modules"]} cockpit modules',flush=True)


if __name__=='__main__':
    stage(sys.argv[1] if len(sys.argv)>1 else 'r11')
