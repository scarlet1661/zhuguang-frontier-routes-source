"""Inspect loaded exterior faces at camera pixels, without changing meshes."""
import json,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
from build import HERE,base,source,skin
from visibility import tree

def main():
    rows={r["id"]:r for r in json.loads((skin.LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
    stock=skin.read()
    inner=source.batch_models(skin.LAB/"SourceData/FBX/batch_010.fbx",{"part_01838"})["part_01838"]
    stock["01838"]=(inner["V"]*[100,-100,100]+rows["part_01838"]["origin"])[inner["corners"][source.triangles(inner)]]
    trees={k:tree(v) for k,v in stock.items() if k!="part_02477"}
    m=source.batch_models(HERE/(base.KEY+".fbx"))[base.KEY]
    pts=(m["V"]*[100,-100,100])[m["corners"][source.triangles(m)]]
    trees["add"]=tree(pts);slots=np.asarray(m["slots"])[np.repeat(m["mat"],m["sizes"]-2)]
    for eye,pitch,yaw,fov,points in [
            ([1480,580,620],-25.390811,-144.811257,50,[(1380,279),(1382,280),(1390,285),(1400,298),(1435,326),(1455,337),(1370,283),(1200,321),(1200,325),(1200,329),(1200,331),(1200,335),(652,494),(540,660),(504,694),(510,717),(531,729),(550,742),(560,756),(1660,669),(1659,678),(775,1064),(786,1063)]),
            ([1266.193,2310.751,515.188],-8.435337,-120.825222,76,[(1417,625),(1420,626),(1423,625),(1425,624),(1426,623),(1426,625),(1320,557),(1322,558),(1329,548),(1331,547)])]:
        p,y=np.radians([pitch,yaw]);eye=Vector(eye);foc=960/np.tan(np.radians(fov/2))
        f=np.array([np.cos(y)*np.cos(p),np.sin(y)*np.cos(p),np.sin(p)])
        r=np.array([-np.sin(y),np.cos(y),0.]);u=np.cross(f,r)
        for xx,yy in points:
            d=Vector(f+r*(xx+.5-960)/foc-u*(yy+.5-540)/foc).normalized()
            hits=sorted((dist,k,j,tuple(round(t,1) for t in pt),int(n.dot(d)*100)) for k,b in trees.items()
                        if (hit:=b.ray_cast(eye,d))[0] is not None for pt,n,j,dist in [hit])
            print(xx,yy,[(k,slots[j] if k=="add" else "--",v,nd) for dist,k,j,v,nd in hits[:2]])

if __name__=="__main__":main()
