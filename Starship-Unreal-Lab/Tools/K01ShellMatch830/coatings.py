"""Reference-matched paints. The registration and stripe reuse the installed coverage masks."""
from pathlib import Path
import json
import hashlib
import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
ART=HERE.parents[1].parent/"Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1"
FOLDER="/Game/K01ShellMatch830"
SWATCHES={
    "Sage":([.103,.11,.094],.56,.055),
    "SageFrame":([.326,.327,.281],.60,.055),
    "Ivory":([.478,.408,.329],.54,.065),
    "Graphite":([.084,.081,.079],.48,.21),
    "SkirtMetal":([.235,.225,.208],.58,.16),
    "VentWell":([.012,.013,.014],.76,.04),
    "FootSteel":([.44,.425,.39],.52,.31),
    "DoorReturn":([.071,.065,.059],.68,.05),
    "Amber":([.58,.255,.033],.56,.08),
}
ATLASES={
    "Starboard":("candidate-starboard-hull-p0","T_K01StarboardHullFore_BC","/Game/Exterior417/Materials/MI_K01StarboardHullFore","/Game/Exterior417/Textures/T_K01StarboardHullFore_ORM"),
    "Port":("candidate-port-section-p0","T_K01Port_BC","/Game/Exterior408/Materials/MI_K01Port","/Game/Exterior408/Textures/T_ORM"),
    "Engine":("candidate-starboard-section-p0","T_K01Starboard_BC","/Game/Exterior412/Materials/MI_K01StarboardShoulder","/Game/Exterior412/Textures/T_K01Starboard_ORM")
}
def srgb(v):
    return np.where(v<=.0031308,v*12.92,1.055*np.maximum(v,0)**(1/2.4)-.055)
def linear(v):
    return np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)
def prepare():
    out=HERE/"coatings"
    out.mkdir(exist_ok=True)
    paths={}
    for suffix,(package,base,_,_) in ATLASES.items():
        original=np.asarray(Image.open(ART/package/"textures"/(base+".png")).convert("RGB"),dtype=np.float32)
        # Ramp through original role colours. Preserve the original low-frequency variation and darker structure.
        pale=np.clip((original[:,:,0:1]-131)/20,0,1)
        body=original+pale*np.array([20.0,-3.0,-5.0],dtype=np.float32)
        deep=np.clip((107-original[:,:,0:1])/21,0,1)
        body+=deep*np.array([5.,1.,-4.],dtype=np.float32)
        if suffix=="Starboard":
            mask=np.asarray(Image.open(ART/"candidate-identity-p0/data/changed-mask.png").convert("RGB"),dtype=np.float32)/255.
            body_lin=linear(body/255.)
            # Reapply the complete author-supplied glyph antialiasing in linear light.
            for index,rgb in ((1,[184,127,26]),(0,[77,77,73])):
                alpha=mask[:,:,index:index+1]
                body_lin=body_lin*(1-alpha)+linear(np.array(rgb)/255.)*alpha
            body=srgb(body_lin)*255.
        p=out/("T_K01_"+suffix+"_BC.png")
        Image.fromarray(np.uint8(np.clip(body+.5,0,255))).save(p)
        paths[suffix]=str(p)
    return paths

def material(name):return FOLDER+"/Materials/MI_K01_"+name

def layout():
    textures=prepare()
    return dict(swatches=SWATCHES,atlases={k:dict(png=v,sha256=hashlib.sha256(Path(v).read_bytes()).hexdigest(),
                   donor=ATLASES[k][2],orm=ATLASES[k][3]) for k,v in textures.items()})
