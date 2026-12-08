"""MAIN415: two frozen starboard meshes; private shoulder MI, unchanged port cowl MI."""
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
HOST = LAB / 'Automation/Work/Exterior415Assets'
FOLDER = '/Game/Exterior412'
DIGEST = 'e70dc447605a4d92bb4f5d349ccd8aa0fdb2129636d0ca74384dc1d2f9919da0'
loader = importlib.util.spec_from_file_location('receive412', LAB/'Tools/Exterior412/receive.py')
r = importlib.util.module_from_spec(loader); loader.loader.exec_module(r)
PACKAGE, SLOTS, require, sha = r.PACKAGE, r.SLOTS, r.require, r.sha
CHANNELS = {'bc': ('K01Starboard_BC', True, 'TC_DEFAULT', 'SAMPLERTYPE_COLOR'),
            'orm': ('K01Starboard_ORM', False, 'TC_MASKS', 'SAMPLERTYPE_MASKS')}
PLAN = r.read(r.OUT/DIGEST/'input-plan.json')

def source_file(name):
    return r.package_file(PACKAGE, name)

def specification():
    return r.normalize(r.read(source_file('data/candidate.json')))

def validate_spec(spec, digest):
    require(digest == DIGEST and sha(source_file('SHA256SUMS.txt')) == DIGEST, 'Frozen identity changed')
    require(spec == specification(), 'Specification changed')
    r.layout(spec)
    for item in PLAN['parts'] + PLAN['textures']:
        require(sha(Path(item['file'])) == item['sha256'], 'Consumed frozen asset changed')
    return SLOTS

def binding_paths(pid, spec, actual_slots, private_paths=None):
    return r.binding_paths(pid, actual_slots)

def create_materials(digest):
    import unreal as u
    require(Path(u.Paths.project_dir()).resolve() == HOST.resolve(), 'Isolated host required')
    spec = specification(); validate_spec(spec, digest)
    lib, edit, tools = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.AssetToolsHelpers.get_asset_tools()
    textures = {}
    for key, name in spec['textures'].items():
        asset, srgb, compression, _ = CHANNELS[key]
        dest = FOLDER+'/Textures/T_'+asset
        if lib.does_asset_exist(dest):
            # The failed first attempt saved only these two textures. Recovery
            # pins their bytes before launching; do not reimport or resave them.
            import os
            require(os.environ.get('WF415_RESUME_TEXTURES')=='1','Existing texture refused')
            textures[key]=u.load_asset(dest)
            continue
        task = u.AssetImportTask(); task.filename = str(source_file(name))
        task.destination_path = FOLDER+'/Textures'; task.destination_name = 'T_'+asset
        task.automated = True; task.save = False; task.replace_existing = False
        tools.import_asset_tasks([task])
        require(len(task.imported_object_paths)==1 and task.imported_object_paths[0].split('.')[0]==dest, 'Unexpected imported texture')
        tex = u.load_asset(dest)
        require(isinstance(tex,u.Texture2D), 'Texture missing')
        tex.set_editor_property('srgb',srgb)
        tex.set_editor_property('compression_settings',getattr(u.TextureCompressionSettings,compression))
        tex.set_editor_property('never_stream',False)
        require(lib.save_loaded_asset(tex,False),'Texture save failed')
        textures[key] = tex
    parent = u.load_asset(r.PARENT)
    require(isinstance(parent,u.Material),'Existing parent missing')
    path = FOLDER+'/Materials/MI_K01StarboardShoulder'
    require(not lib.does_asset_exist(path),'Do not overwrite MI')
    mi = tools.create_asset('MI_K01StarboardShoulder',FOLDER+'/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
    edit.set_material_instance_parent(mi,parent)
    for key,param in [('bc','BaseColor'),('orm','ORM')]:
        # UE5.8 MaterialEditingLibrary.cpp:1507 leaves bResult=false even after
        # SetTextureParameterValueEditorOnly. Validate the actual stored value.
        edit.set_material_instance_texture_parameter_value(mi,param,textures[key])
        require(edit.get_material_instance_texture_parameter_value(mi,param)==textures[key],'Texture override failed: '+param)
    for param in ['MetallicScale','RoughnessScale']:
        edit.set_material_instance_scalar_parameter_value(mi,param,1.)
        require(edit.get_material_instance_scalar_parameter_value(mi,param)==1.,'Scalar override failed')
    edit.update_material_instance(mi)
    require(lib.save_loaded_asset(mi,False),'MI save failed')
    return spec,SLOTS,{PLAN['shoulderRole']:mi,'K01Port':u.load_asset('/Game/Exterior408/Materials/MI_K01Port')}

def bind_imported_mesh(mesh,pid,spec,approved,roles):
    import unreal as u
    require(Path(u.Paths.project_dir()).resolve()==HOST.resolve(),'Isolated host required')
    slots=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    paths=binding_paths(pid,spec,slots)
    for i,path in enumerate(paths):
        material=u.load_asset(path)
        require(isinstance(material,u.MaterialInterface),'Missing material')
        mesh.set_material(i,material)
    require(u.EditorAssetLibrary.save_loaded_asset(mesh,False),'Mesh save failed')

def inspect_material():
    import unreal as u
    mi=u.load_asset(FOLDER+'/Materials/MI_K01StarboardShoulder')
    require(mi.parent.get_path_name().split('.')[0]==r.PARENT,'Parent changed')
    settings={p:u.MaterialEditingLibrary.get_material_instance_texture_parameter_value(mi,p).get_path_name().split('.')[0] for p in ['BaseColor','ORM']}
    require(settings=={'BaseColor':FOLDER+'/Textures/T_K01Starboard_BC','ORM':FOLDER+'/Textures/T_K01Starboard_ORM'},'Texture override missing')
    return settings
