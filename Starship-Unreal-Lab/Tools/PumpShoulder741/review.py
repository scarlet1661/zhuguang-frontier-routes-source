"""Import and cook the B shoulder in the asset host. Overlay only in a disposable Shipping copy."""
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

LAB=Path(__file__).resolve().parents[2]
E=LAB/'Automation/Evidence'
OUT=E/'PumpShoulder741'
if __name__=='__main__' and sys.argv[1:2]==['neck']:
    os.environ['WF_C02_NECK_STUDY']='1'
    del sys.argv[1]
NECK=os.environ.get('WF_C02_NECK_STUDY')=='1'
CHECKED=OUT/('neck-r2' if NECK else 'final-B')
PAINT=OUT/('final-B' if NECK else 'paint-restored')
COOK='PumpShoulder741NeckR2Cook' if NECK else 'PumpShoulder741FinalCook'
BASE=E/'PumpStation739/normal'
HOST=LAB/'Automation/Work/Release382Assets'
F='/Game/Wayfarer/Inspection592/Pump'
PRIVATE='/Game/Wayfarer/Inspection741/Pump'
MESH=F+'/Meshes/part_01700'
MI=PRIVATE+'/MI_C02_PipeLips_B'
ORM=PRIVATE+'/T_C02_PipeLips_ORM'
PARENT='/Game/Exterior408/Materials/M_K01_Surface'
PAK='zzzzPumpShoulder741_41_P'
POSES=['pump-ready.png','pump-withdraw.png']
TEXTURES=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-02-service-pump-v1/candidate-p0/textures'
SOURCE=E/'PumpCasing739r1'
sys.path[:0]=[str(LAB/'Tools/UI298'),str(LAB/'Tools/RockStation613'),str(LAB/'Tools')]


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def write(p,data):
    p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def relative(asset):
    return Path('Content')/(asset.removeprefix('/Game/')+'.uasset')


def prepare_orm():
    import numpy as np
    from PIL import Image
    src=TEXTURES/'T_K0102_Pump_ORM.png'
    bc=np.asarray(Image.open(TEXTURES/'T_K0102_Pump_BC.png').convert('RGB'))
    stock=np.asarray(Image.open(src).convert('RGB'))
    pixels=stock.copy()
    x,y,size=680,800,96
    tile=pixels[y:y+size,x:x+size]
    assert np.all(tile==[255,168,0]) and np.all(bc[y:y+size,x:x+size]==[88,126,131])
    xx,yy=np.meshgrid(np.arange(size)+x,np.arange(size)+y)
    clamp=lambda v: np.clip(v,0.,1.)
    strength=clamp((xx-704)/48)*clamp((775-xx)/14)*clamp((yy-800)/16)*clamp((895-yy)/16)
    tile[:,:,1]=np.rint(168-52*strength).astype('uint8')
    assert [pixels[848,i,1] for i in (704,728,752)]==[168,142,116]
    dest=OUT/'T_C02_PipeLips_ORM.png'
    Image.fromarray(pixels).save(dest)
    write(OUT/'finish.json',dict(originalORM=sha(src),privateORM=sha(dest),originalBC=sha(TEXTURES/'T_K0102_Pump_BC.png'),
          rectangle=[x,y,size,size],changedRoughnessTexels=int(np.sum(pixels[:,:,1]!=stock[:,:,1])),roughnessCodes=[168,116],
          baseColor='shared original BC',metallicAndAOUnchanged=True))


def lod_files():
    return [(Path(row['file']),row['triangles']) for row in read(CHECKED/'geometry.json')['lods']]


def editor(phase):
    import unreal as u
    from PumpMount739.review import native
    assert Path(u.Paths.project_dir()).resolve()==HOST.resolve() and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
    lib=u.EditorAssetLibrary
    edit=u.MaterialEditingLibrary
    prior=u.load_asset(F+'/Materials/MI_K0102_Pump')
    parent=u.load_asset(PARENT)
    assert isinstance(parent,u.Material) and prior.parent==parent, 'The actual released pump material must resolve'
    if phase=='import' and not lib.does_asset_exist(MI):
        assert not lib.does_asset_exist(ORM)
        task=u.AssetImportTask()
        task.filename=str(OUT/'T_C02_PipeLips_ORM.png')
        task.destination_path,task.destination_name=ORM.rsplit('/',1)
        task.automated=True
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        texture=u.load_asset(ORM)
        texture.set_editor_property('srgb',False)
        texture.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_MASKS)
        texture.set_editor_property('compression_no_alpha',True)
        assert lib.save_loaded_asset(texture,False)
        inst=lib.duplicate_asset(F+'/Materials/MI_K0102_Pump',MI)
        assert inst
        edit.set_material_instance_parent(inst,parent)
        edit.set_material_instance_texture_parameter_value(inst,'ORM',texture)
        edit.update_material_instance(inst)
        assert lib.save_loaded_asset(inst,False)
    native(phase,out=CHECKED,mesh_path=MESH,lod_files=lod_files(),material_path=MI)
    inst=u.load_asset(MI)
    tex=u.load_asset(ORM)
    assert edit.get_material_instance_texture_parameter_value(inst,'ORM')==tex
    assert tex.compression_settings==u.TextureCompressionSettings.TC_MASKS and not tex.srgb
    bc=u.load_asset(F+'/Textures/T_K0102_Pump_BC')
    assert inst.parent==parent and isinstance(bc,u.Texture2D)
    assert edit.get_material_instance_texture_parameter_value(inst,'BaseColor')==bc==edit.get_material_instance_texture_parameter_value(prior,'BaseColor')
    assert edit.get_material_instance_vector_parameter_value(inst,'Tint')==edit.get_material_instance_vector_parameter_value(prior,'Tint')
    assert all(edit.get_material_instance_scalar_parameter_value(inst,key)==edit.get_material_instance_scalar_parameter_value(prior,key)
               for key in ('RoughnessScale','MetallicScale'))
    result=read(CHECKED/(phase+'.json'))
    result.update(parent=parent.get_path_name(),sharedBC=bc.get_path_name(),roughnessMap=tex.get_path_name())
    write(CHECKED/(phase+'.json'),result)


def prepare(game):
    from Workflow.resource_budget import reserve
    for row in read(CHECKED/'geometry.json')['lods']:
        assert sha(Path(row['file']))==row['sha256']
    if not (OUT/'finish.json').is_file():
        prepare_orm()
    finish=read(OUT/'finish.json')
    assert finish['privateORM']==sha(OUT/'T_C02_PipeLips_ORM.png') and finish['originalORM']==sha(TEXTURES/'T_K0102_Pump_ORM.png')
    CHECKED.mkdir(parents=True,exist_ok=True)
    mesh=relative(MESH)
    stock=read(E/'PumpStation739/native-assets.json')['new'][mesh.as_posix()]
    hoststock=read(SOURCE/'host-restored.json')['sha256']
    shared=read(E/'Pump592/selected-assets.json')['assets']
    dependencies=[relative(s) for s in (F+'/Materials/MI_K0102_Pump',F+'/Textures/T_K0102_Pump_BC',F+'/Textures/T_K0102_Pump_ORM')]
    assert sha(LAB/mesh)==stock and sha(HOST/mesh)==hoststock
    assert all(sha(HOST/r)==shared[r.as_posix()]==sha(LAB/r) for r in dependencies)
    inputs=dict(meshSource=sha(CHECKED/'geometry.json'),finish=finish['privateORM'],hostStock=hoststock,officialStock=stock)
    products=[mesh,relative(MI),relative(ORM)]
    dependencies592=read(E/'Pump592/native/dependencies.json')
    material_files=[relative(PARENT),relative('/Game/Exterior408/Textures/T_BaseColor'),relative('/Game/Exterior408/Textures/T_ORM')]
    expected={r:dependencies592[r.as_posix()] for r in material_files}
    assert all(sha(LAB/r)==v for r,v in expected.items())
    inputs['parentAndDefaults']={r.as_posix():v for r,v in expected.items()}
    receipt=CHECKED/'native-ready.json'
    if receipt.is_file():
        assert read(receipt)['inputs']==inputs
        assert all(sha(CHECKED/'native'/r)==read(receipt)['products'][r.as_posix()] for r in products)
        if (CHECKED/'bundle/files.json').is_file():
            return
    game.guard.idle(HOST)
    reserved=CHECKED/'original-host.uasset'
    assert not reserved.exists() and all(not (HOST/r).exists() for r in products[1:])
    reused=PAINT/'native-ready.json'
    if reused.is_file():
        old=read(reused)
        assert old['inputs']['finish']==inputs['finish'] and old['inputs']['parentAndDefaults']==inputs['parentAndDefaults']
        assert read(PAINT/'reopen.json')['parent']==PARENT+'.M_K01_Surface'
        assert all(sha(PAINT/'native'/r)==old['products'][r.as_posix()] for r in products[1:])
    temporary=[]
    os.replace(HOST/mesh,reserved)
    try:
        for r,v in expected.items():
            target=HOST/r
            if not target.exists():
                target.parent.mkdir(exist_ok=True,parents=True)
                shutil.copy2(LAB/r,target)
                temporary.append(r)
            assert sha(target)==v
        if receipt.exists():
            for r in products:
                (HOST/r).parent.mkdir(exist_ok=True,parents=True)
                shutil.copy2(CHECKED/'native'/r,HOST/r)
        else:
            if reused.is_file():
                for r in products[1:]:
                    (HOST/r).parent.mkdir(exist_ok=True,parents=True)
                    shutil.copy2(PAINT/'native'/r,HOST/r)
            for phase in ('import','reopen'):
                with reserve('texture'):
                    game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                                   '-script='+str(Path(__file__).resolve()),*game.guard.FLAGS],HOST,phase,CHECKED,
                                  dict(os.environ,WF_C02_SHOULDER_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1'))
                assert (CHECKED/(phase+'.json')).is_file()
            opened=read(CHECKED/'reopen.json')
            assert opened==read(CHECKED/'import.json') and opened['parent']==PARENT+'.M_K01_Surface'
            base=read(SOURCE/'reopen.json')
            assert all(opened[k]==base[k] for k in ('slot','localBoundsCm','renderUVChannels','simpleCollisionShapes','screenSizes'))
            for r in products:
                (CHECKED/'native'/r).parent.mkdir(exist_ok=True,parents=True)
                shutil.copy2(HOST/r,CHECKED/'native'/r)
            write(receipt,dict(inputs=inputs,products={r.as_posix():sha(CHECKED/'native'/r) for r in products}))
        write(CHECKED/'asset.json',dict(asset=MESH,cookSinglePackageNoRefs=True))
        game.bundle(CHECKED,Path(MESH[6:]),COOK,assets_only=True,extra_assets=(MI,ORM),container_name=PAK)
        cooked=LAB/'Automation/Work'/COOK/'Windows/HostProject'/relative(MI)
        assert PARENT.encode() in cooked.read_bytes(), 'Shipping material lost its paint parent'
    finally:
        # Restore only the files this isolated import created or detached.
        os.replace(reserved,HOST/mesh)
        for r in products[1:]:
            if (HOST/r).is_file():
                (CHECKED/'host-output'/r).parent.mkdir(exist_ok=True,parents=True)
                os.replace(HOST/r,CHECKED/'host-output'/r)
        for r in temporary:
            target=HOST/r
            assert target.resolve().is_relative_to(HOST.resolve()) and sha(target)==expected[r]
            target.unlink()
        assert sha(HOST/mesh)==hoststock and sha(LAB/mesh)==stock
        assert all(sha(HOST/r)==shared[r.as_posix()]==sha(LAB/r) for r in dependencies)
        write(CHECKED/'host-restored.json',dict(hostSHA=hoststock,officialSHA=stock,sharedMaterialsIntact=True))


def build_candidate(game):
    from beacon_distance671 import build
    from Workflow.resource_budget import reserve
    from Workflow import plan
    current=E/'IndustrialSample740/normal'
    baseline=read(current/'static.json')
    name='WayfarerRuntime/Private/WayfarerPump592.h'
    src=LAB/plan.SOURCE/name
    assert sha(src)==baseline['sourceHashes'][name]
    original=src.read_bytes()
    old=b'  if(Count!=1||!C||C->GetCollisionEnabled()!=ECollisionEnabled::NoCollision||!C->GetStaticMesh()||C->GetStaticMesh()->GetPathName()!=P.Original||C->OverrideMaterials.Num()!=0||!M||M->GetStaticMaterials().Num()!=1||!M->GetMaterial(0)||M->GetMaterial(0)->GetPathName()!=TEXT("/Game/Wayfarer/Inspection592/Pump/Materials/MI_K0102_Pump.MI_K0102_Pump")){'
    new=b'''  auto* Material = M && M->GetStaticMaterials().Num()==1 ? M->GetMaterial(0) : nullptr;
  const FString MaterialPath = Material ? Material->GetPathName() : FString();
  const bool MatchesPumpMaterial = MaterialPath==TEXT("/Game/Wayfarer/Inspection592/Pump/Materials/MI_K0102_Pump.MI_K0102_Pump")
      || (FCString::Strcmp(P.Id,TEXT("part_01700"))==0 && MaterialPath==TEXT("/Game/Wayfarer/Inspection741/Pump/MI_C02_PipeLips_B.MI_C02_PipeLips_B"));
  if(Count!=1||!C||C->GetCollisionEnabled()!=ECollisionEnabled::NoCollision||!C->GetStaticMesh()||C->GetStaticMesh()->GetPathName()!=P.Original||C->OverrideMaterials.Num()!=0||!MatchesPumpMaterial){'''
    if b'\r\n' in original:
        new=new.replace(b'\n',b'\r\n')
    assert original.count(old)==1
    candidate=OUT/'isolated-source'/name
    candidate.parent.mkdir(parents=True,exist_ok=True)
    candidate.write_bytes(original.replace(old,new))
    pins={k:LAB/v for k,v in read(current/'acceptance-plan.json')['options']['baseline_sources'].items()}
    assert all(sha(p)==baseline['sourceHashes'][k] for k,p in pins.items())
    pins[name]=candidate
    want=dict(baseline['sourceHashes'])
    want[name]=sha(candidate)
    dst=OUT/'build-shipping'
    if not (dst/'build.json').is_file():
        with reserve('build'):
            build(dst,740,isolated_sources=pins)
    record=read(dst/'build.json')
    assert record['ordinarySources'] and record['hostRestored'] and record['sourceHashes']==want
    assert sha(dst/record['binary'])==record['sha256'] and sha(src)==baseline['sourceHashes'][name]
    write(OUT/'binding-check.json',dict(source=name,baseline=sha(src),candidate=sha(candidate),
          isolatedExecutable=record['sha256'],scope='Only part_01700 may use its private pipe-lip finish. The same single original material remains valid.'))


def capture(game,h):
    folder=CHECKED/'candidate'/str(h)
    if (folder/'captures.json').is_file():
        return
    release=read(E/'IndustrialSample740/normal/static.json')
    before=read(BASE/'static.json')
    # MAIN740 only added the separate station rack; the pump component, audit
    # cameras and original pump containers match the photographed MAIN739.
    source=['WayfarerPumpCore737Audit.inl','WayfarerCabinPresentation.cpp']
    keys=[k for k in before['sourceHashes'] if Path(k).name in source]
    assert len(keys)==2 and all(release['sourceHashes'][k]==before['sourceHashes'][k] for k in keys)
    pak=read(E/'PumpTray739/combined/files.json')
    for n,v in pak.items():
        key='WayfarerCandidate/Content/Paks/'+n
        assert release['hashes'][key]==before['hashes'][key]==v
    record=read(OUT/'build-shipping/build.json')
    binary=OUT/'build-shipping'/record['binary']
    assert sha(binary)==record['sha256']
    game.capture('PumpCore737',binary=binary,folder=folder,bundle_dir=CHECKED/'bundle',height=h,seed=BASE/'shipping'/str(h)/'crew-seed.json',
                 base_version=740,fixed_step=True,expected_images=POSES)


def main():
    import release
    from candidate_review import game,observe_stop_request
    observe_stop_request()
    for command in sys.argv[1:]:
        if command=='prepare':
            prepare(game)
        elif command=='build':
            build_candidate(game)
        elif command in ('720','1080'):
            capture(game,int(command))
        else:
            raise ValueError(command)


if os.environ.get('WF_C02_SHOULDER_PHASE'):
    editor(os.environ['WF_C02_SHOULDER_PHASE'])
elif __name__=='__main__':
    main()

