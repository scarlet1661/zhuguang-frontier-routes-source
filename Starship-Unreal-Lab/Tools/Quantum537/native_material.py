"""Only separate the opaque-near cutoff from the 100 km celestial proxy."""
import json,os
from pathlib import Path
import unreal as U
E=Path(os.environ['WF537_EVIDENCE']);H=Path(os.environ['WF537_HOST'])
assert Path(U.Paths.project_dir()).resolve()==H.resolve() and '-nullrhi' in U.SystemLibrary.get_command_line().lower()
phase=os.environ['WF537_PHASE'];ml=U.MaterialEditingLibrary
old='f*=step(10000000.,Depth);';new='f*=step(9900000.,Depth);'
prior=json.loads((E/'native/create.json').read_bytes()) if phase=='reopen' else None
rows=[]
for name in ('Ring','Motes','Sheath','Streak','Exit','Interrupt'):
    m=U.load_asset('/Game/Flight237/Materials/M_FX_'+name);assert m
    e=ml.get_material_property_input_node(m,U.MaterialProperty.MP_EMISSIVE_COLOR)
    w=ml.get_material_property_input_node(m,U.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    before=e.get_editor_property('code')
    flags=dict(blend=str(m.get_editor_property('blend_mode')),twoSided=m.get_editor_property('two_sided'),depthTest=not m.get_editor_property('disable_depth_test'),wpo=w.get_editor_property('code') if isinstance(w,U.MaterialExpressionCustom) else None)
    assert flags['blend']=='<BlendMode.BLEND_ADDITIVE: 3>' and flags['twoSided'] and flags['depthTest']
    if phase=='create':
        assert before.count(old)==1 and new not in before
        e.set_editor_property('code',before.replace(old,new))
        ml.recompile_material(m);assert U.EditorAssetLibrary.save_loaded_asset(m,False)
        after=e.get_editor_property('code');assert after.replace(new,old)==before
    else:
        row=next(r for r in prior['materials'] if r['name']==name)
        assert before==row['after'] and flags==row['flags'];after=before;before=row['before']
    rows.append(dict(name=name,before=before,after=after,flags=flags))
out=dict(passed=True,phase=phase,materials=rows,onlyDepthCutoffChanged=True,newTextures=0,newMeshes=0,thresholdCm=9900000,minimumProxyDepthCm=10000000,marginCm=100000)
(E/f'native/{phase}.json').write_bytes((json.dumps(out,ensure_ascii=False,indent=2)+'\n').encode())
