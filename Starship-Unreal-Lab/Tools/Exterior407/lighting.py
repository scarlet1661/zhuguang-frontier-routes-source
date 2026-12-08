"""MAIN407 isolated light/reflection diagnosis; reuses the MAIN406 guarded runner."""
import argparse
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools/Exterior406'))
import capture as run
SHA='c162f21ac3689383c0711aa3cc2e895ada5afa884c41c3fb95e5e05bb59192db'
run.configure(SHA,True)
run.OUT=LAB/'Automation/Evidence/Exterior407/lighting'
run.PROBE=Path(__file__).with_name('lighting.inl')
run.SHOTS={108:['baseline','ambient-half','lumen-reflections-off']}
original_edit=run.edit_source
def edit(name,raw):
    data=original_edit(name,raw)
    if name=='WayfarerPackageAudit.cpp':
        data=(b'#include "Components/SkyLightComponent.h"\n#include "Components/LightComponent.h"\n'
              b'#include "Components/DirectionalLightComponent.h"\n#include "Components/ReflectionCaptureComponent.h"\n'
              b'#include "Materials/MaterialInstance.h"\n#include "Engine/TextureCube.h"\n'+data)
    return data
run.edit_source=edit
def identity():
    run.baseline()
    return dict(task='MAIN407',sourceSha256=run.sha(run.PROBE),driverSha256=run.sha(Path(__file__)),
        reusableDriverSha256=run.sha(Path(run.__file__)),baseStaticSha256=run.sha(run.BASE_STATIC),
        seedSha256=run.sha(run.native_identity()),planSha256=run.sha(run.OUT.parent/'plan.json'))
run.inputs=identity
def accepted(folder,digest,height):
    s=run.read(folder/'status.json');p=run.read(folder/'phase-108.json')['presentationMetrics']
    assert s['passed'] and s['sha256']==digest and s['height']==height and s['pid'] is None
    assert s['nativeWindows']==0 and not s['osInput'] and not s['personalSaveAccessed']
    assert s['inputIdentitySha256']==run.sha(run.OUT/run.INPUT_FILE)
    assert p['passed'] and p['restored'] and p['testOnly'] and not p['productionInstalled']
    assert [x['file'] for x in p['samples']]==[n+'.png' for n in run.SHOTS[108]]
    a,b,c=p['samples']
    assert a['camera']==b['camera']==c['camera'] and a['exposure']==b['exposure']==c['exposure']
    assert a['skyScale']==c['skyScale']==1 and b['skyScale']==.5 and c['lumenReflectionsAllow']==0
    imgs=run.read(folder/'originals.json')
    assert set(imgs)=={n+'.png' for n in run.SHOTS[108]}
    assert all(run.sha(folder/n)==h for n,h in imgs.items())
    return True
run.accepted=accepted
def build():
    sys.path.insert(0,str(LAB/'Tools/World278'))
    sys.path.insert(0,str(LAB/'Tools/Patrol334'))
    import flight_audit as builder
    import bundle
    builder.OUT=run.OUT/run.BUILD_DIR;builder.OUT.mkdir(parents=True,exist_ok=True)
    assert not (builder.OUT/'build.json').exists()
    run.write(run.OUT/run.INPUT_FILE,identity())
    previous=sys.modules.get('native')
    try:
        sys.modules['native']=bundle.load_guard()
        builder.build(prepare=identity,audit=LAB/run.SOURCE/'Private/WayfarerPatch323Audit.inl',
            edit_names={'WayfarerTerminal372Audit.inl','WayfarerPackageAudit.cpp'},edit_source=edit,
            marker='lighting407 isolated docked test')
    finally:
        if previous is None:sys.modules.pop('native',None)
        else:sys.modules['native']=previous
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('action',choices=['build','capture','check']);o=a.parse_args()
    if o.action=='build':build()
    elif o.action=='capture':print(run.capture(1080))
    else:print(identity())
