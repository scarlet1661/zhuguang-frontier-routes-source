"""Look for a second missing inside face along both K-01 side service webs.

Rasterise the actual export with backface culling at 2 samples/cm. Only measure the
straight band; the sloping window cut and the real front windows are outside it.
"""
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

lab=Path(__file__).resolve().parents[3]
evidence=lab/"Automation/Evidence/K01HelmIntegration"


def measure(version):
    p=evidence/("native-"+version)/"K01-helm.glb"
    raw=p.read_bytes()
    size=struct.unpack_from("<I",raw,12)[0]
    doc=json.loads(raw[20:20+size])
    payload=memoryview(raw)[28+size:]

    def accessor(index):
        a=doc["accessors"][index]
        view=doc["bufferViews"][a["bufferView"]]
        dtype={5126:"<f4",5125:"<u4",5123:"<u2"}[a["componentType"]]
        dims={"SCALAR":1,"VEC3":3}[a["type"]]
        return np.frombuffer(payload,dtype=dtype,count=a["count"]*dims,
                   offset=view.get("byteOffset",0)+a.get("byteOffset",0)).reshape((-1,dims))

    # The sample rectangle stays well inside the closed upper/lower and end
    # flanges. Coordinates here are hull centimetres in the editable source.
    x0,x1,z0,z1=465,712,129,185
    step=2
    w,h=(x1-x0)*step,(z1-z0)*step
    ims={};brush={}
    for side in (1,-1):
        ims[side]=Image.new("L",(w,h))
        brush[side]=ImageDraw.Draw(ims[side])
    for mesh in doc["meshes"]:
        if not mesh["name"].startswith(("SM_Cabin_lining_side_services","SM_Stock_fitting_part_0012",
                                        "SM_R11_Wall_stowage_retention","SM_R12_Starboard_gasper_well")):
            continue
        for prim in mesh["primitives"]:
            xyz=accessor(prim["attributes"]["POSITION"])[:,[0,2,1]]*100.
            xyz[:,1]*=-1
            tris=xyz[accessor(prim["indices"]).reshape((-1,3))]
            n=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
            inside=((tris[:,:,0].max(axis=1)>=x0)&(tris[:,:,0].min(axis=1)<=x1)&
                    (tris[:,:,2].max(axis=1)>=z0)&(tris[:,:,2].min(axis=1)<=z1))
            for side in (1,-1):
                y=side*tris[:,:,1]
                relevant=inside&(n[:,1]*side<-.001)&(y.min(axis=1)>218.)&(y.max(axis=1)<230.6)
                for tri in tris[relevant]:
                    brush[side].polygon([((x-x0)*step-.5,(z-z0)*step-.5) for x,_,z in tri],fill=255)
    report={}
    x,z=np.meshgrid(x0+(np.arange(w)+.5)/step,z0+(np.arange(h)+.5)/step)
    for side,im in ims.items():
        xa,xb,za,zb=(642.,710.,138.,172.) if side>0 else (652.,704.,146.,168.)
        service=(x>=xa-.5)&(x<=xb+.5)&(z>=za-.5)&(z<=zb+.5)
        bare=np.array(im)==0
        lost=bare&~service
        service_loss=bare&service
        report["port" if side>0 else "starboard"]={
            "solidWebSamples":int((~service).sum()),"noInwardFaceOnSolidWeb":int(lost.sum()),
            "serviceSamples":int(service.sum()),"noBackingWithinServiceFootprint":int(service_loss.sum()),
            "serviceUnbackedExtentCm":([[float(x[service_loss].min()),float(x[service_loss].max())],
                    [float(z[service_loss].min()),float(z[service_loss].max())]] if service_loss.any() else [])}
    return report


if __name__=="__main__":
    baseline=measure("r10");wall=measure("r11");fixed=measure("r12")
    receipt={"scope":"Straight service web, excluding intentional quarterlights and the front windscreen",
             "hullX_Z_cm":[[465,712],[129,185]],"sampleSpacingCm":.5,"r10":baseline,"r11":wall,"r12":fixed}
    out=evidence/"craft-r12/side-web-facings.json"
    out.write_text(json.dumps(receipt,indent=2),encoding="utf8")
    print(json.dumps(receipt))
    if (not baseline["starboard"]["noInwardFaceOnSolidWeb"] or not wall["starboard"]["noBackingWithinServiceFootprint"]
        or any(s["noInwardFaceOnSolidWeb"] or s["noBackingWithinServiceFootprint"] for s in fixed.values())):
        raise ValueError("Unresolved opening in an opaque web or incorrect baseline")

