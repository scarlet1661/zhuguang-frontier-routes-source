"""Check the actual exported saddle envelope and normal-camera fixture sightlines."""
import json
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[2]
sys.path.insert(0,str(LAB/"Tools/K01LowRidgeA1"))
from rail_rays import Cast,geometry,EYES


def main():
    key="part_02484"
    record=json.loads((HERE/"manifest.json").read_bytes())["parts"][key]
    origins={r["id"]:r["origin"] for r in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
    hull=geometry(HERE/record["fbx"],key,origins)
    base=Cast(hull[:record["baseTriangles"]])
    new=Cast(hull[record["baseTriangles"]:])
    stock=LAB/"SourceData/FBX/batch_013.fbx"
    rail=geometry(stock,"part_02507",origins)
    selfcast=Cast(rail)
    result={"meshSha256":record["sha256"],"rail":{},"saddles":{},"crowns":{},"sternGrille":{}}
    for view,camera in EYES.items():
        eye=np.array(camera)
        seen=[p for p in rail.mean(1) if not selfcast.blocks(eye,p) and not base.blocks(eye,p)]
        lost=sum(new.blocks(eye,p) for p in seen)
        result["rail"][view]={"stockVisibleCentroids":len(seen),"newlyOccluded":lost}
    eye=np.array(EYES["stern"])
    for x in (-992.,-965.,-938.,-911.,-884.):
        rays=[np.array([x-2.,y,380.1]) for y in (-80.,0.,80.)]
        result["sternGrille"][str(x)]=sum(not new.blocks(eye,p) for p in rays)
    starts={}
    start=record["baseTriangles"]
    for name,zone in record["zones"].items():
        starts[name]=start
        start+=zone["triangles"]
    art=LAB.parent/"Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1"
    for name,sgn,motor in (("portMount",-1,"part_02511"),("starboardMount",1,"part_02512"),
                           ("portCrown",-1,"part_02511"),("starboardCrown",1,"part_02512")):
        center=[sgn*470.,78.]
        segment=hull[starts[name]:starts[name]+record["zones"][name]["triangles"]]
        # Minimum radial distance of every edge of the projected saddle.
        # There is no triangle enclosing the axis (the housing is a lower arc).
        mins=[]
        for a,b in ((0,1),(1,2),(2,0)):
            pa=segment[:,a,1:]-center
            ab=segment[:,b,1:]-center-pa
            t=np.clip(-(pa*ab).sum(1)/np.maximum((ab*ab).sum(1),1.e-12),0,1)
            mins.append(np.linalg.norm(pa+t[:,None]*ab,axis=1).min())
        casing=geometry(art/"candidate-drive-material-p3/fbx"/(motor+".fbx"),motor,origins)
        radius=np.linalg.norm(casing[:,:,1:]-center,axis=2).max()
        section="saddles" if name.endswith("Mount") else "crowns"
        result[section][name]={"originalCasingEnvelopeRadiusCm":round(radius,4),
            "minMeasuredClearanceCm":round(min(mins)-radius,4)}
    print(json.dumps(result,indent=2))
    assert all(v["newlyOccluded"]==0 for v in result["rail"].values())
    assert sum(result["sternGrille"].values())==15
    assert all(v["minMeasuredClearanceCm"]>11.7 for v in result["saddles"].values())
    assert all(v["minMeasuredClearanceCm"]>1. for v in result["crowns"].values())
    (HERE/"fit.json").write_text(json.dumps(result,indent=2),encoding="utf-8")


if __name__=="__main__":main()
