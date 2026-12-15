"""Unreal commandlet for the dormant berths. No game or existing content open."""
import os,json
from pathlib import Path
import unreal as U
E=U.EditorAssetLibrary
p=Path(os.environ['FIRST_HAUL_LOCKS'])
plan=json.loads((p/'wharf.json').read_text('utf8'))
folder='/Game/FirstHaulLocks'
manager=U.InterchangeManager.get_interchange_manager_scripted()
pipe=U.new_object(U.InterchangeGenericAssetsPipeline)
pipe.set_editor_property('use_source_name_for_asset',False)
common=pipe.get_editor_property('common_meshes_properties')
common.set_editor_property('recompute_normals',False)
common.set_editor_property('recompute_tangents',True)
config=pipe.get_editor_property('mesh_pipeline')
config.set_editor_property('build_nanite',False)
config.set_editor_property('collision',False)
pipe.get_editor_property('material_pipeline').set_editor_property('import_materials',False)
params=U.ImportAssetParameters()
params.is_automated=True
params.replace_existing=False
params.override_pipelines=[U.SoftObjectPath(pipe.get_path_name())]
if not manager.import_asset(folder,U.InterchangeManager.create_source_data(str(p/'wharf.glb')),params):
    raise RuntimeError('Quay GLB import failed')
es=U.get_default_object(U.StaticMeshEditorSubsystem)
report=[]
for name,row in plan.items():
    m=E.load_asset(folder+'/'+name)
    if not isinstance(m,U.StaticMesh):raise ValueError([name,E.list_assets(folder)])
    # Ship clearance indexes the exact imported shell in local space.
    m.set_editor_property("allow_cpu_access",True)
    if not m.get_editor_property("allow_cpu_access"):raise ValueError(name+' lacks CPU mesh')
    box=m.get_bounding_box()
    dims=[[v.x,v.y,v.z] for v in [box.min,box.max]]
    if max(abs(x-y)for a,b in zip(dims,row['bounds'])for x,y in zip(a,b))>.075:
        raise ValueError(['incorrect import orientation or scale',name,dims,row['bounds']])
    actual=m.get_num_triangles(0)
    if actual!=row['triangles']:raise ValueError(['lost faces',name,actual,row['triangles']])
    if m.get_num_tex_coords(0)<1:raise ValueError('missing UVs')
    slots=[str(s.get_editor_property('material_slot_name')) for s in m.get_editor_property('static_materials')]
    indices={es.get_lod_material_slot(m,0,i) for i in range(m.get_num_sections(0))}
    if sorted(slots)!=sorted(row['materials']) or indices!=set(range(len(slots))):
        raise ValueError(['unmatched finish slots',name,slots,sorted(indices),row['materials']])
    if not E.save_loaded_asset(m,False):raise IOError(name)
    report.append(dict(name=name,bounds=dims,triangles=actual,materials=slots,sections=len(indices)))
(p/'locks-audit.json').write_text(json.dumps(report),'utf8')
