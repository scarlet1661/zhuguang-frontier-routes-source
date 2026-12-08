"""Measure the physical contacts on the two FBXs that will be imported in Unreal."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).parent))
import berth_fold_clearance as raw
import berth_reading_b_joints_niche as build

b=build.b
sys.path.insert(0,str(next(Path(bpy.app.binary_path).parent.glob("*/scripts/addons_core/io_scene_fbx/fbx2json.py")).parent))


def meshes(root):
    result={}
    for f in (root/"fbx").glob("*.fbx"):
        result.update(raw.raw_fbx(f,b.geo.rows))
    return result


def toward_wall(scene,x,z):
    a=np.array([x,-255.,z]);e=np.array([x,-311.,z])
    name,_,loc=scene.cast(a,e)
    assert loc is not None,(name,x,z)
    return name,round(float(loc[1]),3)


def main():
    before=meshes(b.OUT)
    delta=meshes(build.OUT)
    after=dict(before,**delta)
    backward=raw.Scene(before)
    scene=raw.Scene(after)
    tray=raw.Scene({"part_00155":after["part_00155"]})
    record=dict(testOnly=True)
    rows=[]
    for x in (143.1,148.,154.,162.):
        for z in (100.,108.,115.):
            a,old=toward_wall(backward,x,z)
            c,new=toward_wall(scene,x,z)
            assert a==c=="part_00153" and (x>143.1 or abs(new+298.)<.4)
            rows.append(dict(x=x,z=z,oldY=old,newY=new))
    record["columnShoulderCm"]=rows
    # Fire one normal ray every 0.15 cm across the folded mouth at the top and
    # both sides: reaching the back plate at these points would expose a slit.
    normals=[(np.array([x,b.TOP]),np.array([0,1])) for x in (296.,313.,341.,360.)]
    normals.extend([(np.array([b.HX0,120.]),np.array([-1,0])),(np.array([b.HX1,120.]),np.array([1,0]))])
    for cx,cz,r,sgn in [(b.HX0+7.6,b.TOP-7.6,7.6,-1),(b.HX1-7.4,b.TOP-7.4,7.4,1)]:
        for theta in (.21,.53,.82,1.16):
            normal=np.array([sgn*np.cos(theta),np.sin(theta)])
            normals.append((np.array([cx,cz])+r*normal,normal))
    span=[]
    for pos,normal in normals:
        run=[]
        for offset in np.linspace(-1.5,2.50,28):
            x,z=pos-normal*offset
            n,y=toward_wall(scene,x,z)
            assert n in ("part_00153","part_00155") and y > -293.0,(pos,normal,offset,n,y)
            run.append([n,y])
        assert run[0][0]=="part_00153" and run[-1][0]=="part_00155",(pos,run)
        span.append(dict(section=pos.tolist(),sampleCount=len(run),frontY=run[0][1],steelY=run[-1][1]))
    record["clothToFoldedSteel"]=span
    # Loaded book soles and the unchanged optic's mounting foot sit on the real shelf.
    deck={}
    for n in ["part_01307","part_01308","part_01309","part_01310","part_02638"]:
        xyz=before[n][0]
        mask=xyz[:,2]<xyz[:,2].min()+.025
        contact=xyz[mask]
        clearance=[]
        # Sample the stored foot vertices as well as their centroid.
        for x,y,z in np.vstack((contact.mean(0),contact)):
            _,_,v=tray.cast(np.array([x,y,z+1.]),np.array([x,y,z-1.5]))
            assert v is not None,(n,x,y,z)
            clearance.append(round(float(z-v[2]),4))
        assert min(clearance)>-.09 and max(clearance)<.05,(n,clearance)
        deck[n]=dict(samples=len(clearance),verticalClearanceCm=[min(clearance),max(clearance)])
    record["shelfToUnchangedContents"]=deck
    (build.OUT/"joint-check.json").write_text(json.dumps(record,indent=2),encoding="utf8")
    print("PASS column contact, fabric-to-metal returns, book soles and optic base",deck)


if __name__=="__main__":main()
