"""Import the reproduced terrain trial only; inspect actual render buffers."""
from pathlib import Path
import unreal as U
import os,json,gzip,traceback
ROOT=Path(U.Paths.project_dir()).resolve()
assert os.environ.get('WAYFARER_MINING280_FIXED')=='MAIN280'
P=json.loads((ROOT/'Input280/plan.json').read_text('utf-8'))
PH=os.environ['WAYFARER_MINING280_PHASE'];NEW=PH=='create'
EA=U.EditorAssetLibrary;AT=U.AssetToolsHelpers.get_asset_tools();SM=U.get_default_object(U.StaticMeshEditorSubsystem)
R=dict(task='MAIN280',phase=PH,checks=[],meshes=[],completed=False,passed=False,gpu=False,installed=False)
def ck(n,b,d=None):R['checks'].append(dict(name=n,passed=bool(b),detail=d))
def xyz(v):return [v.x,v.y,v.z]
try:
    for row in P['files']:
        name=row['name'];path='/Game/Mining280/'+name
        if NEW:
            assert not EA.does_asset_exist(path)
            opt=U.FbxImportUI()
            for k,v in dict(automated_import_should_detect_type=False,import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False,import_animations=False,mesh_type_to_import=U.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
            for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=True,normal_import_method=U.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,import_uniform_scale=1.).items():opt.static_mesh_import_data.set_editor_property(k,v)
            t=U.AssetImportTask();t.filename=row['source'];t.destination_path='/Game/Mining280';t.destination_name=name;t.automated=True;t.save=False;t.options=opt;t.factory=U.FbxFactory();AT.import_asset_tasks([t]);assert len(t.imported_object_paths)==1
        mesh=U.load_asset(path);assert isinstance(mesh,U.StaticMesh)
        if NEW:
            mesh.set_editor_property('allow_cpu_access',True)
            build=SM.get_lod_build_settings(mesh,0)
            # Imported normals are not recalculated. Sixteen-bit basis storage
            # preserves the author's 0.1-degree seam requirement in the buffer.
            build.set_editor_property('use_high_precision_tangent_basis',True)
            build.set_editor_property('use_full_precision_u_vs',True)
            SM.set_lod_build_settings(mesh,0,build)
            assert EA.save_loaded_asset(mesh,False)
        build=SM.get_lod_build_settings(mesh,0)
        ck(name+' imported normal/tangent settings',not build.recompute_normals and not build.recompute_tangents and build.use_high_precision_tangent_basis)
        ck(name+' no generated collision',SM.get_simple_collision_count(mesh)==0)
        ck(name+' triangles preserved',mesh.get_num_triangles(0)==row['triangles'],dict(actual=mesh.get_num_triangles(0),expected=row['triangles']))
        vertices=[];normals=[];tangents=[];flips=[];uvs=[]
        for section in range(mesh.get_num_sections(0)):
            vv,tt,nn,uv,ta=U.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,section)
            vertices.extend(xyz(x) for x in vv);normals.extend(xyz(x) for x in nn)
            tangents.extend(xyz(t.tangent_x) for t in ta);flips.extend(bool(t.flip_tangent_y) for t in ta)
            uvs.extend([x.x,x.y] for x in uv)
        with gzip.open(ROOT/'Output280'/(PH+'-'+name+'.json.gz'),'wt',encoding='utf-8') as f:json.dump(dict(vertices=vertices,normals=normals,tangents=tangents,flips=flips,uv=uvs),f)
        R['meshes'].append(dict(name=name,asset=path,vertices=len(vertices)))
    if NEW:
        # This map is an isolated, explicitly labelled diagnostic. Never save a production map.
        ME=U.MaterialEditingLibrary
        white=AT.create_asset('M_Silhouette','/Game/Mining280',U.Material,U.MaterialFactoryNew())
        white.set_editor_property('shading_model',U.MaterialShadingModel.MSM_UNLIT)
        c=ME.create_material_expression(white,U.MaterialExpressionConstant3Vector)
        c.set_editor_property('constant',U.LinearColor(1,1,1,1))
        assert ME.connect_material_property(c,'',U.MaterialProperty.MP_EMISSIVE_COLOR)
        ME.recompile_material(white);assert EA.save_loaded_asset(white,False)
        assert U.EditorLevelLibrary.new_level('/Game/Mining280/Preview')
        for group in ('Near','Far'):
            for quad in (('SW','SE','NW','NE') if group=='Near' else ('S','E','N','W')):
                stem='SM_W03_'+group+'_'+quad
                folder='Mining280' if stem=='SM_W03_Near_NE' else 'Mining277'
                mesh=U.load_asset('/Game/'+folder+'/'+stem+'_LOD0');assert mesh
                actor=U.EditorLevelLibrary.spawn_actor_from_class(U.StaticMeshActor,U.Vector(0,0,0))
                actor.set_actor_label('M280_'+stem)
                actor.static_mesh_component.set_static_mesh(mesh)
                actor.static_mesh_component.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
        sun=U.EditorLevelLibrary.spawn_actor_from_class(U.DirectionalLight,U.Vector(0,0,0))
        sun.set_actor_label('M280_DiagnosticSun19')
        sun.set_actor_rotation(U.Rotator(-19.044768088734223,-165.8280539331645,0),False)
        sun.light_component.set_intensity(3.0)
        assert U.EditorLevelLibrary.save_current_level()
    R['completed']=True
except BaseException as ex:R.update(error=str(ex),traceback=traceback.format_exc())
finally:
    R['passed']=R['completed'] and all(c['passed'] for c in R['checks'])
    (ROOT/'Output280'/(PH+'-result.json')).write_text(json.dumps(R,ensure_ascii=False,indent=2),'utf-8')
if not R['passed']:raise RuntimeError(R.get('error','Native checks failed'))
