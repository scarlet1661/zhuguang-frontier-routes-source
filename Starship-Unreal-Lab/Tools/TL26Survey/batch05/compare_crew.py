"""Compare oriented FBX corners, their normals and both UV channels against G2."""
from collections import Counter
from pathlib import Path
import sys

import numpy as np

from scope import ART, HELM, OUT, PACK, PART, read, write

# This package includes the same read-only FBX 7400 decoder as the frozen G2 export.
sys.dont_write_bytecode = True
sys.path.insert(0,str(ART/PACK/"source"))
import k6_fbxio as fbx


def faces(path):
    document = fbx.read(path)
    objects = next(node for node in document["top"] if node.name=="Objects")
    geo = objects.one("Geometry")
    info = {}
    def array(node,key):
        return fbx.value(node.one(key).props[0])
    def corners(layer, values, indices, width):
        assert array(layer,"MappingInformationType")==b"ByPolygonVertex" and array(layer,"ReferenceInformationType")==b"IndexToDirect"
        return array(layer,values).reshape(-1,width)[array(layer,indices)]
    indices=array(geo,"PolygonVertexIndex")
    pos=array(geo,"Vertices").reshape(-1,3)[np.where(indices<0,~indices,indices)]
    norm=corners(geo.one("LayerElementNormal"),"Normals","NormalsIndex",3)
    layers=geo.find("LayerElementUV")
    info["uvLayers"]=[array(layer,"Name").decode() for layer in layers]
    assert info["uvLayers"]==["UVMap","UV1"]
    info["slot"]=fbx.value(objects.one("Material").props[1]).split(b"\0")[0].decode()
    info["node"]=fbx.value(objects.one("Model").props[1]).split(b"\0")[0].decode()
    properties=objects.one("Model").one("Properties70").kids
    info["transform"]={fbx.value(p.props[0]).decode():[fbx.value(v) for v in p.props[4:]]
            for p in properties if fbx.value(p.props[0]) in (b"Lcl Translation",b"Lcl Rotation",b"Lcl Scaling")}
    columns=np.concatenate([pos,norm,*[corners(l,"UV","UVIndex",2) for l in layers]],axis=1)
    # Equal numeric zeros can have different IEEE sign bits in separate exports.
    columns[columns==0.]=0.
    full, geom=Counter(), Counter()
    start=0
    for end in np.flatnonzero(indices<0)+1:
        face=columns[start:end]
        # The first loop index can move, but winding and per-corner attributes must match.
        ordered=min(np.roll(face,-i,axis=0).tobytes() for i in range(len(face)))
        full[(len(face),ordered)]+=1
        geo_face=min(np.ascontiguousarray(np.roll(face[:,:3],-i,axis=0)).tobytes() for i in range(len(face)))
        geom[(len(face),geo_face)]+=1
        start=end
    assert start==len(indices)
    return info,full,geom


def verify():
    old, new = [faces(ART/pack/"fbx"/(PART+".fbx")) for pack in (HELM,PACK)]
    attr_old, before, pos_old = old
    attr_new, after, pos_new = new
    shared=(before & after).total()
    same_positions=(pos_old & pos_new).total()
    # Derive the former solid boxes from their missing faces, in the exported FBX frame.
    removed = [np.frombuffer(key[1],dtype=np.float64).reshape(-1,3) for key in (pos_old-pos_new).elements()]
    boxes = {}
    for name, faces_in_box in (("suit_locker",[f for f in removed if f[:,1].min()>300.]),
                               ("tool_rack",[f for f in removed if f[:,1].max()<200.])):
        assert len(faces_in_box)==5
        points=np.vstack(faces_in_box)
        boxes[name] = (points.min(0),points.max(0))
    inside = Counter()
    for key in (pos_new-pos_old).elements():
        points=np.frombuffer(key[1],dtype=np.float64).reshape(-1,3)
        owners=[name for name,(lo,hi) in boxes.items()
                if np.all(points>=lo-.001) and np.all(points<=hi+.001)]
        assert len(owners)==1, points
        inside[owners[0]]+=1
    bounds = read(ART/PACK/"data/group.json")["reissue"][PART]
    data=dict(base=HELM, part=PART, oldPolygons=before.total(),newPolygons=after.total(),fullCornerMatches=shared,
              positionsAndWindingMatches=same_positions,oldMissing=before.total()-shared,
              added=after.total()-shared,addedPolygonsInsideOriginalBoxes=dict(inside),
              oldSetup=attr_old,newSetup=attr_new,commonAttributes=["position","winding","normal","UVMap","UV1"])
    write(OUT/"fbx-identity.json",data)
    assert attr_old==attr_new, (attr_old,attr_new)
    assert attr_old["node"]==PART and attr_old["slot"]=="MI_TL26_Surface"
    assert (before.total(),same_positions,shared,before.total()-shared,after.total()-shared)==(1229,1219,1219,10,1805),data
    assert (bounds["droppedFaces"],bounds["newFaces"])==(10,1805)
    print("G2 crew shell and helm:",shared,"unchanged oriented polygons, normals and two UV layers",flush=True)


if __name__=="__main__":
    verify()
