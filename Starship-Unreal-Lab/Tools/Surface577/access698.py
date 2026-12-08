"""Compare the Haven sign gallery and the independent 011 bin ladder in the released scenes."""
import os
import sys
import hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from yard643 import L, game, flight_audit, probe, ref, read, write, sha

evidence=L/'Automation/Evidence'
out=evidence/'Access698'
world=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1'
base=evidence/'Spot695/normal'
seed=evidence/'Spot695/terminal/shipping/720/crew-seed.json'


def inputs():
    handoff=read(world/'handoff-main691-bin-access-ladder.json')
    package=world/'candidate-bin-access-ladder-p0'
    sums=package/'SHA256SUMS.txt'
    assert sha(sums)==handoff['deliver']['sha256sums']=='d40481561523cfb23f00888c24813832e4446154f1e7d9b9c995d9d80eb76a50'
    files={name:d for d,name in (line.split(None,1) for line in sums.read_text('utf-8-sig').splitlines())}
    assert len(files)+1==15 and set(files)=={p.relative_to(package).as_posix() for p in package.rglob('*') if p.is_file() and p!=sums}
    assert all(sha(package/k)==v for k,v in files.items()) and not any(handoff['flags'].values())
    source=evidence/'HavenGallery697/wall-ladder-cm.obj'
    assert ref(source)==read(source.parent/'sight-and-scale.json')['ladderStudy']['mesh']
    groups={s[2:]:int(s[2:] in ('guard','end_guard','end_post','post','ladder_rail','rung')) for s in source.read_text('ascii').splitlines() if s.startswith('g ')}
    haven=dict(asset='/Game/Inspection698/SM_HavenSignGallery',obj=ref(source),scale=1,groups=groups,
               slots=['Frame','Rail'],materials=['/Game/Wayfarer/Runtime/World/Materials/MI_wmat_'+n for n in ('0009','0011')])
    data=read(package/'data/binding.json')['newVisual']
    mine=dict(asset='/Game/Inspection698/SM_Bin011Access',obj=ref(package/data['obj']),scale=100,
              groups={'rail':0,'girder':0},slots=['Supports'],materials=['/Game/Wayfarer/Materials/Instances/MI_mat_0237'])
    assert mine['obj']['sha256']==data['sha256']
    for job,spec in [('haven',haven),('mine',mine)]:
        folder=out/job
        folder.mkdir(exist_ok=True,parents=True)
        verts=[];counts=[0]*len(spec['slots'])
        for line in Path(spec['obj']['path']).read_text('ascii').splitlines():
            t=line.split()
            if not t:continue
            if t[0]=='g':slot=spec['groups'][t[1]]
            if t[0]=='v':verts.append([float(a)*spec['scale'] for a in t[1:4]])
            if t[0]=='f':counts[slot]+=len(t)-3
        if job=='mine':assert sum(counts)==data['triangles']
        spec.update(counts=counts,boundsCm=[np.min(verts,axis=0).tolist(),np.max(verts,axis=0).tolist()])
        write(folder/'input.json',spec)


def prepare(job):
    folder=out/job
    spec=read(folder/'input.json')
    for phase in ('create','reopen'):
        if (folder/(phase+'.json')).exists():continue
        game.guard.idle(game.host)
        with game.reserve('texture'):
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                '-script='+str(L/'Tools/RockStation613/bin_bridge_asset.py'),*game.guard.FLAGS],
                game.host,phase,folder,dict(os.environ,WF637_LAB=str(L),WF637_PHASE=phase,WF698_LADDER=job,WAYFARER_COMMANDLET='1'))
    mesh=read(folder/'reopen.json')
    assert mesh==read(folder/'create.json') and mesh['counts']==spec['counts'] and mesh['objSHA']==spec['obj']['sha256']
    assert np.allclose(mesh['boundsCm'],spec['boundsCm'],atol=.035,rtol=0)
    write(folder/'asset.json',mesh)
    packed=read(base/'packaged-world/review.json')['actual'];table=Path(packed['path'])
    assert sha(table)==packed['sha256']
    assembly=read(table)
    if job=='mine':
        bridge=next(p for p in assembly['pieces'] if p['id']=='belt_mine/bridge637')
        row={k:bridge[k] for k in ('site','locationUeCm','xAxisUe','yAxisUe','zAxisUe','scale','forcedLod')}
        row.update(id='belt_mine/ladder691',asset=mesh['asset'],boundsUeCm=mesh['boundsCm'])
        assembly['pieces'].append(row);assembly['instances']=len(assembly['pieces'])
    if not (folder/'bundle/files.json').exists():
        game.bundle(folder,Path(mesh['asset'][6:]),'Access698'+job+'Cook',assembly=assembly)


def bind_test_meshes(name,raw):
    if name=='WayfarerOuterArt.cpp':
        path_check=b'!Path.StartsWith(TEXT("/Game/World428/"))'
        visual=b'P.VisualOnly=PadSupport'
        scope=b'const bool StudyLadder=P.Id==TEXT("belt_mine/ladder691") && P.Site==TEXT("belt_mine") && Path==TEXT("/Game/Inspection698/SM_Bin011Access") && P.Lod==1;'
        position=b'        FVector Position,X,Y,Z;'
        assert all(raw.count(anchor)==1 for anchor in (path_check,visual,position))
        return raw.replace(position,b'        '+scope+b'\n'+position).replace(path_check,b'(!StudyLadder && '+path_check+b')').replace(visual,b'P.VisualOnly=StudyLadder||PadSupport')
    anchor=b'    Hangars=Data->GetArrayField'
    assert name=='WayfarerWorld.cpp' and raw.count(anchor)==1
    addition=b'''    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerCanopy657"))){
    auto* GalleryMesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Inspection698/SM_HavenSignGallery.SM_HavenSignGallery"));
    if(!GalleryMesh)return false;
    auto* Gallery=NewObject<UStaticMeshComponent>(this,TEXT("HavenSignGallery698"));
    AddInstanceComponent(Gallery);Gallery->SetMobility(EComponentMobility::Movable);
    Gallery->SetupAttachment(Nodes.FindChecked(TEXT("wpart_00280")));
    Gallery->SetStaticMesh(GalleryMesh);Gallery->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Gallery->SetGenerateOverlapEvents(false);Gallery->SetCanEverAffectNavigation(false);Gallery->RegisterComponent();}
'''
    return raw.replace(anchor,addition+anchor)


def build():
    folder=out/'haven/build'
    folder.mkdir(exist_ok=True,parents=True)
    flight_audit.OUT=folder
    flight_audit.build(prepare=lambda:read(out/'haven/asset.json'),audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
        edit_names={'WayfarerWorld.cpp','WayfarerOuterArt.cpp'},edit_source=bind_test_meshes,marker='HavenSignGallery698')
    write(folder/'study-source.json',ref(Path(__file__)))
    write(folder/'study-patches.json',patch_hashes())


def patch_hashes():
    return {name:hashlib.sha256(bind_test_meshes(name,(L/probe.SOURCE/'Private'/name).read_bytes())).hexdigest()
            for name in ('WayfarerWorld.cpp','WayfarerOuterArt.cpp')}


def capture(job,h):
    folder=out/job; haven=job=='haven'
    compiled=out/'haven/build'
    meta=read(compiled/'build.json');binary=compiled/game.exe.name
    assert meta['hostRestored'] and sha(binary)==meta['sha']
    assert read(compiled/'study-patches.json')==patch_hashes()
    dest=folder/str(h)
    game.capture('Canopy657' if haven else 'Cavern615',binary=binary,folder=dest,
                 bundle_dir=folder/'bundle',height=h,seed=seed if haven else None,base_version=695)
    compare(job,h)


def compare(job,h):
    haven=job=='haven'
    dest=out/job/str(h)
    original=(evidence/'Spot695' if haven else evidence/'Foreground665')/'terminal/shipping'/str(h)
    name='haven-glass.png' if haven else 'berth-wide.png'
    original_frame=original/name
    assert sha(original_frame)==read(original/'originals.json')[name]
    def shot(f):
        return next(s for s in read(f/'phase-108.json')['presentationMetrics']['samples'] if s['file']==name)
    before_shot,after_shot=shot(original),shot(dest)
    keys=('eye','rotation','fov') if haven else ('camera','siteCameraCm','siteRoot','rotation','fov','phase','exposure','body')
    assert all(before_shot[k]==after_shot[k] for k in keys)
    assert sha(dest/name)==read(dest/'captures.json')['images'][name]
    before,after=[np.asarray(Image.open(p).convert('RGB'),dtype=int) for p in (original_frame,dest/name)]
    delta=np.abs(after-before).max(2)
    write(dest/'comparison.json',dict(original=ref(original_frame),candidate=ref(dest/name),
        pixelsAbove12=int((delta>12).sum()),sameRecordedCamera=True))


if __name__=='__main__':
    assert not (L/'Automation/stop-shipping-acceptance').exists()
    action=sys.argv[1]
    if action=='inputs':inputs()
    elif action=='prepare':prepare(sys.argv[2])
    elif action=='build':build()
    elif action=='capture':capture(sys.argv[2],int(sys.argv[3]))
    elif action=='compare':compare(sys.argv[2],int(sys.argv[3]))
    else:raise ValueError(action)
