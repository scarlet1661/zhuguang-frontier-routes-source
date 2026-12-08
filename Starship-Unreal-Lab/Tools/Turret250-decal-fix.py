"""Correct only our isolated procedural decal scalar-channel adapter."""
from pathlib import Path
import os,json
import unreal as U
root=Path(U.Paths.project_dir()).resolve();assert os.environ.get('WAYFARER_TURRET250_FIXED')=='MAIN250';assert json.loads((root/'turret250-marker.json').read_text())['task']=='MAIN250'
m=U.load_asset('/Game/Turret250/Materials/M_Hazard250');assert m
nodes=U.MaterialEditingLibrary.get_material_expressions(m);masks=sorted([n for n in nodes if isinstance(n,U.MaterialExpressionComponentMask)],key=lambda n:n.get_name());assert len(masks)==2
rows=[]
for i,n in enumerate(masks):
    before={k:n.get_editor_property(k) for k in ('r','g','b','a')};after=dict(r=i==0,g=i==1,b=False,a=False)
    for k,v in after.items():n.set_editor_property(k,v)
    rows.append(dict(node=n.get_name(),before=before,after=after))
params={str(n.get_editor_property('parameter_name')):n for n in nodes if isinstance(n,U.MaterialExpressionScalarParameter)}
# UE deferred decal UV: U spans local Z (height), V spans local Y (width).
# Match cm in physical projector space, otherwise a wide sign flattens 45-degree stripes.
for i,mask in enumerate(masks):
    mul=[n for n in nodes if isinstance(n,U.MaterialExpressionMultiply) and mask in U.MaterialEditingLibrary.get_inputs_for_material_expression(m,n)]
    assert len(mul)==1
    name='HeightCm' if i==0 else 'WidthCm'
    assert U.MaterialEditingLibrary.connect_material_expressions(params[name],'',mul[0],'B')
    rows[i]['physicalDimension']=name
U.MaterialEditingLibrary.recompile_material(m);assert U.EditorAssetLibrary.save_loaded_asset(m,False)
(root/'decal-fix-result.json').write_text(json.dumps(dict(task='MAIN250',passed=True,scope='Codex-owned isolated adapter only',nodes=rows),indent=2),'utf-8')
