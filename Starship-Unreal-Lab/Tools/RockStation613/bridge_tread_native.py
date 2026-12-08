"""Editor-only: exchange the middle slab of the display bridge in a private package."""
import hashlib
import json
import os
import struct
from pathlib import Path

import unreal as u

lab=Path(os.environ['BRIDGE_TREAD_LAB'])
out=lab/'Automation/Evidence/BridgeTreadArt/native'
assert Path(u.Paths.project_dir()).resolve()==lab/'Automation/Work/Release382Assets'
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
layout=json.loads((out.parent/'layout.json').read_bytes())
source=out.parent/layout['asset']
raw=source.read_bytes()
assert hashlib.sha256(raw).hexdigest()==layout['sha256']
length=struct.unpack_from('<I',raw,12)[0]
doc=json.loads(raw[20:20+length])
offset=28+length
def stream(index,n):
    acc=doc['accessors'][index]
    assert acc['componentType']==5126
    pos=offset+doc['bufferViews'][acc['bufferView']]['byteOffset']
    return list(struct.iter_unpack('<'+'f'*n,raw[pos:pos+acc['count']*4*n]))

lib=u.EditorAssetLibrary
base='/Game/World428/BinBridge637/SM_OreBinAccessBridgeEnds'
target='/Game/BridgeTreadArt/SM_MineBridge_CassetteDeck'
stock=u.load_asset(base)
edit=u.get_default_object(u.StaticMeshEditorSubsystem)
v=[];normals=[];uv=[];indices=[];groups=[]
def tri(vertices,normal,tex,slot):
    start=len(v)
    v.extend(vertices);normals.extend(normal);uv.extend(tex)
    indices.append(u.IntVector(start,start+1,start+2));groups.append(slot)

removed=0
for slot in range(3):
    pts,ix,ns,ts,_=u.ProceduralMeshLibrary.get_section_from_static_mesh(stock,0,slot)
    for j in range(0,len(ix),3):
        ids=ix[j:j+3]
        pp=[pts[k] for k in ids]
        if slot==0 and all(p.x in (7700,9300) and p.y in (-8785,-8615) and p.z in (2713,2725) for p in pp):
            removed+=1
        else:
            tri(pp,[ns[k] for k in ids],[ts[k] for k in ids],slot)
assert removed==12 and len(indices)==408,(removed,len(indices))
for prim in doc['meshes'][0]['primitives']:
    att=prim['attributes']
    points=stream(att['POSITION'],3);norm=stream(att['NORMAL'],3);coords=stream(att['TEXCOORD_0'],2)
    for x,y,z in layout['placementsSiteMetres']:
        for j in range(0,len(points),3):
            ids=[j,j+2,j+1]
            pp=[u.Vector(100*(x+points[k][0]),100*(y-points[k][2]),100*(z+points[k][1])) for k in ids]
            nn=[u.Vector(norm[k][0],-norm[k][2],norm[k][1]) for k in ids]
            tri(pp,nn,[u.Vector2D(*coords[k]) for k in ids],prim['material'])
expected=408+len(layout['placementsSiteMetres'])*layout['trianglesPerUnit']
assert len(indices)==expected
phase=os.environ['BRIDGE_TREAD_PHASE']
if phase=='create':
    assert not lib.does_asset_exist(target)
    buf=u.GeometryScriptSimpleMeshBuffers()
    buf.vertices,buf.normals,buf.uv0,buf.triangles=v,normals,uv,indices
    dyn=u.DynamicMesh()
    u.GeometryScript_MeshEdits.append_buffers_to_mesh(dyn,buf)
    enable,=[a for a in dir(u.GeometryScript_Materials) if a.replace('_','').lower()=='enablematerialids']
    getattr(u.GeometryScript_Materials,enable)(dyn)
    for i,slot in enumerate(groups):
        _,ok=u.GeometryScript_Materials.set_triangle_material_id(dyn,i,slot,True)
        assert ok
    mesh=lib.duplicate_asset(base,target)
    opts=u.GeometryScriptCopyMeshToAssetOptions()
    opts.enable_recompute_tangents=True
    _,ok=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dyn,mesh,opts,u.GeometryScriptMeshWriteLOD())
    assert ok==u.GeometryScriptOutcomePins.SUCCESS
    mesh.set_editor_property('static_materials',stock.get_editor_property('static_materials'))
    for s in range(3): edit.enable_section_collision(mesh,False,0,s)
    assert lib.save_loaded_asset(mesh,False)
mesh=u.load_asset(target)
counts=[]
for s in range(3):
    _,ix,_,_,_=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,s)
    counts.append(len(ix)//3)
    assert counts[-1]==groups.count(s) and mesh.get_material(s)==stock.get_material(s)
    assert not edit.is_section_collision_enabled(mesh,0,s)
assert edit.get_simple_collision_count(mesh)==0
(out/(phase+'.json')).write_text(json.dumps(dict(asset=target,removed=removed,counts=counts,
    sourceSHA=layout['sha256'],triangles=expected,cookSinglePackageNoRefs=True),indent=2))
