"""Refine the existing cockpit finishes after the R9 player-camera review."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

import numpy as np
from PIL import Image

import finish_cabin_r9 as previous


# Colour retains separate broad and grain-scale contrast. Roughness is centred
# in its own channel; occlusion and metallicity are copied without edits.
# (broad colour, grain colour, roughness delta, roughness contrast, bump response)
TREATMENTS = {
    "K01 seat service | stamped graphite back pan": (.24, .74, .105, .43, .61),
    "K01 upholstery | headrest central panel and cheeks": (.34, .95, .011, .86, .97),
    "K01 pedals | worn heel slide -1": (.40, .61, .076, .48, .50),
    "K01 pedals | worn heel slide 1": (.40, .61, .076, .48, .50),
    "Field | pore-finished service console -1": (.66, .86, .052, .73, .81),
    "Field | pore-finished service console 1": (.66, .86, .052, .73, .81),
    "Cabin | charcoal anodised rail": (.90, .95, .092, .84, .94),
}


def soften(data, channel, response):
    broad, grain, rough_delta, rough_contrast, bump = response
    if channel == "BaseColor":
        linear = np.where(data < .04045, data/12.92, ((data+.055)/1.055)**2.4)
        h,w = data.shape[:2]
        # Periodic filtering preserves the authored repeat at the texture boundary.
        radius = max(2.5, .013*min(w,h))
        frequency = np.fft.fftfreq(h)[:,None]**2 + np.fft.rfftfreq(w)[None,:]**2
        gaussian = np.exp(-2*np.pi**2*radius**2*frequency)
        low = np.fft.irfft2(np.fft.rfft2(linear,axes=(0,1))*gaussian[:,:,None],
                           s=(h,w),axes=(0,1))
        middle = linear.mean(axis=(0,1))
        value = np.clip(middle + broad*(low-middle) + grain*(linear-low),0,1)
        return np.where(value < .0031308, 12.92*value, 1.055*value**(1/2.4)-.055)
    if channel == "ORM":
        roughness = data[:,:,1]
        mid = float(np.median(roughness))
        data[:,:,1] = np.clip(mid+rough_delta+rough_contrast*(roughness-mid),.08,.98)
        return data
    normal = 2*data-1
    normal[:,:,:2] *= bump
    normal /= np.maximum(np.linalg.norm(normal,axis=2,keepdims=True),1e-6)
    return (1+normal)*.5


def prepare(base, target):
    mats = previous.read(base/"material-plan.json")
    instances = {row["source"]:"MI_"+code[2:] for code,row in mats.items()}
    bindings = previous.read(base/"native-surface-bindings.json")
    target.mkdir(parents=True,exist_ok=True)
    plan = {}
    for name,response in TREATMENTS.items():
        maps = {}
        for channel in ("BaseColor","ORM","Normal"):
            source = bindings[name][channel]
            with Image.open(base/"textures"/(source+".png")) as im:
                pixels = np.asarray(im.convert("RGB"))
            result = soften(pixels.astype(np.float32)/255.,channel,response)
            updated = np.rint(255*np.clip(result,0,1)).astype(np.uint8)
            if channel=="ORM" and not np.array_equal(pixels[:,:,[0,2]],updated[:,:,[0,2]]):
                raise ValueError("Unexpected occlusion or metallic change: "+name)
            asset = "T_K01_R10_"+channel+"_"+hashlib.sha256(updated.tobytes()).hexdigest()[:16]
            f = target/(asset+".png")
            Image.fromarray(updated).save(f)
            maps[channel] = dict(before=source,after=asset,file=str(f),sha256=hashlib.sha256(f.read_bytes()).hexdigest())
        plan[name] = dict(instance=instances[name],maps=maps)
    return plan


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native",type=Path)
    parser.add_argument("--prepare-only",type=Path)
    args=parser.parse_args()
    out=args.native.resolve()
    if out.name!="native-r10":
        raise ValueError("Select the isolated R10 host")
    target=(args.prepare_only or out/"textures").resolve()
    bench=target if args.prepare_only else out
    plan=prepare(out.with_name("native-r9"),target)
    (bench/"whole-cabin-surfaces.json").write_text(json.dumps(plan,indent=1),encoding="utf-8")
    if args.prepare_only:
        return
    os.environ["K01_NATIVE_OUT"]=str(out)
    import build_native as host
    script=Path(__file__).with_name("ue_finish_cabin_r9.py")
    host.run("whole-cabin-finishes-r10",[host.engine,host.project,"-run=pythonscript",f"-script={script}",
                                         "-NoShaderCompile",*host.flags])
    applied=previous.read(out/"whole-cabin-finish-readback.json")
    if applied!={k:{p:v["after"] for p,v in row["maps"].items()} for k,row in plan.items()}:
        raise ValueError("R10 material instance binding readback differs")
    file=out/"native-surface-bindings.json"
    bindings=previous.read(file)
    for name,channels in applied.items():
        bindings[name].update(channels)
    file.write_text(json.dumps(bindings,indent=1),encoding="utf-8")
    print(f"Read back {len(applied)} native materials; geometry and textures are ready for the combined cook.")


if __name__=="__main__":
    main()
