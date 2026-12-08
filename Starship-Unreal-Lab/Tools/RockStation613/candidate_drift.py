"""Cut the same mine-local gallery out of the two retained skins and their original queries."""
import json
import os
from pathlib import Path
import unreal as u

lab=Path(os.environ['WF_CAVERN613_LAB'])
assert Path(u.Paths.project_dir()).resolve()==lab/'Automation/Work/Release382Assets'
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
e=lab/'Automation/Evidence/RockStation613'
out=e/'author-p0'
phase=os.environ['WF_CAVERN_PHASE']
spec=json.loads((out/'drift-source.json').read_bytes())
if phase in ('join','check-join'):
    out=out/'rock-joint'
    out.mkdir(exist_ok=True)
folder='/Game/World428/RockStation613'
lib,assets=u.EditorAssetLibrary,u.GeometryScript_AssetUtils
cutmat=u.load_asset(folder+'/MI_CavernCut')
report={}
for part in spec:
    loc=part['location']
    assert part['basis']==[[1,0,0],[0,1,0],[0,0,1]] and part['scale']==1
    def local(p):
        x,y,z=[a-b for a,b in zip(p,loc)]
        return u.Vector(y,-x,z)
    for role in ('Query','Visual'):
        src=part[role]
        name=src.split('/')[-1]
        dst=folder+'/'+role+'/'+name
        if phase=='cut' or (phase=='join' and part['id'].endswith('/006')):
            original=u.load_asset(src)
            assert original,src
            shape=u.DynamicMesh()
            _,ok=assets.copy_mesh_from_static_mesh(original,shape,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
            assert ok==u.GeometryScriptOutcomePins.SUCCESS
            oldcount=shape.get_triangle_count()
            cutter=u.DynamicMesh()
            buffers=u.GeometryScriptSimpleMeshBuffers()
            buffers.vertices=[local(p) for p in part['cutterVertices']]
            buffers.triangles=[u.IntVector(*f) for f in part['cutterTriangles']]
            u.GeometryScript_MeshEdits.append_buffers_to_mesh(cutter,buffers)
            assert u.GeometryScript_MeshQueries.get_is_closed_mesh(cutter)
            u.GeometryScript_Normals.recompute_normals(cutter,u.GeometryScriptCalculateNormalsOptions())
            set_layers,= [k for k in dir(u.GeometryScript_UVs) if k.replace('_','').lower()=='setnumuvsets']
            getattr(u.GeometryScript_UVs,set_layers)(cutter,1)
            u.GeometryScript_UVs.set_mesh_u_vs_from_box_projection(cutter,0,u.Transform(scale=u.Vector(1600,1600,1600)),u.GeometryScriptMeshSelection(),1)
            mats=[original.get_material(i) for i in range(len(original.static_materials))]
            slots=[m.get_editor_property('material_slot_name') for m in original.static_materials]
            last=len(mats)
            for tid in range(cutter.get_triangle_count()):
                _,valid=u.GeometryScript_Materials.set_triangle_material_id(cutter,tid,last,True)
                assert valid
            settings=u.GeometryScriptMeshBooleanOptions()
            settings.simplify_output=False
            if phase=='join':
                # The two old rocks intersect. Give the main rock sole ownership of that volume
                # before excavating, otherwise the gallery has two coincident floor surfaces.
                main=next(p for p in spec if p['id'].endswith('/007'))
                adjoining=u.DynamicMesh()
                _,ok=assets.copy_mesh_from_static_mesh(u.load_asset(main[role]),adjoining,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
                assert ok==u.GeometryScriptOutcomePins.SUCCESS
                main_transform=u.Transform(location=local(main['location']))
                u.GeometryScript_MeshBooleans.apply_mesh_boolean(shape,u.Transform(),adjoining,main_transform,u.GeometryScriptBooleanOperation.SUBTRACT,settings)
            u.GeometryScript_MeshBooleans.apply_mesh_boolean(shape,u.Transform(),cutter,u.Transform(),u.GeometryScriptBooleanOperation.SUBTRACT,settings)
            assert shape.get_triangle_count()!=oldcount and u.GeometryScript_MeshQueries.get_is_closed_mesh(shape),(role,name,oldcount,shape.get_triangle_count())
            lib.make_directory(folder+'/'+role)
            new=u.load_asset(dst) if lib.does_asset_exist(dst) else lib.duplicate_asset(src,dst)
            opts=u.GeometryScriptCopyMeshToAssetOptions()
            opts.enable_recompute_tangents=True
            opts.replace_materials=True
            opts.new_materials=[*(m or cutmat for m in mats),cutmat]
            opts.new_material_slot_names=[*slots,u.Name('CavernCut')]
            _,ok=assets.copy_mesh_to_static_mesh(shape,new,opts,u.GeometryScriptMeshWriteLOD())
            assert ok==u.GeometryScriptOutcomePins.SUCCESS
            new.set_editor_property('allow_cpu_access',True)
            new.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            assert lib.save_loaded_asset(new,False)
        obj=u.load_asset(dst)
        assert obj and obj.get_num_lods()==1 and obj.get_material(len(obj.static_materials)-1)==cutmat
        assert obj.get_editor_property('body_setup').get_editor_property('collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
        mesh=[]
        counts=[]
        cutuv=[]
        for section in range(obj.get_num_sections(0)):
            v,ix,n,uv,_=u.ProceduralMeshLibrary.get_section_from_static_mesh(obj,0,section)
            counts.append(len(ix)//3)
            for k in range(0,len(ix),3):
                tri=[]
                for i in ix[k:k+3]:
                    p=v[i]
                    tri.append([loc[0]-p.y,loc[1]+p.x,loc[2]+p.z])
                    if section==obj.get_num_sections(0)-1:cutuv.append([uv[i].x,uv[i].y])
                mesh.append(tri)
        assert counts[-1]>0 and len(set((round(x,3),round(y,3)) for x,y in cutuv))>2, (role,name,counts)
        key=role+'-'+name
        (out/(key+'.json')).write_text(json.dumps(mesh,separators=(',',':')),'utf8')
        box=obj.get_bounding_box()
        report[key]=dict(asset=dst,sections=counts,box=[box.min.to_tuple(),box.max.to_tuple()])
(out/(phase+'.json')).write_text(json.dumps(report,indent=2),'utf8')
