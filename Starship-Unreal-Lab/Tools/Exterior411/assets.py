"""MAIN411 shoulder normal delta; reuse all other MAIN409 resources. Called only by native.py in the isolated host."""
import hashlib
import json
import math
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import delta as d
a = d.adapter(os.environ["WF406_MANIFEST_SHA"])


def execute():
    import unreal as u
    a.require(Path(u.Paths.project_dir()).resolve() == a.HOST.resolve(), 'Isolated host required')
    a.require('-nullrhi' in u.SystemLibrary.get_command_line().lower(), 'CPU-only commandlet required')
    phase = os.environ['WF406_PHASE'];digest = os.environ['WF406_MANIFEST_SHA']
    out = Path(os.environ['WF406_OUTPUT']).resolve()
    profile = os.environ.get('WF406_PROFILE','main')
    a.require(profile in ['main','joints'], 'Unknown asset profile')
    lane = 'native-joints' if profile=='joints' else 'native'
    a.require(out == (a.LAB/'Automation/Evidence/Exterior411'/lane/digest).resolve(), 'Fixed evidence directory required')
    a.require(phase in ['create','inspect','reload'], 'Unknown phase')
    a.require(not (out/(phase+'.json')).exists(), 'Evidence already exists')
    if profile=='joints':
        import joints
        spec,approved,_ = joints.preflight(digest)
        source_file = joints.source_file
    else:
        source_file = a.source_file
        spec = json.loads(source_file('data/candidate.json').read_bytes())
        approved = a.validate_spec(spec,digest)
    index = json.loads((a.LAB/'Automation/Evidence/Exterior406/source-index.json').read_bytes())
    source = {p['id']:p for p in index['parts'] if p['id'] in approved}
    # Commandlets do not instantiate editor subsystems; these read-only methods
    # use the class default object, as in ConsoleR1-native.py.
    lib, editor = u.EditorAssetLibrary, u.get_default_object(u.StaticMeshEditorSubsystem)
    mesh_paths = {pid:a.FOLDER+'/Meshes/batch_013_'+pid for pid in spec['parts']}
    if phase == 'create':
        a.require(all(lib.does_asset_exist(n) for n in mesh_paths.values()), 'Copied baseline meshes required')
        if profile=='joints':
            roles={'K01Ext':u.load_asset(a.FOLDER+'/Materials/MI_K01Ext')}
            a.require(isinstance(roles['K01Ext'],u.MaterialInstanceConstant),'Existing main MI required')
        else:
            roles = {role:u.load_asset(a.FOLDER+'/Materials/MI_'+role) for role in spec['materials']}
        for pid,path in mesh_paths.items():
            if pid != d.PID:continue
            ui = u.FbxImportUI()
            for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,
                           import_materials=False,import_textures=False,
                           mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():
                ui.set_editor_property(k,v)
            # Same import basis as original import_ship.py; never manually rescale/rotate again.
            for k,v in dict(combine_meshes=False,auto_generate_collision=False,
                    generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,
                    force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=False,
                    normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS).items():
                ui.static_mesh_import_data.set_editor_property(k,v)
            task = u.AssetImportTask();task.filename = str(source_file(spec['parts'][pid]['fbx']))
            task.destination_path = a.FOLDER+'/Meshes';task.destination_name = 'batch_013_'+pid
            task.automated=True;task.save=False;task.replace_existing=True;task.options=ui;task.factory=u.FbxFactory()
            u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
            a.require(len(task.imported_object_paths)==1 and task.imported_object_paths[0].split('.')[0]==path,
                      'Unexpected imported asset name/count: '+pid)
            mesh = u.load_asset(path)
            mesh.set_editor_property('allow_cpu_access',True)
            a.bind_imported_mesh(mesh,pid,spec,approved,roles)
    meshes = {};total = 0
    for pid,path in mesh_paths.items():
        mesh = u.load_asset(path);a.require(isinstance(mesh,u.StaticMesh), 'Mesh missing: '+pid)
        slots = [str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
        a.require(slots==approved[pid], 'Material slot order changed: '+pid)
        expected = a.binding_paths(pid,spec,slots,{r:a.FOLDER+'/Materials/MI_'+r for r in spec['materials']})
        actual = [mesh.get_material(i).get_path_name().split('.')[0] for i in range(len(slots))]
        a.require(actual==expected, 'Private material binding changed: '+pid)
        a.require(editor.get_lod_count(mesh)==1, 'Unexpected LODs: '+pid)
        uvs = editor.get_num_uv_channels(mesh,0);a.require(uvs==2, 'Two source UV channels required: '+pid)
        points=[];triangles=0;sections=[]
        for i in range(mesh.get_num_sections(0)):
            vs,ix,ns,uv,ts = u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
            a.require(len(ix)%3==0 and len(ix)>0 and len(vs)==len(ns)==len(uv)==len(ts), 'Invalid native buffers: '+pid)
            a.require(all(0<=j<len(vs) for j in ix), 'Invalid native index')
            xyz = [[float(v.x),float(v.y),float(v.z)] for v in vs]
            normals = [[float(n.x),float(n.y),float(n.z)] for n in ns]
            a.require(all(math.isfinite(v) for row in xyz+normals for v in row), 'Nonfinite geometry')
            a.require(all(abs(sum(v*v for v in row)-1)<.02 for row in normals), 'Invalid native normal')
            points += xyz;triangles += len(ix)//3
            data = dict(positions=xyz,indices=list(ix),normals=normals,
                        uv0=[[float(v.x),float(v.y)] for v in uv])
            sections.append(hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest())
        a.require(bool(points), 'Empty mesh')
        lo = [min(p[i] for p in points)+source[pid]['originUeCm'][i] for i in range(3)]
        hi = [max(p[i] for p in points)+source[pid]['originUeCm'][i] for i in range(3)]
        a.require(all(lo[i]>=source[pid]['boundsMinUeCm'][i]-.05 and
                      hi[i]<=source[pid]['boundsMaxUeCm'][i]+.05 for i in range(3)),
                  'Scale/origin or outer envelope changed: '+pid)
        body = mesh.get_editor_property('body_setup');agg = body.get_editor_property('agg_geom')
        collision = {k:len(agg.get_editor_property(k)) for k in ['box_elems','sphere_elems','sphyl_elems','convex_elems']}
        a.require(not any(collision.values()), 'Unexpected generated collision: '+pid)
        meshes[pid] = dict(path=path,triangles=triangles,slots=slots,materials=actual,uvChannels=uvs,
                           boundsUeCm=[lo,hi],sectionsSha256=sections,collision=collision)
        total += triangles
    a.require(total<=16000, 'MAIN407 three-part triangle budget exceeded')
    if profile=='joints':a.require(total==2096,'Native joint triangle count differs from frozen delivery')
    textures = {}
    for key in spec['textures']:
        name,srgb,compression,_ = a.CHANNELS[key]
        tex = u.load_asset(a.FOLDER+'/Textures/T_'+name)
        a.require(isinstance(tex,u.Texture2D), 'Missing native texture')
        size = [tex.blueprint_get_size_x(),tex.blueprint_get_size_y()]
        a.require(all(0<x<=2048 for x in size), 'Texture size limit')
        a.require(tex.get_editor_property('srgb')==srgb and
                  tex.get_editor_property('compression_settings')==getattr(u.TextureCompressionSettings,compression), 'Texture interpretation changed')
        if key=='n':a.require(not tex.get_editor_property('flip_green_channel'), 'DirectX normal must not flip green')
        textures[key] = dict(size=size,sRGB=srgb,compression=compression)
    if profile=='joints':joints.preflight(digest)
    else:a.validate_spec(spec,digest)
    (out/(phase+'.json')).write_text(json.dumps(dict(passed=True,phase=phase,candidateManifestSha256=digest,
        meshes=meshes,triangles=total,textures=textures,normalSource='texture' if 'n' in spec['textures'] else 'FBX vertex normals',
        testOnly=True,gpuVerified=False,installed=False),ensure_ascii=False,indent=2),'utf-8')


if __name__ == '__main__':
    execute()
