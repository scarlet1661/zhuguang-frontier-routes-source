"""Remove the old rectangular light mount from the private A1 wall (FBX delta)."""
from pathlib import Path
from hashlib import sha256
from importlib import reload
import json
import sys

import numpy as np

LAB=Path(__file__).resolve().parents[2]
STUDY=LAB/"Automation/Evidence/K01BeddingStudy"
BASE=STUDY/"living-service-wall-b/a1-flush-panels"
OUT=STUDY/"berth-reading-lamp-c/wall-seat"
PART="part_02374"
NAME="batch_012_part_02374.fbx"
SOURCE_SHA="9bb4cf73d2a43eacbb098b91b6d3c9acd3e933fb4c8c0635e22ba40f37c2b0aa"
sys.path.insert(0,str(Path("C:/Program Files/Blender Foundation/Blender 5.2/5.2/scripts/addons_core/io_scene_fbx")))
import encode_bin
import fbx2json


def one(nodes,key):
    found=[x for x in nodes if x.id==key]
    assert len(found)==1,key
    return found[0]


def geometry(tree):
    return one(one(tree.elems,b"Objects").elems,b"Geometry")


def prop(tree,key):
    return one(tree.elems,key).props[0]


def decode(path):
    return reload(fbx2json).parse(str(path),use_namedtuple=True)


def encode(src):
    methods={"B":"bool","C":"char","Z":"int8","Y":"int16","I":"int32","L":"int64",
             "F":"float32","D":"float64","R":"bytes","S":"string",
             "i":"int32_array","l":"int64_array","f":"float32_array","d":"float64_array",
             "b":"bool_array","c":"byte_array"}
    dst=encode_bin.FBXElem(src.id)
    for t,v in zip(src.props_type,src.props):
        getattr(dst,"add_"+methods[chr(t)])(list(v) if chr(t).islower() else v)
    dst.elems.extend(encode(c) for c in src.elems)
    return dst


def replace(owner,key,values):
    node=one(owner.elems,key)
    # Preserve FBX scalar width and array encoding type.
    node.props[0]=type(node.props[0])(node.props[0].typecode,values)


def split(vertices):
    ends=np.flatnonzero(vertices<0)+1
    assert ends[-1]==len(vertices)
    return np.split(np.arange(len(vertices)),ends[:-1])


def main():
    stock=BASE/"fbx"/NAME
    assert sha256(stock.read_bytes()).hexdigest()==SOURCE_SHA
    meta=json.loads((BASE/"geometry.json").read_bytes())["assets"][PART]
    exact,_=decode(stock)
    tree,ver=decode(stock)
    g=geometry(tree)
    xyz=np.array(prop(g,b"Vertices")).reshape(-1,3)
    raw=np.array(prop(g,b"PolygonVertexIndex"))
    faces=split(raw)
    vnum=np.where(raw<0,-raw-1,raw)
    ship=xyz*np.array([100.,-100.,100.])+np.array(meta["pivot"])
    expected=np.array([[138.8,-308.78,180.6],[145.2,-302.98,192.2]])
    # Vertices inside the box must form a whole independent island. The other
    # wall sheets can pass behind it, but no surviving polygon can share them.
    seat=np.all((ship>=expected[0]-.012)&(ship<=expected[1]+.012),axis=1)
    hit=[bool(seat[vnum[f]].any()) for f in faces]
    assert all(np.all(seat[vnum[f]]) for f,h in zip(faces,hit) if h)
    dropped=np.flatnonzero(seat)
    assert len(dropped)==36
    assert np.allclose([ship[seat].min(0),ship[seat].max(0)],expected,atol=.001)
    connect={int(i):set() for i in dropped}
    for f,h in zip(faces,hit):
        if h:
            for a,b in zip(vnum[f],np.roll(vnum[f],1)):
                connect[int(a)].add(int(b));connect[int(b)].add(int(a))
    visited=set()
    pending=[dropped[0]]
    while pending:
        i=pending.pop()
        if i not in visited:
            visited.add(i)
            pending.extend(connect[i]-visited)
    assert visited==set(dropped)
    kept_faces=np.flatnonzero(np.logical_not(hit))
    kept_loops=np.concatenate([faces[i] for i in kept_faces])
    loopmap=np.full(len(raw),-1)
    loopmap[kept_loops]=np.arange(len(kept_loops))
    vmap=np.full(len(xyz),-1)
    vmap[~seat]=np.arange(len(xyz)-len(dropped))
    removed_tri=sum(len(f)-2 for h,f in zip(hit,faces) if h)
    assert removed_tri==68
    replace(g,b"Vertices",xyz[~seat].flatten())
    idx=vmap[vnum[kept_loops]]
    replace(g,b"PolygonVertexIndex",np.where(raw[kept_loops]<0,-1-idx,idx))
    edge=loopmap[prop(g,b"Edges")]
    replace(g,b"Edges",edge[edge>=0])
    for lay in g.elems:
        if lay.id in (b"LayerElementNormal",b"LayerElementUV"):
            key=b"NormalsIndex" if lay.id==b"LayerElementNormal" else b"UVIndex"
            assert prop(lay,b"MappingInformationType")==b"ByPolygonVertex"
            replace(lay,key,np.array(prop(lay,key))[kept_loops])
        elif lay.id==b"LayerElementMaterial":
            replace(lay,b"Materials",np.array(prop(lay,b"Materials"))[kept_faces])
    target=OUT/"fbx"/NAME
    target.parent.mkdir(exist_ok=True,parents=True)
    encode_bin.write(str(target),encode(tree),ver)
    reread,_=decode(target)
    dest=geometry(reread)
    # Binary-read round trip for every geometry child, including unused normals
    # and both UV lookup tables. Then independently compare mapped attributes
    # on every surviving polygon corner to the read-only original.
    assert dest==g
    old=geometry(exact)
    xyz_new=np.array(prop(dest,b"Vertices")).reshape(-1,3)
    idx_new=np.array(prop(dest,b"PolygonVertexIndex"))
    surviving_refs=np.where(idx_new<0,-1-idx_new,idx_new)
    assert np.array_equal(xyz[vnum[kept_loops]],xyz_new[surviving_refs])
    assert np.array_equal(np.diff([0,*np.flatnonzero(idx_new<0)+1]),[len(faces[i]) for i in kept_faces])
    for a,b in zip(old.elems,dest.elems):
        if a.id in (b"LayerElementNormal",b"LayerElementUV"):
            propname,idxname=(b"Normals",b"NormalsIndex") if a.id==b"LayerElementNormal" else (b"UV",b"UVIndex")
            size=3 if a.id==b"LayerElementNormal" else 2
            oa=np.array(prop(a,propname)).reshape(-1,size)[np.array(prop(a,idxname))[kept_loops]]
            ob=np.array(prop(b,propname)).reshape(-1,size)[np.array(prop(b,idxname))]
            assert np.array_equal(oa,ob)
        elif a.id==b"LayerElementMaterial":
            assert np.array_equal(np.array(prop(a,b"Materials"))[kept_faces],prop(b,b"Materials"))
    tris=sum(len(faces[i])-2 for i in kept_faces)
    coordinates=ship[~seat]-np.asarray(meta["pivot"])
    row=dict(meta,triangles=tris,bounds=[coordinates.min(0).tolist(),coordinates.max(0).tolist()],
             sha256=sha256(target.read_bytes()).hexdigest())
    report=dict(design="Remove disused long-stem light seat from cumulative A1 wall",
                baseSha256=SOURCE_SHA,assets={PART:row},testOnly=True,addCollision=False,
                removed=dict(vertices=len(dropped),polygons=sum(hit),triangles=removed_tri,boundsShipCm=expected.tolist()),
                exactSurvivingPolygons=len(kept_faces),exactCorners=len(kept_loops),
                matchedAttributes=["positions","polygon order","corner normals","UVMap","UV2","materials"])
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(row["sha256"],tris,len(kept_faces),len(kept_loops))


if __name__=="__main__": main()
