"""Two fixed R2 textures and one instance of the installed surface shader."""
import common as c
FOLDER='/Game/Exterior423'
PARENT='/Game/Exterior408/Materials/M_K01_Surface'
MI=FOLDER+'/Materials/MI_K01TopAftR2'
CHANNELS={'BaseColor':('BC',True,'TC_DEFAULT'),'ORM':('ORM',False,'TC_MASKS')}
def create():
    import unreal as u
    lib,edit,tools=u.EditorAssetLibrary,u.MaterialEditingLibrary,u.AssetToolsHelpers.get_asset_tools()
    textures={}
    for param,(channel,srgb,compression) in CHANNELS.items():
        name='T_K01TopAftR2_'+channel;dest=FOLDER+'/Textures/'+name
        source=c.PACKAGE/'textures'/(name+'.png')
        c.require(c.sha(source)==c.read(c.CPU)['textures'][channel]['sha256'],'Texture identity changed')
        c.require(not lib.does_asset_exist(dest),'Existing texture refused')
        task=u.AssetImportTask();task.filename=str(source);task.destination_path=FOLDER+'/Textures';task.destination_name=name
        task.automated=True;task.save=False;task.replace_existing=False
        tools.import_asset_tasks([task]);c.require(len(task.imported_object_paths)==1 and task.imported_object_paths[0].split('.')[0]==dest,'Unexpected texture import')
        tex=u.load_asset(dest);tex.set_editor_property('srgb',srgb);tex.set_editor_property('compression_settings',getattr(u.TextureCompressionSettings,compression));tex.set_editor_property('never_stream',False)
        c.require(lib.save_loaded_asset(tex,False),'Texture save failed');textures[param]=tex
    c.require(not lib.does_asset_exist(MI),'Existing MI refused')
    mi=tools.create_asset('MI_K01TopAftR2',FOLDER+'/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
    edit.set_material_instance_parent(mi,u.load_asset(PARENT))
    for param,tex in textures.items():edit.set_material_instance_texture_parameter_value(mi,param,tex)
    for param in ('MetallicScale','RoughnessScale'):edit.set_material_instance_scalar_parameter_value(mi,param,1.0)
    edit.update_material_instance(mi);c.require(lib.save_loaded_asset(mi,False),'MI save failed')
def inspect():
    import unreal as u
    edit=u.MaterialEditingLibrary;mi=u.load_asset(MI)
    c.require(mi.parent.get_path_name().split('.')[0]==PARENT,'Wrong existing parent')
    result={}
    for param,(channel,srgb,compression) in CHANNELS.items():
        tex=edit.get_material_instance_texture_parameter_value(mi,param)
        c.require(tex.get_path_name().split('.')[0]==FOLDER+'/Textures/T_K01TopAftR2_'+channel,'Wrong texture binding')
        c.require(tex.get_editor_property('srgb')==srgb and tex.get_editor_property('compression_settings')==getattr(u.TextureCompressionSettings,compression),'Colour/compression changed')
        c.require(tex.blueprint_get_size_x()==1024 and tex.blueprint_get_size_y()==1024,'Native texture size')
        result[param]=dict(path=tex.get_path_name(),size=[1024,1024],srgb=srgb,compression=compression,streaming=not tex.get_editor_property('never_stream'))
    scalars={p:edit.get_material_instance_scalar_parameter_value(mi,p) for p in ('MetallicScale','RoughnessScale')}
    c.require(all(v==1.0 for v in scalars.values()),'Wrong material scalar')
    return dict(parent=PARENT,textures=result,scalars=scalars)
