"""Measure the actual components of the packed E2 deck, in cockpit centimetres."""
from dataclasses import dataclass
import json
import math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

@dataclass
class Piece:
    mat: str
    faces: list
    verts: np.ndarray
    xyz: np.ndarray

def pieces(obj):
    mesh=obj.data
    verts=np.empty(len(mesh.vertices)*3,dtype=np.float32)
    mesh.vertices.foreach_get("co",verts)
    matrix=np.asarray(obj.matrix_world)
    coords=verts.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3]
    quant=np.rint(coords*2000).astype(int)
    keys=[tuple(v) for v in quant]
    graph={}
    parents=list(range(len(mesh.polygons)))
    def root(i):
        while parents[i]!=i:
            parents[i]=parents[parents[i]]
            i=parents[i]
        return i
    for poly in mesh.polygons:
        i=poly.index
        for a in poly.vertices:
            key=(poly.material_index,keys[a])
            old=graph.setdefault(key,i)
            parents[root(i)]=root(old)
    groups={}
    for poly in mesh.polygons:
        groups.setdefault(root(poly.index),[]).append(poly.index)
    result=[]
    for indices in groups.values():
        ids=np.unique([v for i in indices for v in mesh.polygons[i].vertices])
        mat=obj.material_slots[mesh.polygons[indices[0]].material_index].material.name
        result.append(Piece(mat,indices,ids,coords[ids]))
    return result

def frame(screen):
    points=np.array([tuple(screen.matrix_world@v.co) for v in screen.data.vertices])
    edges=sorted([v-points[0] for v in points[1:]],key=np.linalg.norm)
    u=edges[1]/np.linalg.norm(edges[1])
    v=edges[0]/np.linalg.norm(edges[0])
    if u[1]>0:u=-u
    if v[2]<0:v=-v
    return points.mean(0),np.array([u,v,np.cross(u,v)])

def deck(side):
    a=math.radians(-side*25)
    return np.array([749,-side*95,0]),np.array([[math.sin(a),-math.cos(a),0],
        [math.cos(a),math.sin(a),0],[0,0,1]])

def bounds(piece,basis):
    o,axes=basis
    pts=(piece.xyz-o)@axes.T
    low,high=pts.min(0),pts.max(0)
    return (low+high)/2,high-low

if __name__=="__main__":
    folder=Path(bpy.data.filepath).parent.parent/"detail-machined"
    folder.mkdir(exist_ok=True)
    fixed=bpy.data.objects["Reference rack, pedal shaft and side stations"]
    records={}
    for obj in [bpy.data.objects["flight-cassette"],fixed,bpy.data.objects["throttle"],bpy.data.objects["stick"]]:
        rows=[]
        for i,piece in enumerate(pieces(obj)):
            s=-1 if piece.xyz[:,1].mean()>0 else 1
            base=frame(bpy.data.objects["mfd-0-attitude"]) if obj.name=="flight-cassette" else deck(s)
            c,d=bounds(piece,base)
            rows.append([i,piece.mat,s,*np.round(c,2),*np.round(d,2),len(piece.faces)])
        records[obj.name]=rows
    records["materials"]=[m.name for m in bpy.data.materials]
    (folder/"parts.json").write_text(json.dumps(records),encoding="utf-8")
    print([(n,len(v)) for n,v in records.items()])
