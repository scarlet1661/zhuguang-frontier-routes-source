"""Sample actual fixed terrain points and texture inputs under a moving site frame.

Base colour only, using the author's uncompressed mip 0. This is a coordinate
regression, not a model of texture filtering, lighting or the Shipping renderer.
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image

LAB=Path(__file__).resolve().parents[2]
E=LAB/"Automation/Evidence"
OUT=E/"MineMaterial284-20261101"
ART=LAB.parent/"Starship-Interior/artifacts/gameplay-art/ART-WORLD-03-mining-surroundings-v1/staging-p1-material-sample"


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


def load_texture(name):
    with Image.open(ART/"textures"/f"T_W03_{name}_BC.png") as img:
        return np.asarray(img.convert("RGB"))


def sample(img, uv):
    size=np.array([img.shape[1],img.shape[0]])
    pixel=uv*size-.5
    cell=np.floor(pixel).astype(int)
    f=pixel-cell
    value=0
    for x,y in ((0,0),(1,0),(0,1),(1,1)):
        coord=(cell+[x,y])%size
        srgb=img[coord[:,1],coord[:,0]]/255.
        linear=np.where(srgb<=.04045,srgb/12.92,((srgb+.055)/1.055)**2.4)
        value+=linear*((f[:,0] if x else 1-f[:,0])*(f[:,1] if y else 1-f[:,1]))[:,None]
    return value


def colour(tex, par, points, cameras, normals):
    s=par["scalars"]
    v=par["vectors"]
    p=points*.01
    d=np.linalg.norm(cameras-points,axis=1)*.01
    if s["Mode"]==0:
        uv=p[:,:2]
        fade=np.clip((d-s["FarStart"])/s["FarLength"],0,1)[:,None]
        base=sample(tex,uv/s["TileNear"])*(1-fade)+sample(tex,uv/s["TileFar"])*fade
        lum=sample(tex,uv/s["MacroTile"])@np.array([.2126,.7152,.0722])
        base*=1+s["MacroStrength"]*(lum[:,None]/s["MacroMean"]-1)
    else:
        weights=np.abs(normals)**4
        weights/=weights.sum(axis=1,keepdims=True)
        base=sample(tex,p[:,:2]/s["RockTile"])*weights[:,2,None]
        for axis in (0,1):
            sign=np.where(normals[:,axis]<0,-1,1)
            uv=np.column_stack((sign*p[:,1-axis],-p[:,2]))
            base+=sample(tex,uv/s["RockTile"])*weights[:,axis,None]
    fade=np.clip((d-s["TintStart"])/(s["TintEnd"]-s["TintStart"]),0,1)[:,None]
    return np.clip(base*((1-fade)*v["Tint"][:3]+fade*v["TintFar"][:3]),0,1)


def main():
    native=read(OUT/"native.json")
    surfaces=read(Path(native["report"])/"reopen.json")["surfaces"]
    lod=Path(read(E/"MiningTrial280-20261101/run.json")["evidence"])/"trial/lod0"
    samples={name:[] for name in surfaces}
    for mesh in read(lod/"data/build.json")["units"]:
        if mesh["group"]!="nearTerrain":continue
        with np.load(lod/mesh["npz"]) as m:
            for slot,name in enumerate(mesh["slots"]):
                if name not in surfaces:continue
                indices=np.flatnonzero(m["S"]==slot)
                pick=indices[np.linspace(0,len(indices)-1,min(256,len(indices)),dtype=int)]
                if not len(pick): continue
                p=m["V"][m["F"][pick]].mean(axis=1)[:,[1,0,2]]*100.
                n=m["N"][pick].mean(axis=1)[:,[1,0,2]]
                n=n/np.linalg.norm(n,axis=1,keepdims=True)
                samples[name].append((p,n))
    textures={"regolith":load_texture("Regolith"),"rock":load_texture("Rock")}
    result={}
    for name,part in samples.items():
        p,n=(np.concatenate(rows).astype(float) for rows in zip(*part))
        # Independent virtual observers exercise near/far tile, macro and tint.
        camera=p+np.column_stack((np.resize([80.,11000.,310000.],len(p)),np.full(len(p),-25.),np.full(len(p),160.)))
        tex=textures["regolith" if "Regolith" in name else "rock"]
        params=surfaces[name]["parameters"]
        base=colour(tex,params,p,camera,n)
        cases=[]
        for angle in (0,17):
            a=np.deg2rad(angle)
            rot=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
            shift=np.array([137.,83.,0.])
            wp=p@rot.T+shift
            wc=camera@rot.T+shift
            wn=n@rot.T
            restored=(wp-shift)@rot
            old=np.abs(colour(tex,params,wp,wc,wn)-base)
            fixed=np.abs(colour(tex,params,restored,(wc-shift)@rot,wn@rot)-base)
            xyz=float(np.max(np.abs(p-restored)))
            assert xyz<1e-7 and fixed.max()<1e-8 and old.mean()>.0001
            cases.append(dict(yawDegrees=angle,translationCm=shift.tolist(),priorMeanAbsoluteLinearRGB=float(old.mean()),
                localMaxAbsoluteLinearRGB=float(fixed.max()),localPositionMaxErrorCm=xyz))
        result[name]=dict(triangleCentres=len(p),cases=cases)
    report=dict(passed=True,mathematicalPrecision="float64 coordinate reference",data="actual near LOD0 centroids, corner normals and uncompressed mip0 base colour",
        limits="no GPU, mips, BC compression, TSR or lighting",surfaces=result)
    (OUT/"surface-motion.json").write_text(json.dumps(report,indent=2),"utf8")
    print(json.dumps(result,indent=2))


if __name__=="__main__":main()
