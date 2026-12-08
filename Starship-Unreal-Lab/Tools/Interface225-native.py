from pathlib import Path
import os,json,traceback,unreal as U
R=Path(U.Paths.project_dir()).resolve()
assert os.environ.get('WAYFARER_UI225_FIXED')=='MAIN225'
assert json.loads((R/'ui225-marker.json').read_text())['task']=='MAIN225'
P=json.loads((R/'Input/plan.json').read_text('utf-8'));B='/Game/Wayfarer/Runtime/Interface225'
EA=U.EditorAssetLibrary;AT=U.AssetToolsHelpers.get_asset_tools()
reload=(R/'import-result.json').exists();phase='reload' if reload else 'import'
out=dict(task='MAIN225',phase=phase,checks=[],gpu=False,installed=False)
try:
 for row in P['textures']:
  name=Path(row['file']).stem
  if not reload:
   t=U.AssetImportTask();t.filename=str(R/'Input'/row['file']);t.destination_path=B;t.destination_name=name;t.automated=True;t.save=False;t.replace_existing=False
   AT.import_asset_tasks([t]);assert len(t.imported_object_paths)==1
  tex=U.load_asset(B+'/'+name);assert isinstance(tex,U.Texture2D)
  if not reload:
   for key,value in dict(srgb=True,compression_settings=U.TextureCompressionSettings.TC_EDITOR_ICON,compression_no_alpha=False,mip_gen_settings=U.TextureMipGenSettings.TMGS_NO_MIPMAPS,lod_group=U.TextureGroup.TEXTUREGROUP_UI,filter=U.TextureFilter.TF_BILINEAR,address_x=U.TextureAddress.TA_CLAMP,address_y=U.TextureAddress.TA_CLAMP,never_stream=True).items():tex.set_editor_property(key,value)
   assert EA.save_loaded_asset(tex,False)
  ok=tex.srgb and not tex.compression_no_alpha and tex.compression_settings==U.TextureCompressionSettings.TC_EDITOR_ICON and tex.lod_group==U.TextureGroup.TEXTUREGROUP_UI and tex.filter==U.TextureFilter.TF_BILINEAR and tex.mip_gen_settings==U.TextureMipGenSettings.TMGS_NO_MIPMAPS
  out['checks'].append(dict(file=row['file'],passed=ok,asset=B+'/'+name))
 out['passed']=len(out['checks'])==7 and all(x['passed'] for x in out['checks'])
except Exception as ex:out.update(passed=False,error=str(ex),traceback=traceback.format_exc())
(R/(phase+'-result.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf-8')
assert out['passed'],out
