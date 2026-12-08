"""Rasterise the final hood against the final roof at the fixed boarding camera."""
from pathlib import Path
import json
import sys
import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import side_probe as cam

box=(742,401,933,472)
zbuffer=np.full((box[3]-box[1],box[2]-box[0]),np.inf)
owner=np.zeros(zbuffer.shape,dtype=np.uint8)


def raster(mesh,key,pivot):
    corners=cam.source.triangles(mesh)
    vertices=mesh['V']*[100.,-100.,100.]+pivot
    delta=vertices-cam.eye; depth=delta@cam.forward
    pix=np.column_stack((960.+cam.focal*(delta@cam.right)/depth-box[0],540.-cam.focal*(delta@cam.up)/depth-box[1]))
    tris=mesh['corners'][corners]
    screen=pix[tris]; lo=screen.min(1);hi=screen.max(1)
    select=(lo[:,0]<owner.shape[1])&(lo[:,1]<owner.shape[0])&(hi[:,0]>=0)&(hi[:,1]>=0)
    for i in np.flatnonzero(select):
        idx=tris[i]
        a,b,c=screen[i];b=b-a;c=c-a
        den=b[0]*c[1]-b[1]*c[0]
        if abs(den)<1e-8:continue
        x0,y0=np.maximum(0,np.floor(lo[i])).astype(int)
        x1,y1=np.minimum(owner.shape[::-1],np.ceil(hi[i])).astype(int)
        ys,xs=np.mgrid[y0:y1,x0:x1]
        r=xs+.5-a[0];s=ys+.5-a[1]
        u=(r*c[1]-s*c[0])/den;v=(b[0]*s-b[1]*r)/den
        z=1/((1-u-v)/depth[idx[0]]+u/depth[idx[1]]+v/depth[idx[2]])
        old=zbuffer[y0:y1,x0:x1]; good=(u>=0)&(v>=0)&(u+v<=1)&(z<old)
        code=1
        if key=="part_02484":
            ctr=vertices[idx].mean(0);slot=mesh['slots'][mesh['mat'][i]]
            if -412<ctr[0]<-144 and 110<ctr[1]<333:
                code={"K01_VentWell":3,"K01_Graphite":4,"K01_Ivory":5}.get(slot,1)
        owner[y0:y1,x0:x1][good]=code;old[good]=z[good]


def main():
    lab=HERE.parents[2]
    for group in ("stern","shoulder","forward"):
        root=HERE.parent/group
        parts=json.loads((root/"manifest.json").read_bytes())["parts"]
        for key,part in parts.items():
            raster(cam.source.batch_models(root/part["fbx"])[key],key,part.get("pivot",part.get("origin",[0,0,0])))
    parts=cam.source.batch_models(lab/"SourceData/FBX/batch_013.fbx",{"part_02507"})
    raster(parts["part_02507"],"part_02507",cam.rows["part_02507"]["origin"])
    data={}
    for slot,code in (("openDarkCells",3),("mullionsAndVanes",4),("surroundingFold",5)):
        y,x=np.where(owner==code)
        data[slot]={"count":len(y),"bounds":[int(x.min()+box[0]),int(y.min()+box[1]),int(x.max()+box[0]),int(y.max()+box[1])]}
    palette=np.array([[44,49,49],[118,120,115],[0,0,0],[26,26,26],[77,78,76],[179,170,154]],dtype=np.uint8)
    Image.fromarray(palette[owner]).save(HERE/"preview/vent-visibility.png")
    assert data["openDarkCells"]["count"]>550 and data["mullionsAndVanes"]["count"]>300
    (HERE/"vent-visibility.json").write_text(json.dumps(data,indent=2),encoding="utf8")
    print(data)


if __name__=="__main__":main()
