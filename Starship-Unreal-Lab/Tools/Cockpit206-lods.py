"""MAIN206 fixed isolated 37-part assembly, no maps or production writes."""
from pathlib import Path
import os,json
import unreal as U
R=Path(U.Paths.project_dir()).resolve()
assert os.environ.get('WAYFARER_COCKPIT206_ASSEMBLY')=='MAIN206'
assert json.loads((R/'cockpit-p1-marker.json').read_text())['task']=='MAIN206-P234'
P=json.loads((R/'Input/assembly206.json').read_text());E=U.EditorAssetLibrary;S=U.get_default_object(U.StaticMeshEditorSubsystem)
result=[]
for spec in P:
    dst='/Game/Cockpit206/'+spec['part']; assert not E.does_asset_exist(dst)
    meshes=[U.load_asset('/Game/CockpitP1/Meshes/'+n) for n in spec['meshes']]
    assert all(isinstance(m,U.StaticMesh) for m in meshes)
    m=E.duplicate_asset(meshes[0].get_path_name(),dst)
    for lod in (1,2):assert S.set_lod_from_static_mesh(m,lod,meshes[lod],0,True)==lod
    # One distance policy, sized per original part. Validate actual switches later.
    radius=m.get_bounds().sphere_radius
    sizes=[1.0,min(.95,1.28*radius/400),min(.475,1.28*radius/800)]
    assert S.set_lod_screen_sizes(m,sizes)
    counts=[m.get_num_triangles(i) for i in range(3)]
    assert counts==spec['triangles'] and S.get_simple_collision_count(m)==0
    assert len(m.static_materials)==1
    mat=m.get_material(0);assert not mat.get_editor_property('two_sided') and mat.get_editor_property('blend_mode')==U.BlendMode.BLEND_OPAQUE
    assert E.save_loaded_asset(m,False)
    result.append(dict(part=spec['part'],path=dst,triangles=counts,sizes=list(S.get_lod_screen_sizes(m)),boundsRadiusCm=radius,material=mat.get_path_name(),collisionCount=0))
(R/'assembly206-result.json').write_text(json.dumps(dict(passed=len(result)==37,parts=result,installed=False,gpuVerified=False)),encoding='utf-8')
