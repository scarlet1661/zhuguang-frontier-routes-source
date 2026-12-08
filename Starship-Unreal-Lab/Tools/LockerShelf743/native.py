"""Import the shelf under its existing component in a disposable content host."""
import json
import os
from pathlib import Path

import unreal as ue

LAB=Path(os.environ['WF_SHELF_LAB'])
OUT=LAB/'Automation/Evidence/LockerShelf743/r1'
HOST=LAB/'Automation/Work/LockerShelf743r1Host'
assert Path(ue.Paths.project_dir()).resolve()==HOST.resolve()
assert '-nullrhi' in ue.SystemLibrary.get_command_line().lower()
PHASE=os.environ['WF_SHELF_PHASE']
PATH='/Game/Wayfarer/Meshes/batch_014_part_02652'
REFERENCE='/Game/Wayfarer/LockerShelf743Reference/batch_014_part_02652'
GRAPHITE='/Game/Wayfarer/LockerShelf743/Materials/MI_K01_LockerShelf_Graphite'
COAT='/Game/Wayfarer/Materials/Instances/MI_mat_0250'
model=json.loads((OUT/'geometry.json').read_bytes())
lib=ue.EditorAssetLibrary
sub=ue.get_default_object(ue.StaticMeshEditorSubsystem)


def policy(mesh):
    body=mesh.get_editor_property('body_setup')
    trace=next(k for k in ('CTF_USE_DEFAULT','CTF_USE_SIMPLE_AND_COMPLEX','CTF_USE_SIMPLE_AS_COMPLEX',
                           'CTF_USE_COMPLEX_AS_SIMPLE') if getattr(ue.CollisionTraceFlag,k)==body.get_editor_property('collision_trace_flag'))
    return dict(simple=sub.get_simple_collision_count(mesh),trace=trace)


def describe(mesh):
    slots=[str(m.get_editor_property('imported_material_slot_name')) for m in mesh.static_materials]
    lods=[]
    for lod in range(mesh.get_num_lods()):
        pts=[]
        triangles=0
        for idx in range(mesh.get_num_sections(lod)):
            vertices,indices,*_=ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,lod,idx)
            pts.extend(vertices)
            triangles+=len(indices)//3
        area=[[round(fn(getattr(v,k) for v in pts),3) for k in 'xyz'] for fn in (min,max)]
        row=dict(triangles=triangles,boundsCm=area)
        if PHASE!='stock' and lod==0:
            for x,y in model['screwsLocalCm']:
                assert any(abs(p.x-x)<.5 and abs(p.y-y)<.5 and abs(p.z-5.52)<.012 for p in pts),(x,y)
            assert any(abs(abs(p.x)-3.98)<.03 and abs(p.y+25.14)<.04 and abs(p.z-6)<.012 for p in pts)
        lods.append(row)
    return dict(slots=slots,materials=[mesh.get_material(i).get_name() for i in range(len(slots))],
                screenSizes=[round(float(s),5) for s in sub.get_lod_screen_sizes(mesh)],
                collision=policy(mesh),lods=lods)


def install(stock):
    options=ue.FbxImportUI()
    options.automated_import_should_detect_type=False
    options.import_as_skeletal=options.import_materials=options.import_textures=False
    options.mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH
    data=options.static_mesh_import_data
    data.combine_meshes=data.convert_scene=data.convert_scene_unit=data.transform_vertex_to_absolute=True
    data.generate_lightmap_u_vs=data.auto_generate_collision=data.remove_degenerates=False
    data.normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    task=ue.AssetImportTask()
    task.filename=str(OUT/'fbx'/model['lods'][0]['file'])
    task.destination_path,task.destination_name=PATH.rsplit('/',1)
    task.factory=ue.FbxFactory()
    task.automated=True
    task.options=options
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    m=lib.load_asset(PATH)
    assert isinstance(m,ue.StaticMesh)
    m.set_editor_property('allow_cpu_access',True)
    graphite=lib.duplicate_asset(COAT,GRAPHITE)
    assert isinstance(graphite,ue.MaterialInstanceConstant)
    edit=ue.MaterialEditingLibrary
    color=edit.get_material_instance_vector_parameter_value(lib.load_asset(COAT),'Tint')
    edit.set_material_instance_vector_parameter_value(graphite,'Tint',
            ue.LinearColor(color.r*1.22,color.g*1.07,color.b*.96,1))
    edit.set_material_instance_scalar_parameter_value(graphite,'Roughness',.49)
    edit.update_material_instance(graphite)
    assert lib.save_loaded_asset(graphite,False)
    for i in range(1,len(stock['lods'])):
        assert sub.import_lod(m,i,str(OUT/'fbx'/model['lods'][i]['file']))==i
    for i,slot in enumerate(m.static_materials):
        name=str(slot.get_editor_property('imported_material_slot_name'))
        mat=graphite if name=='mat_0006' else lib.load_asset('/Game/Wayfarer/Materials/Instances/MI_'+name)
        assert isinstance(mat,ue.MaterialInstanceConstant)
        m.set_material(i,mat)
    sub.remove_collisions(m)
    body=m.get_editor_property('body_setup')
    if stock['collision']['simple']:
        old=lib.load_asset(REFERENCE)
        body.set_editor_property('agg_geom',old.get_editor_property('body_setup').get_editor_property('agg_geom'))
    body.set_editor_property('collision_trace_flag',getattr(ue.CollisionTraceFlag,stock['collision']['trace']))
    for i in range(len(stock['lods'])):
        s=sub.get_lod_build_settings(m,i)
        s.recompute_normals=False
        s.recompute_tangents=True
        s.remove_degenerates=False
        sub.set_lod_build_settings(m,i,s)
    if len(stock['lods'])>1:
        assert sub.set_lod_screen_sizes(m,stock['screenSizes'])
    assert lib.save_loaded_asset(m,False)


if PHASE=='stock':
    mesh=lib.load_asset(PATH)
    report=describe(mesh)
    assert report['materials']==['MI_mat_0250'] and report['lods'][0]['triangles']==588,report
    if report['collision']['simple']:
        assert lib.does_asset_exist(REFERENCE) or lib.duplicate_asset(PATH,REFERENCE)
else:
    stock=json.loads((OUT/'stock.json').read_bytes())
    if PHASE=='import':
        assert not lib.does_asset_exist(PATH)
        install(stock)
    report=describe(lib.load_asset(PATH))
    assert report['collision']==stock['collision'] and len(report['lods'])==len(stock['lods'])
    expected=[GRAPHITE.rsplit('/',1)[-1] if s=='mat_0006' else 'MI_'+s for s in model['slots']]
    assert report['slots']==model['slots'] and report['materials']==expected,report
    graphite=lib.load_asset(GRAPHITE)
    tint=ue.MaterialEditingLibrary.get_material_instance_vector_parameter_value(graphite,'Tint')
    coat=ue.MaterialEditingLibrary.get_material_instance_vector_parameter_value(lib.load_asset(COAT),'Tint')
    assert max(abs(a-b) for a,b in zip((tint.r,tint.g,tint.b),(1.22*coat.r,1.07*coat.g,.96*coat.b)))<.0001
    report['graphiteTint']=[round(v,5) for v in (tint.r,tint.g,tint.b)]
    for i,row in enumerate(report['lods']):
        assert row['triangles']==model['lods'][i]['triangles'],row
        assert all(abs(x-y)<.045 for e,f in zip(row['boundsCm'],stock['lods'][0]['boundsCm'])
                   for x,y in zip(e,f)),row
(OUT/(PHASE+'.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
