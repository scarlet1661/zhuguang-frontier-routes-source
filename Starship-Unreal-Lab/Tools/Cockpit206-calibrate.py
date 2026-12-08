"""Correct the isolated LOD policy for a 76 degree horizontal FOV at 16:9."""
from pathlib import Path
import os,json,math
import unreal as U
R=Path(U.Paths.project_dir()).resolve()
assert os.environ.get('WAYFARER_COCKPIT206_ASSEMBLY')=='MAIN206'
assert json.loads((R/'cockpit-p1-marker.json').read_text())['task']=='MAIN206-P234'
E=U.EditorAssetLibrary;S=U.get_default_object(U.StaticMeshEditorSubsystem)
specs=json.loads((R/'Input/assembly206.json').read_text())
projection=16/9/math.tan(math.radians(76/2)); rows=[]
for spec in specs:
    m=U.load_asset('/Game/Cockpit206/'+spec['part']);assert m
    counts=[m.get_num_triangles(i) for i in range(3)]
    assert counts==spec['triangles'] and S.get_simple_collision_count(m)==0
    radius=m.get_bounds().sphere_radius
    sizes=[1.0,min(.95,projection*radius/400),min(.475,projection*radius/800)]
    before=list(S.get_lod_screen_sizes(m))
    assert S.set_lod_screen_sizes(m,sizes) and E.save_loaded_asset(m,False)
    assert counts==[m.get_num_triangles(i) for i in range(3)]
    probe='/Game/Cockpit206/Probe_'+spec['part'];slots=None
    if E.does_asset_exist(probe):
        p=U.load_asset(probe)
        slots=[S.get_lod_material_slot(p,i,0) for i in range(3)]
        assert slots==[0,1,2],slots
        assert S.set_lod_screen_sizes(p,sizes) and E.save_loaded_asset(p,False)
        assert slots==[S.get_lod_material_slot(p,i,0) for i in range(3)]
        assert counts==[p.get_num_triangles(i) for i in range(3)]
    rows.append(dict(part=spec['part'],before=before,after=list(S.get_lod_screen_sizes(m)),probeMaterialSlots=slots))
assert len(rows)==37
(R/'calibration206-result.json').write_text(json.dumps(dict(passed=True,projection=projection,parts=rows,geometryChanged=False,installed=False)),encoding='utf-8')
