"""Stage/reopen a private slot-0 parent, with a single rock-space map shared by the two photo layers."""
import json
import os
from pathlib import Path
import unreal as u

lab=Path(os.environ['WF_CAVERN613_LAB'])
out=lab/'Automation/Evidence/RockStation614/surface'
photo=os.environ['WF_CAVERN_FABRIC_PHOTO']=='1'
if photo:out=out/'photo'
assert Path(u.Paths.project_dir()).resolve()==lab/'Automation/Work/Release382Assets'
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
phase=os.environ['WF_CAVERN_PHASE']
assert phase in ('stage','reopen')
lib,edit=u.EditorAssetLibrary,u.MaterialEditingLibrary
root='/Game/World428/RockStation614'
mesh=u.load_asset('/Game/World428/RockStation613/LaunchChannel/SM_W14_MotherRock')
natural=mesh.get_material(0)
assert natural.get_path_name().startswith('/Game/World428/RockStation613/MI_CavernNatural.')
assert mesh.get_material(1).get_name()=='MI_CavernCut'
suffix='Photo' if photo else ''
tex_name=root+'/T_CavernFabric'+suffix
mat_name=root+'/M_CavernFabric'+suffix
base='/Game/World428/RockMaterial578/Materials/M_W14_RockTwoScale'
assert phase!='stage' or natural.parent.get_path_name().split('.')[0]==base,natural.parent.get_path_name()

def samples(mat):
    seen={}
    def walk(node):
        if not node or node.get_path_name() in seen:return
        seen[node.get_path_name()]=node
        for prev in edit.get_inputs_for_material_expression(mat,node):walk(prev)
    for slot in ('MP_BASE_COLOR','MP_NORMAL','MP_ROUGHNESS','MP_AMBIENT_OCCLUSION'):
        walk(edit.get_material_property_input_node(mat,getattr(u.MaterialProperty,slot)))
    return [n for n in seen.values() if isinstance(n,u.MaterialExpressionTextureSampleParameter2D)]

if phase=='stage':
    lib.make_directory(root)
    if not lib.does_asset_exist(tex_name):
        task=u.AssetImportTask()
        task.filename=str(out/('T_CavernFabric'+suffix+'.png'));task.destination_path=root;task.automated=True
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex=u.load_asset(tex_name)
    tex.set_editor_property('srgb',False)
    tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_BC7)
    tex.set_editor_property('address_x',u.TextureAddress.TA_WRAP);tex.set_editor_property('address_y',u.TextureAddress.TA_WRAP)
    assert lib.save_loaded_asset(tex,False)
    if not lib.does_asset_exist(mat_name):
        mat=lib.duplicate_asset(base,mat_name)
        photo_nodes=samples(mat)
        macro=next(n for n in photo_nodes if n.texture.get_name()=='T_W14_RockMacro_M')
        existing=[n for n in photo_nodes if n!=macro]
        assert len(existing)==6
        def node(cls,**props):
            obj=edit.create_material_expression(mat,cls)
            for k,v in props.items():obj.set_editor_property(k,v)
            return obj
        def link(a,pin,b,input_name):
            assert edit.connect_material_expressions(a,pin,b,input_name),(a,pin,b,input_name)
        def op(cls,a,b):
            v=node(cls);link(a,'',v,'A');link(b,'',v,'B');return v
        world=node(u.MaterialExpressionWorldPosition)
        local=node(u.MaterialExpressionTransformPosition,transform_source_type=u.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD,
                   transform_type=u.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
        link(world,'',local,'')
        def axis(x,y,z):
            direction=node(u.MaterialExpressionConstant3Vector,constant=u.LinearColor(x/19000.,y/19000.,z/19000.,1.))
            return op(u.MaterialExpressionDotProduct,local,direction)
        # Two oblique planes define one continuous stratigraphic coordinate system on the whole rock.
        uv=op(u.MaterialExpressionAppendVector,axis(.78,.63,0),axis(-.19,.23,.95))
        link(uv,'',macro,'UVs');macro.set_editor_property('texture',tex)
        rg=node(u.MaterialExpressionComponentMask,r=True,g=True);link(macro,'RGB',rg,'')
        centred=op(u.MaterialExpressionSubtract,rg,node(u.MaterialExpressionConstant,r=.5))
        offset=op(u.MaterialExpressionMultiply,centred,node(u.MaterialExpressionConstant,r=1.6))
        for sampler in existing:
            prev=[n for n in edit.get_inputs_for_material_expression(mat,sampler) if n]
            assert len(prev)==1 and prev[0]
            link(op(u.MaterialExpressionAdd,prev[0],offset),'',sampler,'UVs')
        edit.recompile_material(mat)
        assert lib.save_loaded_asset(mat,False)
    mat=u.load_asset(mat_name)
    edit.set_material_instance_parent(natural,mat)
    edit.set_material_instance_texture_parameter_value(natural,'Macro',tex)
    edit.set_material_instance_scalar_parameter_value(natural,'ToneAmount',.85)
    edit.update_material_instance(natural)
    assert lib.save_loaded_asset(natural,False)
    if photo:
        # Portable asset for the final cavern mesh; original host instance is restored after cook.
        fixed_path=root+'/MI_CavernNaturalPhoto'
        if not lib.does_asset_exist(fixed_path):
            assert lib.save_loaded_asset(lib.duplicate_asset(natural.get_path_name(),fixed_path),False)
        fixed=u.load_asset(fixed_path)
        assert fixed.parent==mat and edit.get_material_instance_texture_parameter_value(fixed,'Macro')==tex

assert natural.parent.get_path_name().split('.')[0]==mat_name
assert edit.get_material_instance_texture_parameter_value(natural,'Macro').get_path_name().split('.')[0]==tex_name
assert len(samples(natural.parent))==7
for k,v in {'DetailTiling':420.,'SecondTiling':168.,'ToneAmount':.85,'CrackDarken':0.,'MacroNormal':0.}.items():
    assert abs(edit.get_material_instance_scalar_parameter_value(natural,k)-v)<1.e-4,k
textures={k:edit.get_material_instance_texture_parameter_value(natural,k).get_path_name() for k in ('DetailBC','DetailN','DetailORM')}
assert all('/RockMaterial578/' in p for p in textures.values())
record=dict(mesh=mesh.get_path_name(),cutSlot=mesh.get_material(1).get_path_name(),parent=natural.parent.get_path_name(),
            sampledTextures=textures,textureLookups=7,localFabricPeriodMetres=190,stage=phase,installed=False)
(out/(phase+'.json')).write_text(json.dumps(record,indent=2),'utf8')
