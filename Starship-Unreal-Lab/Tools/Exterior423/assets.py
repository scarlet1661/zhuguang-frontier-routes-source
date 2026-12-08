"""Import only the new T2 mesh, preserving the already accepted material assets."""
import hashlib
import json
import math
import os
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import common as c


def main():
    import unreal as u
    c.require(Path(u.Paths.project_dir()).resolve()==c.HOST.resolve(), 'Isolated host required')
    c.require('-nullrhi' in u.SystemLibrary.get_command_line().lower(), 'NullRHI required')
    phase=os.environ['WF423_PHASE']
    c.require(phase in ('create','reload'), 'Unknown phase')
    dest=c.ROOT/'native'/(phase+'.json')
    c.require(not dest.exists(), 'Prior evidence retained')
    c.require(c.sha(c.FBX)==c.FBX_SHA, 'T2 source identity changed')
    lib=u.EditorAssetLibrary
    editor=u.get_default_object(u.StaticMeshEditorSubsystem)
    if phase=='create':
        import material
        material.create()
        c.require(not lib.does_asset_exist(c.MESH), 'Existing candidate refused')
        options=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,
            import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():
            options.set_editor_property(k,v)
        for k,v in dict(combine_meshes=False,auto_generate_collision=False,generate_lightmap_u_vs=False,
            convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,
            remove_degenerates=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS).items():
            options.static_mesh_import_data.set_editor_property(k,v)
        task=u.AssetImportTask();task.filename=str(c.FBX);task.destination_path='/Game/Exterior423/Meshes'
        task.destination_name='batch_013_part_02484';task.automated=True;task.save=False
        task.replace_existing=False;task.options=options;task.factory=u.FbxFactory()
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        c.require(len(task.imported_object_paths)==1 and task.imported_object_paths[0].split('.')[0]==c.MESH, 'Unexpected import result')
        mesh=u.load_asset(c.MESH);mesh.set_editor_property('allow_cpu_access',True)
        for i,p in enumerate(c.MATERIALS):
            mat=u.load_asset(p);c.require(isinstance(mat,u.MaterialInterface), 'Missing reused material '+p)
            mesh.set_material(i,mat)
        c.require(lib.save_loaded_asset(mesh,False), 'Candidate save failed')
    mesh=u.load_asset(c.MESH)
    c.require(isinstance(mesh,u.StaticMesh), 'Missing new mesh')
    slots=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    paths=[mesh.get_material(i).get_path_name().split('.')[0] for i in range(len(slots))]
    c.require(slots==c.SLOTS and paths==c.MATERIALS, 'Slot names/order/binding changed')
    c.require(editor.get_lod_count(mesh)==1 and editor.get_num_uv_channels(mesh,0)==2, 'LOD/UV count changed')
    sections=[];points=[]
    counts=[]
    for i in range(mesh.get_num_sections(0)):
        vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
        c.require(len(ix)%3==0 and len(vs)==len(ns)==len(uv)==len(ts), 'Native buffer mismatch')
        data=dict(positions=[[float(v.x),float(v.y),float(v.z)] for v in vs],indices=list(ix),
            normals=[[float(n.x),float(n.y),float(n.z)] for n in ns],uv0=[[float(v.x),float(v.y)] for v in uv])
        c.require(all(math.isfinite(x) for row in data['positions']+data['normals']+data['uv0'] for x in row), 'Nonfinite native values')
        points+=data['positions'];counts.append(len(ix)//3)
        sections.append(hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest())
    c.require(counts==[2318,2283,272,1110,598,398], 'Native face counts/material assignment differ')
    old=c.read(c.LAB/'Automation/Evidence/Exterior417/native'/c.OLD_SHA/'reload.json')['meshes']['part_02484']
    for i in (0,2,3,4): c.require(sections[i]==old['sectionsSha256'][i], 'Unchanged native section differs')
    source=next(p for p in c.read(c.LAB/'Automation/Evidence/Exterior406/source-index.json')['parts'] if p['id']=='part_02484')
    bounds=[[fn(p[i] for p in points)+source['originUeCm'][i] for i in range(3)] for fn in (min,max)]
    c.require(all(abs(bounds[j][i]-old['boundsUeCm'][j][i])<.01 for j in range(2) for i in range(3)), 'Native scale/origin changed')
    agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
    collision={k:len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems')}
    c.require(not any(collision.values()), 'Generated collision')
    build=editor.get_lod_build_settings(mesh,0)
    c.require(not build.recompute_normals and not build.recompute_tangents, 'Imported basis recomputed')
    import material
    materials=material.inspect()
    c.write(dest,dict(textureMaterial=materials,passed=True,phase=phase,candidateManifestSha256=c.SHA,mesh=c.MESH,
        counts=counts,slots=slots,materials=paths,sectionsSha256=sections,boundsUeCm=bounds,
        uvChannels=2,collision=collision,importedNormalsAndTangents=True,testOnly=True,gpuVerified=False,installed=False))


if __name__=='__main__':main()
