"""Carry the native face UV placement through the new aperture and pressed edge."""
import sys
from pathlib import Path
import bpy
import bmesh
import numpy as np
from mathutils import Vector

def match_face_uv(obj, lab, row):
    sys.path.insert(0,str(Path(bpy.utils.resource_path("LOCAL"))/"scripts/addons_core/io_scene_fbx"))
    import fbx2json
    raw,_=fbx2json.parse(str(lab/"SourceData/FBX"/row["fbx"]),use_namedtuple=True)
    items=next(e for e in raw.elems if e.id==b"Objects")
    geo=next(g for g in items.elems if g.id==b"Geometry" and g.props[1].split(b"\0")[0].decode()==row["id"])
    def field(node,tag):
        return next(e for e in node.elems if e.id==tag).props[0]
    verts=np.array(field(geo,b"Vertices")).reshape(-1,3)*100
    raw_idxs=np.array(field(geo,b"PolygonVertexIndex"))
    indices=np.where(raw_idxs<0,-raw_idxs-1,raw_idxs)
    layer=next(e for e in geo.elems if e.id==b"LayerElementUV")
    tex=np.array(field(layer,b"UV")).reshape(-1,2)
    tex_indices=np.array(field(layer,b"UVIndex"))
    triangles=[]
    origin=np.array(row["origin"])[[0,2]]
    start=0
    for stop in np.where(raw_idxs<0)[0]:
        face=verts[indices[start:stop+1]]
        if np.allclose(face[:,1],verts[:,1].max(),atol=.002):
            vertices=face[:,[0,2]]+origin
            triangles.append((vertices,tex[tex_indices[start:stop+1]]))
        start=stop+1
    assert len(triangles)==2 and all(v.shape==(3,2) for v,t in triangles)
    tri_a,tri_b=(t[0] for t in triangles)
    shared=[p for p in tri_a if np.min(np.linalg.norm(tri_b-p,axis=1))<.001]
    assert len(shared)==2
    d=shared[1]-shared[0]
    normal=Vector((d[1],0,-d[0])).normalized()
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    # The original two triangles use distinct UV mappings on their common diagonal.
    bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=.00015,
                           plane_co=Vector((shared[0][0],0,shared[0][1])),plane_no=normal)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    inv=[np.linalg.inv(np.column_stack((points,np.ones(3)))) for points,uv in triangles]
    layer=obj.data.uv_layers["UVMap"]
    for polygon in obj.data.polygons:
        pts=[obj.data.vertices[obj.data.loops[i].vertex_index].co for i in polygon.loop_indices]
        coords=np.array([[p.x,p.z,1.] for p in pts])
        centroid=coords.mean(axis=0)
        tri=max(range(2),key=lambda j:np.min(centroid@inv[j]))
        uv=coords@inv[tri]@triangles[tri][1]
        for index,value in zip(polygon.loop_indices,uv):
            layer.data[index].uv=tuple(value)
    return len(triangles)
