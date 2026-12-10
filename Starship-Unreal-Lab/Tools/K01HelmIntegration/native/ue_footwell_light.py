"""Create the footwell's world-space transmission mask in the isolated asset project."""
import json
import os
from pathlib import Path
import unreal as U

out=Path(os.environ['K01_NATIVE_OUT'])
# Half width across the ship of the dimmed box. 55 cm was the first fit; the shoe scuff inserts reach 88 cm.
HALF_Y=float(os.environ.get('K01_FOOTWELL_HALF_Y','55'))
# Optional deck slab "halfY,topZ[,halfX,marginX]" in world centimetres, e.g. "90,41,31,8". Unset keeps the single box.
# The whole cockpit deck lies below Z 41, so the slab's fore-aft reach decides how much deck outside the footwell dims:
# 48/28 (the main box's reach) also dimmed a lit patch beside the seat; 31/8 ends at the scuff inserts (X 779..833).
FLOOR=tuple(float(v) for v in os.environ['K01_FOOTWELL_FLOOR'].split(',')) if os.environ.get('K01_FOOTWELL_FLOOR') else None
# The runtime sets FFootCenter to (810,0,62); the slab height is expressed against that Z.
FOOT_CENTER_Z=62.0;FLOOR_HALF_Z=20.0;FLOOR_MARGIN_Z=3.0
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


def box(source,half,margin,y):
    """0 inside the box, rising to 1 across the soft margin outside it."""
    absolute=node(U.MaterialExpressionAbs,-850,y);wire(source,absolute,'')
    edge=node(U.MaterialExpressionSubtract,-650,y);wire(absolute,edge,'A');wire(constant3(half,-850,y+180),edge,'B')
    dist=node(U.MaterialExpressionDivide,-430,y);wire(edge,dist,'A');wire(constant3(margin,-650,y+180),dist,'B')
    channels=[]
    for i,axis in enumerate('rgb'):
        part=node(U.MaterialExpressionComponentMask,-210,y+i*100-40)
        for c in 'rgba':part.set_editor_property(c,c==axis)
        wire(dist,part,'');channels.append(part)
    xy=node(U.MaterialExpressionMax,0,y);wire(channels[0],xy,'A');wire(channels[1],xy,'B')
    xyz=node(U.MaterialExpressionMax,180,y+30);wire(xy,xyz,'A');wire(channels[2],xyz,'B')
    step=node(U.MaterialExpressionSmoothStep,360,y+30)
    step.set_editor_property('const_min',0.0);step.set_editor_property('const_max',1.0);wire(xyz,step,'Value')
    return step


transition=box(offset,(48,HALF_Y,35),(28,25,24),-100)
if FLOOR:
    # A thin slab along the deck only: the scuff inserts lie flat at Z 36..39 and reach 88 cm across, while the
    # knee surrounds and inlet vanes stand above Z 45 at the same width and must keep their light.
    half_y,top_z=FLOOR[:2];half_x,margin_x=FLOOR[2:] if len(FLOOR)==4 else (48.0,28.0)
    drop=FOOT_CENTER_Z-(top_z-FLOOR_HALF_Z)
    lowered=node(U.MaterialExpressionAdd,-1060,500);wire(offset,lowered,'A');wire(constant3((0,0,drop),-1300,560),lowered,'B')
    slab=box(lowered,(half_x,half_y,FLOOR_HALF_Z),(margin_x,12,FLOOR_MARGIN_Z),500)
    both=node(U.MaterialExpressionMin,500,200);wire(transition,both,'A');wire(slab,both,'B')
    transition=both
transmission=node(U.MaterialExpressionScalarParameter,340,150)
transmission.set_editor_property('parameter_name','Transmission');transmission.set_editor_property('default_value',.14)
result=node(U.MaterialExpressionLinearInterpolate,620,-40);result.set_editor_property('const_b',1.0)
wire(transmission,result,'A');wire(transition,result,'Alpha')
if not edit.connect_material_property(result,'',U.MaterialProperty.MP_EMISSIVE_COLOR):raise ValueError('Light function emissive')
edit.recompile_material(mat);assets.save_loaded_asset(mat,False)
(out/'footwell-light.json').write_text(json.dumps({'asset':mat.get_path_name(),'domain':str(mat.get_editor_property('material_domain')),
 'forceAtlas':mat.get_editor_property('force_compatible_with_light_function_atlas'),
 'positionInput':'AbsoluteWorldPosition at scene-depth receiver, world centimetres','centerParameter':'FFootCenter',
 'transmissionParameter':'Transmission','defaultTransmission':.14,'halfExtentsCm':[48,HALF_Y,35],
 'softMarginsCm':[28,25,24],'floorSlab':None if not FLOOR else {'halfExtentsCm':[FLOOR[2] if len(FLOOR)==4 else 48.0,FLOOR[0],FLOOR_HALF_Z],'topZCm':FLOOR[1],'softMarginsCm':[FLOOR[3] if len(FLOOR)==4 else 28.0,12,FLOOR_MARGIN_Z],'assumedCenterZCm':FOOT_CENTER_Z,'combine':'min with the main box'},'outside':1,'transition':'3t^2-2t^3 for saturated max of normalized axis distances'},indent=1),encoding='utf8')
