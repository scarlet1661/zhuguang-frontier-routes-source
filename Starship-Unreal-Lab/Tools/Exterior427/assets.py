"""Native import + reopened render-buffer checks for a normal-only delta."""
import hashlib
import json
import math
import os
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import common as c

def buffer(u, mesh):
    rows=[]; counts=[]
    for slot in range(mesh.get_num_sections(0)):
        vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,slot)
        counts.append(len(ix)//3)
        for i in ix:
            p,n,t=vs[i],ns[i],ts[i].tangent_x
            rows.append(dict(slot=slot,p=[float(p.x),float(p.y),float(p.z)],
                             n=[float(n.x),float(n.y),float(n.z)],
                             t=[float(t.x),float(t.y),float(t.z)],
                             uv=[float(uv[i].x),float(uv[i].y)],flip=bool(ts[i].flip_tangent_y)))
    return rows,counts

def main():
    import unreal as u
    c.require(Path(u.Paths.project_dir()).resolve()==c.HOST.resolve(), 'Isolated host required')
    c.require('-nullrhi' in u.SystemLibrary.get_command_line().lower(), 'NullRHI required')
    phase=os.environ['WF427_PHASE']; c.require(phase in ('create','reload'), 'Unknown phase')
    dest=c.ROOT/'native'/(phase+'.json');c.require(not dest.exists(), 'Retain prior evidence')
    c.require(c.sha(c.FBX)==c.FBX_SHA,'Candidate changed')
    lib=u.EditorAssetLibrary; editor=u.get_default_object(u.StaticMeshEditorSubsystem)
    if phase=='create':
        c.require(not lib.does_asset_exist(c.MESH),'Do not overwrite existing candidate')
        options=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,
                        import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():
            options.set_editor_property(k,v)
        for k,v in dict(combine_meshes=False,auto_generate_collision=False,generate_lightmap_u_vs=False,
                        convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,
                        transform_vertex_to_absolute=True,remove_degenerates=False,
                        normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS).items():
            options.static_mesh_import_data.set_editor_property(k,v)
        task=u.AssetImportTask();task.filename=str(c.FBX);task.destination_path='/Game/Exterior427/Meshes'
        task.destination_name='batch_013_part_02488';task.automated=True;task.save=False
        task.replace_existing=False;task.options=options;task.factory=u.FbxFactory()
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        c.require(len(task.imported_object_paths)==1 and task.imported_object_paths[0].split('.')[0]==c.MESH,'Wrong import')
        mesh=u.load_asset(c.MESH);mesh.set_editor_property('allow_cpu_access',True)
        for i,p in enumerate(c.MATERIALS): mesh.set_material(i,u.load_asset(p))
        c.require(lib.save_loaded_asset(mesh,False),'Save failed')
    mesh=u.load_asset(c.MESH);base=u.load_asset(c.BASE_MESH)
    slots=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    materials=[mesh.get_material(i).get_path_name().split('.')[0] for i in range(len(slots))]
    c.require(slots==c.SLOTS and materials==c.MATERIALS,'Slots/materials changed')
    c.require(editor.get_lod_count(mesh)==1 and editor.get_num_uv_channels(mesh,0)==2,'LOD/UV count')
    before,bc=buffer(u,base);after,ac=buffer(u,mesh)
    c.require(ac==bc and sum(ac)==2332,'Native triangle distribution changed')
    # Importer may reorder/weld vertices: compare per-corner multisets at unchanged coordinates/UV.
    key=lambda r:(r['slot'],*(round(x,3) for x in r['p']),*(round(x,5) for x in r['uv']))
    from collections import Counter
    c.require(Counter(map(key,before))==Counter(map(key,after)),'Native positions/UV/materials changed')
    c.require(all(math.isfinite(v) for r in after for k in ('p','n','t','uv') for v in r[k]),'Nonfinite buffer')
    c.require(all(abs(sum(x*x for x in r['n'])-1)<.015 for r in after),'Invalid native normals')
    agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
    collision={k:len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems')}
    c.require(not any(collision.values()),'Generated collision')
    build=editor.get_lod_build_settings(mesh,0)
    c.require(not build.recompute_normals and not build.recompute_tangents,'Imported basis recomputed')
    c.write(c.ROOT/'native'/(phase+'-buffer.json'),dict(before=before,after=after))
    c.write(dest,dict(passed=True,phase=phase,candidateManifestSha256=c.SHA,mesh=c.MESH,
        counts=ac,slots=slots,materials=materials,uvChannels=2,collision=collision,
        bufferSha256=hashlib.sha256(json.dumps(after,sort_keys=True).encode()).hexdigest(),
        importedNormalsAndTangents=True,testOnly=True,gpuVerified=False,installed=False))

if __name__=='__main__':main()
