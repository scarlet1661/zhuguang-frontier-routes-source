"""Create the footwell's world-space transmission mask in the isolated asset project."""
import json
import os
from pathlib import Path
import unreal as U

out=Path(os.environ['K01_NATIVE_OUT'])
folder='/Game/K01HelmNative/Materials';name='M_K01_FootwellWindowTransmission'
assets=U.EditorAssetLibrary;edit=U.MaterialEditingLibrary
path=folder+'/'+name
mat=assets.load_asset(path) if assets.does_asset_exist(path) else U.AssetToolsHelpers.get_asset_tools().create_asset(name,folder,U.Material,U.MaterialFactoryNew())
mat.set_editor_property('material_domain',U.MaterialDomain.MD_LIGHT_FUNCTION)
mat.set_editor_property('force_compatible_with_light_function_atlas',False)
edit.delete_all_material_expressions(mat)


def node(cls,x,y):
    return edit.create_material_expression(mat,cls,x,y)


def wire(source,target,socket,port=''):
    if not edit.connect_material_expressions(source,port,target,socket):
        raise ValueError(f'{source.get_name()} {port} -> {target.get_name()} {socket}')


def constant3(rgb,x,y):
    a=node(U.MaterialExpressionConstant3Vector,x,y)
    a.set_editor_property('constant',U.LinearColor(*rgb,1))
    return a


world=node(U.MaterialExpressionWorldPosition,-1300,-100)
center=node(U.MaterialExpressionVectorParameter,-1300,80);center.set_editor_property('parameter_name','FFootCenter')
center.set_editor_property('default_value',U.LinearColor(0,0,0,1))
offset=node(U.MaterialExpressionSubtract,-1060,-100);wire(world,offset,'A');wire(center,offset,'B')
absolute=node(U.MaterialExpressionAbs,-850,-100);wire(offset,absolute,'')
edge=node(U.MaterialExpressionSubtract,-650,-100);wire(absolute,edge,'A');wire(constant3((48,55,35),-850,80),edge,'B')
dist=node(U.MaterialExpressionDivide,-430,-100);wire(edge,dist,'A');wire(constant3((28,25,24),-650,80),dist,'B')
channels=[]
for i,axis in enumerate('rgb'):
    part=node(U.MaterialExpressionComponentMask,-210,i*100-140)
    for c in 'rgba':part.set_editor_property(c,c==axis)
    wire(dist,part,'');channels.append(part)
xy=node(U.MaterialExpressionMax,0,-100);wire(channels[0],xy,'A');wire(channels[1],xy,'B')
xyz=node(U.MaterialExpressionMax,180,-70);wire(xy,xyz,'A');wire(channels[2],xyz,'B')
transition=node(U.MaterialExpressionSmoothStep,360,-70)
transition.set_editor_property('const_min',0.0);transition.set_editor_property('const_max',1.0);wire(xyz,transition,'Value')
transmission=node(U.MaterialExpressionScalarParameter,340,150)
transmission.set_editor_property('parameter_name','Transmission');transmission.set_editor_property('default_value',.14)
result=node(U.MaterialExpressionLinearInterpolate,620,-40);result.set_editor_property('const_b',1.0)
wire(transmission,result,'A');wire(transition,result,'Alpha')
if not edit.connect_material_property(result,'',U.MaterialProperty.MP_EMISSIVE_COLOR):raise ValueError('Light function emissive')
edit.recompile_material(mat);assets.save_loaded_asset(mat,False)
(out/'footwell-light.json').write_text(json.dumps({'asset':mat.get_path_name(),'domain':str(mat.get_editor_property('material_domain')),
 'forceAtlas':mat.get_editor_property('force_compatible_with_light_function_atlas'),
 'positionInput':'AbsoluteWorldPosition at scene-depth receiver, world centimetres','centerParameter':'FFootCenter',
 'transmissionParameter':'Transmission','defaultTransmission':.14,'halfExtentsCm':[48,55,35],
 'softMarginsCm':[28,25,24],'outside':1,'transition':'3t^2-2t^3 for saturated max of normalized axis distances'},indent=1),encoding='utf8')
