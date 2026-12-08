"""MAIN406 four frozen engine covers: reuse the eight-part native import and material."""
import argparse
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode=True
import material_adapter as a
import native
import bundle

LAB,HOST,OUT,HERE=native.LAB,native.HOST,native.OUT,Path(__file__).resolve().parent
PACKAGE=a.PACKAGE.parent/'candidate-engine-joints-p0'
MAIN_SHA='c162f21ac3689383c0711aa3cc2e895ada5afa884c41c3fb95e5e05bb59192db'
SHA='fb094241a04fc4cbb50d13bbd2445869bd6489ff5ccafd405c798feae5cf2304'
IDS={'part_02478','part_02479','part_02509','part_02510'}


def source_file(relative):
    p=PACKAGE/relative
    a.require(not Path(relative).is_absolute() and '..' not in Path(relative).parts and
              p.absolute()==p.resolve() and p.is_file(),'Unexpected joint source path')
    return p


def preflight(digest):
    a.require(digest==SHA,'Reviewed joint manifest required')
    sys.path.insert(0,str(LAB/'Tools/Workflow'))
    import handoff
    handoff.verify(PACKAGE,digest)
    manifest=native.read(source_file('manifest.json'))
    a.require(manifest['requires']==dict(path='../candidate-p0',sha256sums=MAIN_SHA),'Wrong main package dependency')
    main=bundle.identity(MAIN_SHA)
    spec=native.read(source_file('data/candidate.json'))
    a.require(set(spec['parts'])==IDS and spec['materials']=={'K01Ext':{}},'Unexpected parts or material controls')
    a.require(spec['textures']=={'bc':'../candidate-p0/textures/T_K01Ext_BC.png',
                                'orm':'../candidate-p0/textures/T_K01Ext_ORM.png'},'Only frozen main textures may be reused')
    a.require(spec['swatchesFrom']=='../candidate-p0/data/candidate.json','Unknown swatch dependency')
    index=native.read(OUT/'source-index.json')
    approved={p['id']:p['slotNames'] for p in index['parts'] if p['phase']=='backup'}
    a.require(set(approved)==IDS,'Contract backup scope changed')
    for pid,part in spec['parts'].items():
        a.require(set(part['slotMaterials'])==set(approved[pid]) and
                  set(part['slotMaterials'].values())=={'K01Ext'},'Joint slot mapping differs')
        a.require(part['fbx']=='fbx/'+pid+'.fbx','Unexpected joint source')
        source_file(part['fbx'])
    return spec,approved,main


def run(action,digest):
    spec,approved,main=preflight(digest)
    identity=dict(candidateManifestSha256=digest,mainManifestSha256=MAIN_SHA,
                  mainReceiptSha256=native.sha(OUT/'native'/MAIN_SHA/'native-assets.json'),
                  tools={n:native.sha(HERE/n) for n in ['joints.py','assets.py','material_adapter.py']})
    if action=='preflight':return identity
    target=OUT/'native-joints'/digest
    a.require(not target.exists(),'Prior joint attempt retained; inspect before retry')
    expected={f'Content/Exterior406/Meshes/batch_013_{pid}.uasset' for pid in IDS}
    a.require(not any((HOST/p).exists() for p in expected),'Existing joint asset refused')
    guard=bundle.load_guard();guard.idle(HOST)
    sys.path.insert(0,str(LAB/'Tools/Workflow'))
    import resource_budget
    native.write(target/'input.json',identity)
    env=dict(os.environ,WF406_MANIFEST_SHA=digest,WF406_OUTPUT=str(target),
             WF406_PROFILE='joints',PYTHONDONTWRITEBYTECODE='1',WAYFARER_COMMANDLET='1')
    engine=Path('C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe')
    args=[str(engine),str(HOST/'HostProject.uproject'),'-run=pythonscript','-script='+str(HERE/'assets.py'),*guard.FLAGS]
    created=None
    for phase in ['create','reload']:
        env['WF406_PHASE']=phase
        with resource_budget.reserve('texture',timeout=60):
            code=guard.hidden(args,HOST,env,phase,target)
        a.require(code==0 and (target/(phase+'.json')).is_file(),'Joint '+phase+' failed')
        r=native.read(target/(phase+'.json'));a.require(r['passed'],'Joint check failed')
        preflight(digest) # Old 12 assets must remain byte-for-byte unchanged.
        current={p:native.sha(HOST/p) for p in sorted(expected)}
        if created is None:created=current
        else:a.require(created==current,'Joint asset changed on reopen')
    first,last=native.read(target/'create.json'),native.read(target/'reload.json')
    a.require(first['meshes']==last['meshes'] and first['textures']==last['textures'],'Reopen differs')
    all_files={p.relative_to(HOST).as_posix() for p in (HOST/'Content/Exterior406').rglob('*.uasset')}
    a.require(all_files==set(main['files'])|expected,'Unlisted isolated asset produced')
    result=dict(**identity,reopened=True,nativeExecuted=True,gpuVerified=False,installed=False,testOnly=True,
                triangles=last['triangles'],files=created,reusedMainFiles=main['files'],
                nativeReceipt=str(target/'reload.json'),sharedMaterialUnchanged=True)
    native.write(target/'native-assets.json',result)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['preflight','import']);parser.add_argument('--sha',required=True)
    opts=parser.parse_args()
    print(json.dumps(run(opts.action,opts.sha),ensure_ascii=False,indent=2))
