"""Frozen WORLD04: isolated native FBX import, render buffers and fresh reopen."""
import json, os, sys, hashlib, math
from pathlib import Path
from collections import Counter
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]
PKG=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-04-outer-belt-v1/staging-p0'
OUT=LAB/'Automation/Evidence/Planet428/world04-native'
HOST=LAB/'Automation/Work/Exterior427Assets'
PARSER=PKG/'source'
KIND=os.environ.get('WF428_ART_KIND','world04')
assert KIND in ('world04','world05')
ASSET_ROOT='/Game/World428/Meshes'
if KIND=='world05':
    PKG=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-05-station-interior-v1/staging-p0'
    OUT=LAB/'Automation/Evidence/Planet428/world05-native'
    ASSET_ROOT='/Game/Station428/Meshes'
sys.path.insert(0,str(PARSER))
import fbx_raw

def main():
    import unreal as u
    assert Path(u.Paths.project_dir()).resolve()==HOST.resolve()
    assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
    phase=os.environ['WF428_ART_PHASE'];assert phase in ('create','reload')
    manifest=json.loads((PKG/'manifest.json').read_bytes())
    assembly=json.loads((PKG/'data/assembly.json').read_bytes())
    pieces={p['fbx']:p for p in assembly['pieces']} if KIND=='world05' else {p['fbx']:p for s in assembly['sites'].values() for p in s['pieces']}
    rows=[];lib=u.EditorAssetLibrary
    editor=u.get_default_object(u.StaticMeshEditorSubsystem)
    for rel,p in sorted(pieces.items()):
        source=PKG/rel;name=source.stem;asset=ASSET_ROOT+'/'+name
        assert hashlib.sha256(source.read_bytes()).hexdigest()==manifest['fbx'][source.name]
        if phase=='create' and not lib.does_asset_exist(asset):
            opt=u.FbxImportUI()
            for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,
                import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
            for k,v in dict(combine_meshes=False,auto_generate_collision=False,generate_lightmap_u_vs=False,
                convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,
                remove_degenerates=True,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS).items():opt.static_mesh_import_data.set_editor_property(k,v)
            task=u.AssetImportTask();task.filename=str(source);task.destination_path=ASSET_ROOT
            task.destination_name=name;task.automated=True;task.save=False;task.replace_existing=False;task.options=opt;task.factory=u.FbxFactory()
            u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
            assert len(task.imported_object_paths)==1
            mesh=u.load_asset(asset);mesh.set_editor_property('allow_cpu_access',True)
            editor.remove_collisions(mesh)
            assert lib.save_loaded_asset(mesh,False)
        mesh=u.load_asset(asset);slots=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
        top=fbx_raw.parse_fbx(str(source));objects=fbx_raw.find(top,'Objects')[0][2]
        geo=fbx_raw.find(objects,'Geometry')[0]
        mat_layer=fbx_raw.find(geo[2],'LayerElementMaterial')[0]
        mat_indices=fbx_raw.find(mat_layer[2],'Materials')[0][1][0]
        used={p['slots'][int(i)] for i in mat_indices}
        assert set(slots)==used,(name,slots,used)
        xyz=fbx_raw.find(geo[2],'Vertices')[0][1][0]
        verts=[xyz[i:i+3] for i in range(0,len(xyz),3)]
        inds=fbx_raw.find(geo[2],'PolygonVertexIndex')[0][1][0]
        expected=[(verts[(i if i>=0 else -i-1)][1],verts[(i if i>=0 else -i-1)][0],verts[(i if i>=0 else -i-1)][2]) for i in inds]
        actual=[];normals=[];counts=[]
        for si in range(mesh.get_num_sections(0)):
            vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,si)
            counts.append(len(ix)//3)
            actual.extend((-float(vs[i].y),float(vs[i].x),float(vs[i].z)) for i in ix) # native +90 yaw
            normals.extend((float(ns[i].x),float(ns[i].y),float(ns[i].z)) for i in ix)
        assert len(actual)==len(expected) and sum(counts)==p['triangles'],name
        # Match a multiset within 0.01cm rather than rounding bins: a correct
        # float32 value can lie on the opposite side of a decimal bin boundary.
        bins={};tol=.01;max_error=0.
        for a in actual:
            k=tuple(math.floor(v/tol) for v in a);bins.setdefault(k,[]).append(a)
        for e in expected:
            k=tuple(math.floor(float(v)/tol) for v in e);best=None
            for dx in (-1,0,1):
                for dy in (-1,0,1):
                    for dz in (-1,0,1):
                        key=(k[0]+dx,k[1]+dy,k[2]+dz)
                        for j,a in enumerate(bins.get(key,())):
                            err=sum((float(x)-float(y))**2 for x,y in zip(a,e))**.5
                            if err<=tol and (best is None or err<best[0]):best=(err,key,j)
            assert best is not None,(name,'axis/position mismatch',e)
            max_error=max(max_error,best[0]);bins[best[1]].pop(best[2])
        assert all(abs(sum(v*v for v in n)-1)<.015 for n in normals),name+' invalid normals'
        agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
        assert sum(len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems'))==0
        rows.append(dict(mesh=asset,triangles=sum(counts),slots=slots,unusedSlotsRemoved=sorted(set(p['slots'])-used),uv=editor.get_num_uv_channels(mesh,0),
            rawToNativeAssemblyYawDegrees=90,cornerIdentity=True,maxCornerErrorCm=max_error,noCollision=True))
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/(phase+'.json')).write_text(json.dumps(dict(passed=True,rows=rows,nativeExecuted=True,
        gpuVerified=False,installed=False),ensure_ascii=False,indent=2),'utf8')

if __name__=='__main__':main()
