from pathlib import Path
import os,json,unreal as U
H=Path(U.Paths.project_dir()).resolve()
assert os.environ.get('WAYFARER_ENGINEER216_FIXED')=='MAIN216'
assert H.name=='engineer216-20261028-163243-8c4d12'
M=U.load_asset('/Game/Engineer216/Materials/M_Engineer');ME=U.MaterialEditingLibrary
usage=U.MaterialUsage.MATUSAGE_SKELETAL_MESH
before=ME.has_material_usage(M,usage)
assert not before,'Unexpected existing skeletal usage: investigate other cause'
ME.set_base_material_usage(M,usage,True);ME.recompile_material(M)
assert U.EditorAssetLibrary.save_loaded_asset(M,False)
after=ME.has_material_usage(M,usage);assert after
(H/'material216-result.json').write_text(json.dumps(dict(task='MAIN216',passed=True,skeletalUsageBefore=before,skeletalUsageAfter=after,artSourceModified=False)),encoding='utf-8')
