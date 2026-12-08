"""Stage the ordinary 1009 executable, selected LAN kit and complete native cockpit."""
import os
import sys
import uuid
from pathlib import Path

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools'))
sys.path.insert(0,str(LAB/'Tools/K01HelmIntegration'))
from Workflow.builds import digest,load,write
from desktop import staged_link
import stage_client as helm

OUT=LAB/'Automation/Evidence/IntegratedDeparture'
PRODUCTION=OUT/'production'
BASE=LAB/'Automation/Evidence/K01HelmDesktop/normal'
NATIVE=helm.OUT/'native-r8'
STAGE=LAB/'Builds/Wayfarer-Playable-1009/Windows'
EXE='WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe'
CONFIG='WayfarerCandidate/Content/Vessels/K01/flightdeck.json'


def stage(final=False):
    native_dir=helm.OUT/('native-r9' if final else 'native-r8')
    production=OUT/'production-r9' if final else PRODUCTION
    baseline=load(BASE/'static.json')
    built=load(production/'build.json')
    content=load(production/'content-selection.json')
    native=load(native_dir/'cooked.json')
    delta=load(native_dir/'detail-verified.json')
    fit=load(native_dir/'installed-fit.json')
    old_native=load(helm.OUT/('native-r8' if final else 'native-r7-finish')/'cooked.json')
    changed=load(production/'production-selection.json')
    if (not built['ordinarySources'] or built['testOnly'] or not built['hostRestored'] or built['baseContent']!=1008
            or changed['baseSourceHashes']!=baseline['sourceHashes'] or changed['sourceHashes']!=built['sourceHashes']
            or built['contentSelectionSHA256']!=digest(production/'content-selection.json')
            or delta['verifiedBaseSHA']!=old_native['glbSHA256'] or delta['newSourceObjects']!=len(fit['addedParts'])
            or fit['compiledSourceGLB']!=native['glbSHA256'] or fit['intersections']
            or min(fit['closestDoorSweptBoundsCm'].values())<=0 or native['modules']!=old_native['modules']+delta['newNativeModules']):
        raise ValueError('Unexpected ordinary production or native art selection')
    helm.NATIVE=native_dir
    new_plan=helm.make_plan()
    old_plan=load(Path(baseline['root'])/CONFIG)
    existing=old_plan['modules']
    if final:
        lamps=old_plan['lamps']
        if len(lamps)!=4 or lamps[2]['cd']!=.30 or lamps[2]['radius']!=82 or lamps[2]['width']!=41.0:
            raise ValueError('Original footwell inspection light was not identified')
        lamps[2]=dict(lamps[2],cd=.65,radius=95,height=3.5)
    if {k:v for k,v in old_plan.items() if k!='modules'}!={k:v for k,v in new_plan.items() if k!='modules'} or new_plan['modules'][:len(existing)]!=existing:
        raise ValueError('Original cockpit mounts, lights, displays, collision or geometry changed')
    manifest=native_dir/'shipping-flightdeck.json'
    helm.write(manifest,new_plan)
    replacements={CONFIG:(manifest,digest(manifest)),
           EXE:(production/Path(EXE).name,built['sha256']),
           EXE[:-4]+'.pdb':(production/built['pdb'],built['pdbSHA256'])}
    for name,data in native['patch'].items():
        replacements['WayfarerCandidate/Content/Paks/'+name]=(native_dir/'cooked_patch'/name,data['sha256'])
    if len(replacements)!=6 or not replacements.keys()<=baseline['hashes'].keys() or set(content['files'])&baseline['hashes'].keys():
        raise ValueError('Unexpected staged program delta')
    for name,src in content['files'].items():
        replacements[name]=(LAB/src['path'],src['sha256'])
    if final:
        art=load(PRODUCTION/'art-carry-forward.json')
        if len(art['files'])!=18 or set(art['files'])&set(replacements):
            raise ValueError('Exterior package selection differs from the reviewed six layers')
        for name,src in art['files'].items():
            if name in baseline['hashes'] or Path(src['path'])!=Path(art['sourceBuild'])/name:
                raise ValueError('Hull package has an unexpected location')
            replacements[name]=(Path(src['path']),src['sha256'])
    previous=load(OUT/'normal/static.json') if (OUT/'normal/static.json').exists() else {}
    previous_files=previous.get('hashes',{})
    files=dict(baseline['hashes'])
    for key,(source,sha) in replacements.items():
        dest=STAGE/key
        if final and dest.exists() and digest(dest)!=sha:
            if previous_files.get(key)!=digest(dest):
                raise ValueError('Candidate contains an unexpected local edit: '+key)
            # Preserve an already photographed candidate even if its build input is republished.
            archive=OUT/'reviewed-r8-payload'/key
            staged_link(dest,archive,previous_files[key])
            tmp=dest.with_name('.1009-'+uuid.uuid4().hex)
            try:
                staged_link(source,tmp,sha)
                os.replace(tmp,dest)
            finally:
                tmp.unlink(missing_ok=True)
        else:
            staged_link(source,dest,sha)
        files[key]=sha
    for key,sha in baseline['hashes'].items():
        if key not in replacements:
            staged_link(Path(baseline['root'])/key,STAGE/key,sha)
    write(OUT/'normal/static.json',dict(baseline,version=1009,root=str(STAGE),launcher=str(STAGE/'逐光.exe'),
          exe=str(STAGE/EXE),hashes=files,sourceHashes=built['sourceHashes']))
    print('Ordinary 1009 program staged:',len(files),'managed files,',native['modules'],'helm modules')


if __name__=='__main__':
    stage('--final' in sys.argv[1:])
