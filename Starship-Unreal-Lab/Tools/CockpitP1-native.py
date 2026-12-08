"""Fixed MAIN203-P1, executed only inside the isolated console QA host under NullRHI."""
from pathlib import Path
import os,json,hashlib,traceback
import unreal as U
ROOT=Path(U.Paths.project_dir()).resolve()
TASK=os.environ.get('WAYFARER_COCKPIT_P1_FIXED');assert TASK in ('MAIN203-P1','MAIN206-P234')
assert (ROOT/'cockpit-p1-marker.json').is_file()
assert json.loads((ROOT/'cockpit-p1-marker.json').read_text('utf-8'))['task']==TASK
PLAN=json.loads((ROOT/'Input/plan.json').read_text('utf-8'))
BASE='/Game/CockpitP1';EA=U.EditorAssetLibrary;AT=U.AssetToolsHelpers.get_asset_tools();ME=U.MaterialEditingLibrary
# Editor subsystems are not instantiated by this commandlet. Use the same
# stateless default-object access as the project's existing native validators.
SM=U.get_default_object(U.StaticMeshEditorSubsystem)
RELOAD=(ROOT/'import-result.json').exists();REPORT=dict(task=TASK,phase='reload' if RELOAD else 'import',checks=[],meshes=[],textures=[],materials=[],gpu=False,completed=False)
def check(n,v,detail=None,defer=False):
    REPORT['checks'].append(dict(name=n,passed=bool(v)))
    if detail is not None:REPORT['checks'][-1]['detail']=detail
    if not v and not defer:raise AssertionError(n)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(a):check('save '+a.get_name(),EA.save_loaded_asset(a,False))
try:
    textures={};materials={}
    for spec in PLAN['textures']:
        name=spec['name'];path=BASE+'/Textures/'+name;source=ROOT/'Input'/spec['file']
        check('input '+name,sha(source)==spec['sha256'])
        if not RELOAD:
            check('fresh texture '+name,not EA.does_asset_exist(path))
            t=U.AssetImportTask();t.filename=str(source);t.destination_path=BASE+'/Textures';t.destination_name=name;t.automated=True;t.save=False;t.replace_existing=False
            AT.import_asset_tasks([t])
        tex=U.load_asset(path);check('texture '+name,isinstance(tex,U.Texture2D))
        kind=spec['kind'];compression=U.TextureCompressionSettings.TC_NORMALMAP if kind=='Normal' else (U.TextureCompressionSettings.TC_MASKS if kind=='ORM' else U.TextureCompressionSettings.TC_DEFAULT)
        if not RELOAD:
            tex.set_editor_property('srgb',kind=='BaseColor');tex.set_editor_property('compression_settings',compression)
            tex.set_editor_property('flip_green_channel',False);save(tex)
        check('texture color space/compression '+name,tex.get_editor_property('srgb')==(kind=='BaseColor') and tex.get_editor_property('compression_settings')==compression and not tex.get_editor_property('flip_green_channel'))
        textures[name]=tex;REPORT['textures'].append(dict(name=name,srgb=tex.get_editor_property('srgb'),compression=str(compression),flipGreen=False))
    variants=sorted({x['variant'] for x in PLAN['meshes']});assert set(variants)<=set(('A','B'))
    for variant in variants:
        name='M_CockpitP1_'+variant;path=BASE+'/Materials/'+name
        if not RELOAD:
            check('fresh material '+name,not EA.does_asset_exist(path))
            mat=AT.create_asset(name,BASE+'/Materials',U.Material,U.MaterialFactoryNew())
            for kind,sampler in [('BaseColor',U.MaterialSamplerType.SAMPLERTYPE_COLOR),('Normal',U.MaterialSamplerType.SAMPLERTYPE_NORMAL),('ORM',U.MaterialSamplerType.SAMPLERTYPE_MASKS)]:
                node=ME.create_material_expression(mat,U.MaterialExpressionTextureSampleParameter2D)
                node.set_editor_property('parameter_name',kind);node.set_editor_property('texture',textures['T_K01_Equip'+variant+'_' +kind]);node.set_editor_property('sampler_type',sampler)
                outputs=[('RGB',U.MaterialProperty.MP_BASE_COLOR)] if kind=='BaseColor' else ([('RGB',U.MaterialProperty.MP_NORMAL)] if kind=='Normal' else [('R',U.MaterialProperty.MP_AMBIENT_OCCLUSION),('G',U.MaterialProperty.MP_ROUGHNESS),('B',U.MaterialProperty.MP_METALLIC)])
                for output,prop in outputs:check('material connection '+name+' '+kind+' '+output,ME.connect_material_property(node,output,prop))
            ME.recompile_material(mat);save(mat)
        mat=U.load_asset(path);check('material load '+name,isinstance(mat,U.Material))
        check('opaque one-sided '+name,not mat.get_editor_property('two_sided') and mat.get_editor_property('blend_mode')==U.BlendMode.BLEND_OPAQUE)
        for kind in ('BaseColor','Normal','ORM'):check('material texture parameter '+name+' '+kind,ME.get_material_default_texture_parameter_value(mat,kind)==textures['T_K01_Equip'+variant+'_' +kind])
        materials[variant]=mat;REPORT['materials'].append(path)
    for spec in PLAN['meshes']:
        name=spec['name'];source=ROOT/'Input'/spec['file'];path=BASE+'/Meshes/'+name
        check('input '+name,sha(source)==spec['sha256'])
        if not RELOAD:
            check('fresh mesh '+name,not EA.does_asset_exist(path))
            opts=U.FbxImportUI()
            for k,v in dict(automated_import_should_detect_type=False,import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False,import_animations=False,mesh_type_to_import=U.FBXImportType.FBXIT_STATIC_MESH).items():opts.set_editor_property(k,v)
            for k,v in dict(combine_meshes=False,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=True,normal_import_method=U.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS).items():opts.static_mesh_import_data.set_editor_property(k,v)
            t=U.AssetImportTask();t.filename=str(source);t.destination_path=BASE+'/Meshes';t.destination_name=name;t.automated=True;t.save=False;t.replace_existing=False;t.options=opts;t.factory=U.FbxFactory()
            AT.import_asset_tasks([t]);check('one mesh import '+name,len(t.imported_object_paths)==1)
        mesh=U.load_asset(path);check('mesh '+name,isinstance(mesh,U.StaticMesh))
        if not RELOAD:
            mesh.set_material(0,materials[spec['variant']]);mesh.set_editor_property('allow_cpu_access',True);save(mesh)
        b=mesh.get_bounds();c=b.origin;e=b.box_extent;bounds=[[c.x-e.x,c.y-e.y,c.z-e.z],[c.x+e.x,c.y+e.y,c.z+e.z]]
        error=max(abs(a-b) for actual,expected in zip(bounds,spec['bounds']) for a,b in zip(actual,expected))
        triangles=mesh.get_num_triangles(0);uv=SM.get_num_uv_channels(mesh,0);collisions=SM.get_simple_collision_count(mesh)
        check('native triangle retention '+name,triangles==spec['triangles'],dict(sourceTriangles=spec['triangles'],nativeTriangles=triangles),defer=True)
        check('native centimeter bounds '+name,error<.01,defer=True)
        check('native material UV collision '+name,len(mesh.static_materials)==1 and mesh.get_material(0)==materials[spec['variant']] and uv==2 and collisions==0,dict(materialSlots=len(mesh.static_materials),assignedMaterial=mesh.get_material(0).get_path_name(),expectedMaterial=materials[spec['variant']].get_path_name(),uvChannels=uv,simpleCollisions=collisions),defer=True)
        settings=SM.get_lod_build_settings(mesh,0)
        REPORT['meshes'].append(dict(name=name,triangles=triangles,uvChannels=uv,collisions=collisions,bounds=bounds,boundsErrorCm=error,material=mesh.get_material(0).get_path_name(),recomputeNormals=settings.get_editor_property('recompute_normals'),recomputeTangents=settings.get_editor_property('recompute_tangents')))
        vertices,indices,normals,uvs,tangents=U.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,0)
        check('render buffer export '+name,len(indices)==triangles*3 and len(vertices)>0)
        data=dict(name=name,verticesCm=[[v.x,v.y,v.z] for v in vertices],triangles=list(indices),normals=[[v.x,v.y,v.z] for v in normals],uv0=[[v.x,v.y] for v in uvs],tangents=[[t.tangent_x.x,t.tangent_x.y,t.tangent_x.z] for t in tangents])
        (ROOT/(REPORT['phase']+'-'+name+'-render.json')).write_text(json.dumps(data),encoding='utf-8')
    REPORT['completed']=True
    REPORT['passed']=all(x['passed'] for x in REPORT['checks'])
    if not REPORT['passed']:REPORT['error']='Native mesh checks failed; see per-mesh diagnostics'
except BaseException as ex:
    REPORT.update(passed=False,error=str(ex),traceback=traceback.format_exc())
finally:
    (ROOT/(REPORT['phase']+'-result.json')).write_text(json.dumps(REPORT,ensure_ascii=False,indent=2),encoding='utf-8')
print(TASK+' '+REPORT['phase']+' '+str(REPORT['passed']))
# A completed diagnostic may contain rejected art. The outer runner returns
# failure after the independent reload and retains every rejection unchanged.
if not REPORT['completed']:raise RuntimeError(REPORT['error'])
