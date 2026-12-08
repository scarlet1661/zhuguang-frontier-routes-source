"""Place the recessed closure in the body of its painted swatch, up to the folded lip."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

LAB=Path(__file__).resolve().parents[2]
FIRST=LAB/"Automation/Evidence/K01FacetedShell828/stern"
OUT=FIRST.parent/"stern-r1"
OLD=json.loads((FIRST/"geometry.json").read_text())
ROW=OLD["parts"]["part_02484"]
SOURCE=Path(OLD["basePath"])
sys.path.insert(0,str(SOURCE.parents[1]/"source"))
import k1_fbx as reader
import k6_fbxio as raw


def build():
    from PIL import Image
    first=FIRST/ROW["fbx"]
    assert sha256(first.read_bytes()).hexdigest()=="1843ba1cc2371822b0e4a3d4ad1599c2a101ce25d6dfd2e8678e03361d203355"
    orig=reader.batch_models(SOURCE)["part_02484"]
    current=reader.batch_models(first)["part_02484"]
    def coords(mesh):
        pos=mesh["V"]*[100.,-100.,100.]+ROW["pivot"]
        tri=mesh["corners"].reshape(-1,3)[mesh["mat"]==5]
        return pos[tri][:,:,1:]
    origin=coords(orig).reshape(-1,2)
    old_projection=orig["UV"]["UVMap"].reshape(-1,3,2)[orig["mat"]==5]
    coef=np.linalg.lstsq(np.c_[origin,np.ones(len(origin))],old_projection.reshape(-1,2),rcond=None)[0]
    assert np.max(abs(origin@coef[:2]+coef[2]-old_projection.reshape(-1,2)))<1e-5
    # With no inverse expansion of the inset face, both the old center faces and
    # the new coplanar margin meet on one projection. Leave the long-wave paint
    # variation intact. A 5% swatch inset provides clearance at distant mips.
    center=np.array([-16.,146.5])
    xy=center+.95*(coords(current)-center)
    draft=xy@coef[:2]+coef[2]
    doc=raw.read(first)
    geo=next(n for n in doc["top"] if n.name=="Objects").one("Geometry")
    layer=next(n for n in geo.find("LayerElementUV") if raw.value(n.one("Name").props[0])==b"UVMap")
    uvprop=layer.one("UV")
    base=raw.value(uvprop.props[0]).reshape(-1,2)
    extra,flat=np.unique(draft.reshape(-1,2),axis=0,return_inverse=True)
    uvprop.props[0]=raw.array(chr(uvprop.props[0][0]),np.concatenate((base,extra)))
    ix=layer.one("UVIndex")
    inds=raw.value(ix.props[0]).reshape(-1,3)
    inds[current["mat"]==5]=flat.reshape(-1,3)+len(base)
    ix.props[0]=raw.array(chr(ix.props[0][0]),inds)
    (OUT/"fbx").mkdir(parents=True,exist_ok=True)
    dest=OUT/ROW["fbx"]
    dest.write_bytes(raw.write_bytes(doc))
    verified=reader.batch_models(dest)["part_02484"]
    selected=current["mat"]==5
    for prop in ("V","corners","N","mat"):
        assert np.array_equal(verified[prop],current[prop])
    assert np.array_equal(verified["UV"]["SourceProjection"],current["UV"]["SourceProjection"])
    assert np.array_equal(verified["UV"]["UVMap"].reshape(-1,3,2)[~selected],current["UV"]["UVMap"].reshape(-1,3,2)[~selected])
    basis=raw.read(first)
    changes=[p for (p,a),(q,b) in zip(raw.walk(basis["top"]),raw.walk(doc["top"])) if a.props!=b.props]
    assert len(changes)==2 and all("LayerElementUV[0]" in p for p in changes)
    bc=Image.open(SOURCE.parents[1]/"textures/T_K01Stern_BC.png").convert("RGB")
    samples={}
    for label,mesh in (("first",current),("revised",verified)):
        uv=mesh["UV"]["UVMap"].reshape(-1,3,2)[selected]
        offsets=[]
        for j in range(21):
            for k in range(21-j):
                offsets.append(uv[:,0]*j/20+uv[:,1]*k/20+uv[:,2]*(1.-(j+k)/20))
        # Raw texture colour in the Shipping source asset, prior to lighting.
        coord=np.vstack(offsets)*[1,-1]+[0,1]
        readings={}
        for mip in (0,3,4,5):
            size=bc.width>>mip
            tex=np.asarray(bc.resize((size,size),Image.Resampling.BOX))
            pixels=np.clip(np.floor(coord*size).astype(int),0,size-1)
            col=tex[pixels[:,1],pixels[:,0]]
            readings[mip]={"lightBorderSamples":int((col[:,0]>90).sum()),"sampleCount":len(col),
                           "maxRGB":col.max(0).tolist()}
        samples[label]=readings
    assert all(r["lightBorderSamples"]==0 for r in samples["revised"].values())
    row={**ROW,"sha256":sha256(dest.read_bytes()).hexdigest()}
    report={**OLD,"parts":{"part_02484":row},"editableScene":"K01-Stern-Closure-r1.blend",
            "sourceScript":"Tools/FacetedShell828/stern_uv.py",
            "unchangedOriginalUV0andUV1Corners":None,
            "revision":{"sourceVariantSHA256":ROW["sha256"],"onlyChangedFBXNodes":changes,
                        "remappedSlot5Triangles":int(selected.sum()),
                        "protectedOtherSlotTriangles":int((~selected).sum()),"calibratedSwatchFactor":.95,
                        "existingMaterial":True,"meshIdenticalToFirst":True,"uvSampling":samples}}
    del report["unchangedOriginalUV0andUV1Corners"]
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print(row["sha256"],changes,samples)


def editable():
    import bpy
    bpy.ops.wm.open_mainfile(filepath=str(FIRST/"K01-Stern-Closure.blend"))
    bpy.context.preferences.filepaths.save_version=0
    geom=bpy.data.objects["part_02484"].data
    src=reader.batch_models(OUT/ROW["fbx"])["part_02484"]
    uv=geom.uv_layers["UVMap"]
    uv.uv.foreach_set("vector",np.asarray(src["UV"]["UVMap"].flatten(),dtype=np.float32))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-Stern-Closure-r1.blend"))


if __name__=="__main__":
    if "--editable" in sys.argv:editable()
    else:build()
