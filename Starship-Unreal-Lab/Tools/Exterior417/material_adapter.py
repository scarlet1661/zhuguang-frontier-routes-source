"""MAIN417: one material-only hull replacement in a private NullRHI host."""
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]
HOST=LAB/'Automation/Work/Exterior417Assets'
OUT=LAB/'Automation/Evidence/Exterior417'
FOLDER='/Game/Exterior417'
DIGEST='b83302432d861b4c3b978693ab3bdb0cbab652af3373d1aea17e0a7b200a28b9'
PACKAGE=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-starboard-hull-p0'
loader=importlib.util.spec_from_file_location('receive412',LAB/'Tools/Exterior412/receive.py')
r=importlib.util.module_from_spec(loader);loader.loader.exec_module(r)
require,sha=r.require,r.sha
SLOTS={'part_02484':['mat_0237','mat_0239','mat_0241','mat_k01port','mat_k01starboardhull']}
PARENT='/Game/Exterior408/Materials/M_K01_Surface'
MI='MI_K01StarboardHullFore'
CHANNELS={'bc':('K01StarboardHullFore_BC',True,'TC_DEFAULT','SAMPLERTYPE_COLOR'),
          'orm':('K01StarboardHullFore_ORM',False,'TC_MASKS','SAMPLERTYPE_MASKS')}
def source_file(name):return r.package_file(PACKAGE,name)
def specification():
    s=r.read(source_file('data/candidate.json'))
    return dict(s,textures={k:s['materials']['K01StarboardHullFore'][k] for k in CHANNELS})
def dependencies():
    names=['Content/Exterior408/Materials/M_K01_Surface.uasset','Content/Exterior408/Materials/MI_K01Port.uasset']
    names += ['Content/Exterior408/Textures/T_'+c+'.uasset' for c in ['BaseColor','ORM']]
    names += ['Content/Wayfarer/Materials/Instances/MI_'+s+'.uasset' for s in SLOTS['part_02484'][:3]]
    names += ['Content/Wayfarer/Materials/M_Industrial.uasset']
    names += ['Content/Wayfarer/Textures/tex_'+c+'.uasset' for c in ['000','001','002']]
    return {n:sha(LAB/n) for n in names}
def validate_spec(spec,digest):
    require(digest==DIGEST and sha(source_file('SHA256SUMS.txt'))==digest,'Frozen manifest changed')
    require(spec==specification() and set(spec['parts'])=={'part_02484'},'Unexpected parts')
    require(list(spec['parts']['part_02484']['slotMaterials'])==SLOTS['part_02484'],'Slot order changed')
    receipt=r.read(OUT/'cpu.json')
    require(receipt['passed'] and receipt['candidateManifestSha256']==DIGEST,'CPU delta receipt required')
    for p,h in receipt['consumed'].items():require(sha(Path(p))==h,'Consumed input changed: '+p)
    return SLOTS
def binding_paths(pid,spec,actual_slots,private_paths=None):
    require(pid=='part_02484' and actual_slots==SLOTS[pid],'Unexpected binding')
    return ['/Game/Wayfarer/Materials/Instances/MI_'+s for s in actual_slots[:3]]+[
        '/Game/Exterior408/Materials/MI_K01Port',FOLDER+'/Materials/'+MI]
def create_materials(digest):
    import unreal as u
    require(Path(u.Paths.project_dir()).resolve()==HOST.resolve(),'Isolated host required')
    spec=specification();validate_spec(spec,digest)
    lib,edit,tools=u.EditorAssetLibrary,u.MaterialEditingLibrary,u.AssetToolsHelpers.get_asset_tools()
    texs={}
    for k,n in spec['textures'].items():
        name,srgb,comp,_=CHANNELS[k];dest=FOLDER+'/Textures/T_'+name
        require(not lib.does_asset_exist(dest),'Existing texture refused')
        t=u.AssetImportTask();t.filename=str(source_file(n));t.destination_path=FOLDER+'/Textures';t.destination_name='T_'+name
        t.automated=True;t.save=False;t.replace_existing=False;tools.import_asset_tasks([t])
        require(len(t.imported_object_paths)==1 and t.imported_object_paths[0].split('.')[0]==dest,'Unexpected texture')
        tex=u.load_asset(dest);tex.set_editor_property('srgb',srgb);tex.set_editor_property('compression_settings',getattr(u.TextureCompressionSettings,comp));tex.set_editor_property('never_stream',False)
        require(lib.save_loaded_asset(tex,False),'Texture save failed');texs[k]=tex
    require(not lib.does_asset_exist(FOLDER+'/Materials/'+MI),'Existing MI refused')
    mi=tools.create_asset(MI,FOLDER+'/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
    edit.set_material_instance_parent(mi,u.load_asset(PARENT))
    for k,p in [('bc','BaseColor'),('orm','ORM')]:
        edit.set_material_instance_texture_parameter_value(mi,p,texs[k])
        require(edit.get_material_instance_texture_parameter_value(mi,p)==texs[k],'Texture parameter failed')
    base=u.load_asset('/Game/Exterior408/Materials/MI_K01Port')
    for p in ['MetallicScale','RoughnessScale']:
        v=edit.get_material_instance_scalar_parameter_value(base,p);edit.set_material_instance_scalar_parameter_value(mi,p,v)
        require(edit.get_material_instance_scalar_parameter_value(mi,p)==v,'Scalar parameter failed')
    edit.update_material_instance(mi);require(lib.save_loaded_asset(mi,False),'MI save failed')
    return spec,SLOTS,{'K01StarboardHullFore':mi,'K01Port':base}
def bind_imported_mesh(mesh,pid,spec,approved,roles):
    import unreal as u
    slots=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    for i,p in enumerate(binding_paths(pid,spec,slots)):
        m=u.load_asset(p);require(isinstance(m,u.MaterialInterface),'Missing '+p);mesh.set_material(i,m)
    require(u.EditorAssetLibrary.save_loaded_asset(mesh,False),'Mesh save failed')
def inspect_material():
    import unreal as u
    e=u.MaterialEditingLibrary;mi=u.load_asset(FOLDER+'/Materials/'+MI);base=u.load_asset('/Game/Exterior408/Materials/MI_K01Port')
    require(mi.parent.get_path_name().split('.')[0]==PARENT,'Wrong parent')
    tex={p:e.get_material_instance_texture_parameter_value(mi,p).get_path_name().split('.')[0] for p in ['BaseColor','ORM']}
    require(tex=={p:FOLDER+'/Textures/T_'+CHANNELS[k][0] for k,p in [('bc','BaseColor'),('orm','ORM')]},'Wrong textures')
    scalars={p:e.get_material_instance_scalar_parameter_value(mi,p) for p in ['MetallicScale','RoughnessScale']}
    require(all(v==e.get_material_instance_scalar_parameter_value(base,p) for p,v in scalars.items()),'Scalar differs from installed left')
    return dict(textures=tex,scalars=scalars)
