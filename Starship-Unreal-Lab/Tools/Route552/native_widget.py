"""Private engine widget material clone: flag pixel animation for TSR only."""
import json, os
from pathlib import Path
import unreal as u
L=Path(os.environ['WF552_LAB']); E=L/'Automation/Evidence/Route552'; phase=os.environ['WF552_PHASE']
assert phase in ('create','reload') and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
assert Path(u.Paths.project_dir()).resolve()==(L/'Automation/Work/Release382Assets').resolve()
root='/Game/Wayfarer/Route552'
names=[('Widget3DPassThrough','M_InstrumentPixelAnimation'),('Widget3DPassThrough_Opaque','MI_InstrumentOpaque'),('Widget3DPassThrough_Masked_OneSided','MI_InstrumentMasked')]
sources=[u.load_asset('/Engine/EngineMaterials/'+a) for a,b in names]; assert all(sources)
assert not sources[0].get_editor_property('has_pixel_animation')
if phase=='create':
    assert not any(u.EditorAssetLibrary.does_asset_exist(root+'/'+b) for a,b in names)
    copies=[u.EditorAssetLibrary.duplicate_asset('/Engine/EngineMaterials/'+a,root+'/'+b) for a,b in names]; assert all(copies)
    copies[0].set_editor_property('has_pixel_animation',True)
    copies[1].set_editor_property('parent',copies[0]); copies[2].set_editor_property('parent',copies[1])
    u.MaterialEditingLibrary.recompile_material(copies[0])
    for m in copies: assert u.EditorAssetLibrary.save_loaded_asset(m,False)
copies=[u.load_asset(root+'/'+b) for a,b in names]; assert all(copies)
assert copies[0].get_editor_property('has_pixel_animation') and not sources[0].get_editor_property('has_pixel_animation')
assert copies[1].get_editor_property('parent')==copies[0] and copies[2].get_editor_property('parent')==copies[1]
properties=('blend_mode','shading_model','two_sided','opacity_mask_clip_value','disable_depth_test')
for k in properties: assert copies[0].get_editor_property(k)==sources[0].get_editor_property(k),k
overrides=[]
for i in (1,2):
    a=copies[i].get_editor_property('base_property_overrides'); b=sources[i].get_editor_property('base_property_overrides')
    keys=['bOverride_OpacityMaskClipValue','OpacityMaskClipValue','bOverride_BlendMode','BlendMode','bOverride_ShadingModel','ShadingModel','bOverride_TwoSided','TwoSided','bOverride_OutputTranslucentVelocity','bOutputTranslucentVelocity','bOverride_bHasPixelAnimation','bHasPixelAnimation']
    values={k:str(a.get_editor_property(k)) for k in keys}
    expected={k:str(b.get_editor_property(k)) for k in keys}
    # UE caches the inherited value even when its override bit is false.
    # This is exactly the intended parent change, not a blend/depth override.
    assert expected['bHasPixelAnimation']=='False' and values['bHasPixelAnimation']=='True'
    expected['bHasPixelAnimation']='True'
    assert values and values==expected,(values,expected)
    assert not a.get_editor_property('bOverride_bHasPixelAnimation')
    overrides.append(values)
(E/'native'/f'{phase}.json').write_bytes((json.dumps(dict(passed=True,privateOnly=True,hasPixelAnimation=True,assets=[x.get_path_name() for x in copies],sourceUnchanged=True,blendDepthOverridesPreserved=True,overrides=overrides),indent=2)+'\n').encode())
