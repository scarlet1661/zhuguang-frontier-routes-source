"""Change one existing instance in the isolated native editor package."""
import json,os,sys
from pathlib import Path
import unreal as U
sys.path.insert(0,str(Path(__file__).resolve().parent))
from specular_transfer import GLARE_SKIN,native_specular

out=Path(os.environ['K01_NATIVE_OUT'])
key,source=next((k,v) for k,v in json.loads((out/'material-plan.json').read_bytes()).items() if v['source']==GLARE_SKIN)
asset='/Game/K01HelmNative/Materials/MI_'+key[2:]
mi=U.EditorAssetLibrary.load_asset(asset);lib=U.MaterialEditingLibrary
old=lib.get_material_instance_scalar_parameter_value(mi,'Specular')
expected=native_specular(source)
lib.set_material_instance_scalar_parameter_value(mi,'Specular',expected)
lib.update_material_instance(mi);U.EditorAssetLibrary.save_loaded_asset(mi,False)
actual=lib.get_material_instance_scalar_parameter_value(mi,'Specular')
if abs(actual-expected)>1e-5:raise ValueError(f'Unreal Specular {actual}, expected {expected}')
cloth_key=next(k for k,v in json.loads((out/'material-plan.json').read_bytes()).items() if v['source']=='K01 upholstery | reinforced slate bias panel')
cloth_asset='/Game/K01HelmNative/Materials/MI_'+cloth_key[2:]
cloth=U.EditorAssetLibrary.load_asset(cloth_asset)
lib.set_material_instance_vector_parameter_value(cloth,'CheekReturnTint',U.LinearColor(1,1,1,1))
lib.update_material_instance(cloth);U.EditorAssetLibrary.save_loaded_asset(cloth,False)
tint=lib.get_material_instance_vector_parameter_value(cloth,'CheekReturnTint')
if [tint.r,tint.g,tint.b]!=[1,1,1]:raise ValueError('Unreferenced source cheek attribute must leave this cloth neutral')
(out/'glare-transfer.json').write_text(json.dumps({'source':source['source'],'ior':source['ior'],'blenderSpecularLevel':source['specular'],
    'asset':asset,'oldNativeSpecular':old,'nativeSpecular':actual,'dielectricF0':.08*actual,
    'clothAsset':cloth_asset,'clothCheekReturnTint':[tint.r,tint.g,tint.b]},indent=1),encoding='utf8')
