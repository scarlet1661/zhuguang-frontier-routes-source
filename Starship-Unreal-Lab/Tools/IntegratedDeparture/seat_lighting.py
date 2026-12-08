"""Isolate the two existing forward overhead practicals; retain the release's exposure and shaders."""
import argparse
import os
from pathlib import Path
import sys
import tempfile

from production import LAB,EVIDENCE,load,compiler
sys.path.insert(0,str(LAB/"Tools/K01HelmIntegration"))
import r8_capture as camera

ROOT=EVIDENCE/"IntegratedDeparture"
NATIVE=EVIDENCE/"K01HelmIntegration/native-r9"
CONFIG="WayfarerCandidate/Content/Vessels/K01/flightdeck.json"
REF=EVIDENCE/"K01HelmIntegration/craft-r9/shipping/helm/haven/1080"
TARGETS=("seat-back-clean","pilot-workspace-clean")


def change(plan,key,fill):
    sources=load(NATIVE/"source-lights.json")
    for suffix,cd in ((".003",key),(".001",fill)):
        lamp=next(row for row in sources if row["name"]=="Liner | reading practical"+suffix)
        mirror=lambda point:[point[0],-point[1],point[2]]
        centre=mirror(lamp["nativePositionCm"])
        plan["lamps"]=[other for other in plan["lamps"] if other["centre"]!=centre]
        if cd==0:continue
        plan["lamps"].append(dict(centre=centre,direction=mirror(lamp["nativeDirection"]),
                                  rgb=lamp["rgb"],cd=cd,width=lamp["sizeCm"],height=lamp["sizeYCm"],radius=225))
    return plan


def capture(key,fill,out):
    stage=load(ROOT/"normal/static.json")
    origin=Path(stage["root"])
    assert stage["hashes"][CONFIG]==compiler.file_sha(origin/CONFIG)
    plan=change(load(origin/CONFIG),key,fill)
    out.mkdir(exist_ok=True,parents=True)
    json_path=out/"flightdeck.json"
    compiler.dump(json_path,plan)
    camera.JOINTS["seat-back-clean"]=([777,-8,179],[579,7,165],84)
    with tempfile.TemporaryDirectory(dir=out,prefix="private-") as temp:
        private=Path(temp)
        for name in stage["hashes"]:
            rel=Path(name)
            if rel.suffix.lower()==".pdb":continue
            target=private/rel
            target.parent.mkdir(exist_ok=True,parents=True)
            os.link(json_path if name==CONFIG else origin/rel,target)
        clone=dict(stage,root=str(private),exe=str(private/camera.EXE),hashes=dict(stage["hashes"]))
        clone["hashes"][CONFIG]=compiler.file_sha(json_path)
        camera.photograph(clone,NATIVE,"haven",1080,TARGETS,out/"shipping")


def review(out):
    import numpy as np
    from PIL import Image
    new=out/"shipping/haven/1080"
    def read(path):return np.array(Image.open(path).convert("RGB"),dtype=float)
    def y(image):return image@np.array([.2126,.7152,.0722])
    # Seat photo is 1920x1080. Sampling is inside each upholstery panel,
    # excluding the hanger and luminous ceiling visible behind it.
    areas={"seat-back-clean":{"headrest":(691,493,1175,645),"backrest":(720,845,1150,947)},
           "pilot-workspace-clean":{"windscreen":(743,38,1177,152),"centreLCD":(623,355,790,490)}}
    result={}
    controlled=ROOT/"seat-light/k0-f0/shipping/haven/1080"
    for view in TARGETS:
        baseline=controlled if (controlled/(view+".png")).is_file() else REF
        a,b=read(baseline/(view+".png")),read(new/(view+".png"))
        stats={}
        for name,(x,y0,x1,y1) in areas[view].items():
            values=[]
            for image in (a,b):
                sample=y(image[y0:y1,x:x1])
                values.append([round(float(np.percentile(sample,n)),2) for n in (10,50,90)])
            stats[name]=values
        result[view]=stats
        sheet=Image.new("RGB",(1440,405))
        for i,image in enumerate((a,b)):
            sheet.paste(Image.fromarray(image.astype("uint8")).resize((720,405),Image.Resampling.LANCZOS),(i*720,0))
        sheet.save(out/(view+"-comparison.jpg"),quality=94)
    compiler.dump(out/"photometry.json",dict(percentiles=[10,50,90],beforeAfter=result))
    print(result,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--key",type=float,required=True)
    parser.add_argument("--fill",type=float,required=True)
    a=parser.parse_args()
    out=ROOT/"seat-light"/f"k{a.key:g}-f{a.fill:g}"
    capture(a.key,a.fill,out)
    review(out)
