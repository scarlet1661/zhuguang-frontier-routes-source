"""Correct old fixture dependencies identified in the first shipping frame of shelf A."""
from pathlib import Path
import sys,json
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import berth_fold_a as fold
import berth_round_lamp_wall_seat as fb
import sliding_fronts as geo
OUT=fold.OUT/"fixture-correction"

def without_seat(name,folder,left):
    meta=json.loads((folder/"geometry.json").read_bytes())["assets"][name]
    filename=Path(meta["asset"]).name+".fbx"
    src=folder/"fbx"/filename
    tree,version=fb.decode(src)
    node=fb.geometry(tree)
    xyz=np.asarray(fb.prop(node,b'Vertices')).reshape(-1,3)
    raw=np.asarray(fb.prop(node,b'PolygonVertexIndex'))
    ref=np.where(raw<0,-raw-1,raw)
    ship=xyz*[100,-100,100]+meta["pivot"]
    bounds=np.array([[left,-308.78,179.75],[left+3.4,-308.29,185.95]])
    mask=np.all((ship>=bounds[0]-.004)&(ship<=bounds[1]+.004),axis=1)
    assert mask.sum()==36 and np.allclose(np.stack([np.min(ship[mask],0),np.max(ship[mask],0)]),bounds,atol=.003),(name,mask.sum(),ship[mask])
    faces=fb.split(raw);keep=np.array([not mask[ref[f]].any() for f in faces])
    assert all(mask[ref[f]].all() for f,k in zip(faces,keep) if not k)
    removed=sum(len(f)-2 for f,k in zip(faces,keep) if not k);assert removed==68,removed
    loops=np.concatenate([f for f,k in zip(faces,keep) if k])
    vmap=np.full(len(xyz),-1);vmap[~mask]=np.arange((~mask).sum())
    lmap=np.full(len(raw),-1);lmap[loops]=np.arange(len(loops))
    fb.replace(node,b'Vertices',xyz[~mask].flatten())
    idx=vmap[ref[loops]]
    fb.replace(node,b'PolygonVertexIndex',np.where(raw[loops]<0,-1-idx,idx))
    edge=lmap[fb.prop(node,b'Edges')]
    fb.replace(node,b'Edges',edge[edge>=0])
    for child in node.elems:
        if child.id in (b'LayerElementNormal',b'LayerElementUV'):
            key=b'NormalsIndex' if child.id==b'LayerElementNormal' else b'UVIndex'
            fb.replace(child,key,np.asarray(fb.prop(child,key))[loops])
        elif child.id==b'LayerElementMaterial':
            fb.replace(child,b'Materials',np.asarray(fb.prop(child,b'Materials'))[keep])
    dst=OUT/"fbx"/filename
    fb.encode_bin.write(str(dst),fb.encode(tree),version)
    assert fb.geometry(fb.decode(dst)[0])==node
    return dict(meta,sha256=geo.digest(dst),triangles=meta['triangles']-removed,
                inputSha256=geo.digest(src),removedMountCm=bounds.tolist(),removedTriangles=removed)

def main():
    OUT.mkdir(exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    support=geo.Part("part_01410")
    # Replace the metre-long U arm by a short structural return above the tray:
    # the rear foot fastens against the lining and the front tab backs the screen enclosure.
    section=[(-309.0,162.0),(-309.0,168.4),(-308.67,168.7),(-307.69,168.74),(-307.62,164.28),
             (-306.8,164.04),(-280.55,163.96),(-278.02,165.72),(-275.24,170.22),(-274.83,170.38),
             (-274.37,170.23),(-274.37,163.81),(-278.43,162.04)]
    support.loft([[(x,y,z) for y,z in section] for x in (289.28,289.92)],geo.rows['part_01410']['slots'][0],False,True)
    objects=[support.object(),fold.original_shifted("part_02647"),fold.original_shifted("part_02648")]
    geo.OUT=OUT
    assets=geo.export(objects)
    for name,row in assets.items():
        row['sha256']=geo.digest(OUT/"fbx"/(Path(row['asset']).name+".fbx"))
    assets["part_02374"]=without_seat("part_02374",geo.STUDY/"berth-reading-lamp-c/wall-seat",184.1)
    assets["part_02371"]=without_seat("part_02371",geo.STUDY/"living-service-wall-b/r2-stock-face",308.5)
    # This wall's only mat_0020 island was the removed mounting pad.
    assets['part_02371']['slots'].remove('mat_0020')
    (OUT/"geometry.json").write_text(json.dumps(dict(assets=assets,screenMoveCm=fold.MOVE.tolist(),testOnly=True),indent=2),encoding='utf8')
    print([(n,r['triangles']) for n,r in assets.items()])
if __name__=="__main__":main()

