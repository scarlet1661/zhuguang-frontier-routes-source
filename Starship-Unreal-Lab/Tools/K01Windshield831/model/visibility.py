"""Check that the two new finishes reach the normal-size boarding camera through the fitted hull."""
from pathlib import Path
import sys,json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from build import HERE,BASE,base,source,skin

def tree(tris):
    vertices=tris.reshape(-1,3)
    return BVHTree.FromPolygons(vertices.tolist(),np.arange(len(vertices)).reshape(-1,3).tolist(),all_triangles=True)

def main():
    rows={r["id"]:r for r in json.loads((skin.LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
    stock=skin.read()
    inner=source.batch_models(skin.LAB/"SourceData/FBX/batch_010.fbx",{"part_01838"})["part_01838"]
    st=(inner["V"]*[100,-100,100]+rows["part_01838"]["origin"])[inner["corners"][source.triangles(inner)]]
    resident=tree(np.concatenate([v for k,v in stock.items() if k!="part_02477"]+[st]))
    data=source.batch_models(HERE/(base.KEY+".fbx"))[base.KEY]
    faces=(data["V"]*[100,-100,100])[data["corners"][source.triangles(data)]]
    added=tree(faces)
    material=np.asarray(data["slots"])[np.repeat(data["mat"],data["sizes"]-2)]
    p,y=np.radians([-8.435337,-120.825222]); eye=Vector((1266.192681,2310.751,515.187958))
    forward=np.array([np.cos(y)*np.cos(p),np.sin(y)*np.cos(p),np.sin(p)])
    right=np.array([-np.sin(y),np.cos(y),0.])
    up=np.cross(forward,right)
    focal=960/np.tan(np.radians(38.))
    pixels={s:[] for s in ("K01_PressFrame","K01_WindowSeal")}
    for x in range(1280,1500):
        for yy in range(472,654):
            d=Vector(forward+right*(x+.5-960)/focal-up*(yy+.5-540)/focal).normalized()
            _,_,j,length=added.ray_cast(eye,d)
            if j is None or (s:=material[j]) not in pixels:continue
            if resident.ray_cast(eye,d,max(0,length-.001))[0] is None:
                pixels[s].append([x,yy])
    counts={}
    for s,px in pixels.items():
        assert px,s
        counts[s]={"visiblePixels":len(px),"bounds":[np.min(px,0).tolist(),np.max(px,0).tolist()]}
    data={"meshSha256":json.loads((HERE/"manifest.json").read_bytes())["sha256"],"view":"1080p haven-glass","materials":counts}
    (HERE/"visibility.json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")
    print(data)

if __name__=="__main__":main()
