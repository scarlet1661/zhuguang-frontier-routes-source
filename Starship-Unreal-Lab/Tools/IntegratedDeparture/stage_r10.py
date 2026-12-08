"""Stage the reviewed revision from the untouched 1009 candidate into a sibling package."""
from pathlib import Path

import stage as r9

LAB=r9.LAB
NATIVE=r9.helm.OUT/'native-r10'
DEST=LAB/'Builds/Wayfarer-Playable-1009-R10/Windows'
OUT=r9.OUT/'normal-r10'
BASE=r9.OUT/'normal/static.json'


def stage():
    previous=r9.load(BASE)
    old=Path(previous['root'])
    glb=r9.load(NATIVE/'cooked.json')
    prior=r9.load(r9.helm.OUT/'native-r9/cooked.json')
    imported=r9.load(NATIVE/'detail-verified.json')
    if imported['verifiedBaseSHA']!=prior['glbSHA256'] or glb['modules']!=prior['modules']+imported['newNativeModules']:
        raise ValueError('R10 native package is not a verified increment to R9')
    config=r9.load(old/r9.CONFIG)
    modules=r9.load(NATIVE/'runtime.json')['modules']
    new=modules[len(config['modules']):]
    if modules[:len(config['modules'])]!=config['modules'] or [v['name'] for v in new]!=['R10 | Entry wall handhold']:
        raise ValueError('Unexpected cockpit hardware changed')
    config['modules']=modules
    if 'part_01200' in config['retire']:
        raise ValueError('Original hatch-side handle was already retired in the R9 selection')
    config['retire'].append('part_01200')
    observed=r9.load(r9.OUT/'seat-light/k55-f24/flightdeck.json')
    if observed['lamps'][:len(config['lamps'])]!=config['lamps'] or [v['cd'] for v in observed['lamps'][len(config['lamps']):]]!=[55.,24.]:
        raise ValueError('Selected R10 chair lights differ from the photographed configuration')
    config['lamps']=observed['lamps']
    r9.helm.NATIVE=NATIVE
    if config!=r9.helm.make_plan():
        raise ValueError('Editable asset mount plan differs from the final runtime selection')
    manifest=NATIVE/'shipping-flightdeck.json'
    r9.helm.write(manifest,config)
    files={r9.CONFIG:(manifest,r9.digest(manifest))}
    for name,row in glb['patch'].items():
        files['WayfarerCandidate/Content/Paks/'+name]=(NATIVE/'cooked_patch'/name,row['sha256'])
    if len(files)!=4 or not files.keys()<=previous['hashes'].keys():
        raise ValueError('R10 must replace exactly the three native containers and the assembly manifest')
    hashes={}
    for key,expected in previous['hashes'].items():
        file,sha=files.get(key,(old/key,expected))
        r9.staged_link(file,DEST/key,sha)
        hashes[key]=sha
    r9.write(OUT/'static.json',dict(previous,root=str(DEST),exe=str(DEST/r9.EXE),launcher=str(DEST/'逐光.exe'),hashes=hashes))
    print(f'R10 Shipping package: {len(hashes)} files, {len(modules)} mounted native assemblies')


if __name__=='__main__':
    stage()
