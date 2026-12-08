"""Produce and bind the R9 cockpit surface pass onto existing K-01 production materials."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image


# Map response to the manufacturing process. Factors are in linear light.
FINISHES = {
    "Deck finish | grey-green baked enamel, service polish": ("enamel", .76),
    "Field | pore-finished service console -1": ("enamel", .79),
    "Field | pore-finished service console 1": ("enamel", .79),
    "Binnacle | field-grey stoved enamel": ("enamel", .91),
    "K01 quadrant | graphite blue cast enamel": ("casting", 1.09),
    "Cabin | dark olive service panel": ("enamel", 1.22),
    "K01 seat service | stamped graphite back pan": ("casting", 1.20),
    "Side lining | graphite felt": ("felt", 1.20),
    "Frame | anthracite anodised aluminium": ("brushed", 1.08),
    "K01 hand | moulded graphite rubber": ("elastomer", 1.05),
    "Field | graphite key skirt": ("elastomer", 1.10),
    "K01 pedals | worn heel slide -1": ("brushed", .98),
    "K01 pedals | worn heel slide 1": ("brushed", .98),
    "Pedal well | bonded charcoal phenolic grit": ("grit", .91),
}


def read(p):
    return json.loads(p.read_bytes())


def periodic_field(rng, size, sigma_x, sigma_y):
    frequency = np.fft.fftfreq(size)
    filter_ = np.exp(-2 * np.pi**2 * ((sigma_x * frequency[None, :])**2
                                      + (sigma_y * frequency[:, None])**2))
    pixels = np.fft.ifft2(np.fft.fft2(rng.normal(size=(size, size))) * filter_).real
    return np.clip(pixels / max(pixels.std(), 1e-6), -3, 3)


def surface(family, rng, size):
    macro = periodic_field(rng, size, 10, 10)
    grain = periodic_field(rng, size, 1.15, 1.15)
    stipple = periodic_field(rng, size, .52, .52)
    if family == "brushed":
        grain = periodic_field(rng, size, .56, 12)
        return .013*macro + .018*grain, .03*macro + .043*grain, .018*grain + .003*stipple
    if family == "felt":
        fibre = (periodic_field(rng,size,.63,3.7) + periodic_field(rng,size,3.1,.95))*.5
        return .034*macro + .065*fibre, .024*grain + .055*fibre, .022*fibre + .008*stipple
    if family == "grit":
        tops = np.maximum(grain-.35, 0.)
        return .021*macro + .043*tops, .035*grain + .025*stipple, .024*tops + .009*stipple
    if family == "elastomer":
        pores = np.minimum(grain+.22, 0.)
        return .009*macro + .032*pores, .034*grain + .018*macro, .022*pores + .003*stipple
    amplitude = .024 if family == "casting" else .012
    return .018*macro + amplitude*grain, .026*macro + .028*grain, amplitude*(grain+.30*stipple)


def revise(out, emit):
    textures=out/"textures"
    plan=read(out/"material-plan.json")
    bindings=read(out/"native-surface-bindings.json")
    baseline=read(out/"detail-baseline.json")
    if out.name=="native-r9":
        bindings=read(Path(baseline["directory"])/"native-surface-bindings.json")
    authored=out.parents[1]/"K01HelmClayOptions/k01-line-cockpit/engine/textures"
    results={}
    for name,(family,gain) in FINISHES.items():
        code,record=next((k,v) for k,v in plan.items() if v["source"]==name)
        if record.get("glass") or record.get("emitMap"):
            raise ValueError("Surface refinement cannot enter a display or optical aperture")
        base=bindings[name]
        result={}
        size=256
        seed=int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "big")
        color_field,rough_field,height=surface(family,np.random.default_rng(seed),size)
        for channel in ("BaseColor","ORM","Normal"):
            original=textures/(base[channel]+".png")
            if not original.is_file():
                original=authored/original.name
            with Image.open(original) as im:
                values=np.asarray(im.convert("RGB"),dtype=np.float32)/255.
            if any(n%size for n in values.shape[:2]):
                raise ValueError(f"Unexpected source dimensions for {original}")
            repeats=tuple(n//size for n in values.shape[:2])
            if channel=="BaseColor":
                linear=np.where(values<=.04045,values/12.92,((values+.055)/1.055)**2.4)
                linear=np.clip(linear*(gain*(1+np.tile(color_field,repeats)[:,:,None])),0,1)
                values=np.where(linear<=.0031308,12.92*linear,1.055*linear**(1/2.4)-.055)
            elif channel=="ORM":
                values[:,:,1]=np.clip(values[:,:,1]+np.tile(rough_field,repeats),.08,.98)
            else:
                normal=2*values-1
                normal[:,:,0]-=np.tile((np.roll(height,-1,1)-np.roll(height,1,1))*.5,repeats)
                normal[:,:,1]-=np.tile((np.roll(height,-1,0)-np.roll(height,1,0))*.5,repeats)
                normal/=np.maximum(np.linalg.norm(normal,axis=2,keepdims=True),1e-6)
                values=.5+.5*normal
            pixel=np.uint8(np.rint(255*np.clip(values,0,1)))
            asset="T_K01_R9_"+channel+"_"+hashlib.sha256(pixel.tobytes()).hexdigest()[:16]
            output=emit/(asset+".png")
            Image.fromarray(pixel).save(output)
            result[channel]={"before":base[channel],"after":asset,"file":str(output),
                             "sha256":hashlib.sha256(output.read_bytes()).hexdigest()}
        results[name]={"instance":"MI_"+code[2:],"process":family,"linearBaseFactor":gain,"maps":result}
    return results


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("native",type=Path)
    parser.add_argument("--prepare-only",type=Path)
    args=parser.parse_args()
    out=args.native.resolve()
    if not args.prepare_only and out.name!="native-r9":
        raise ValueError("An R9 copy of the native host is required")
    emit=(args.prepare_only or out/"textures").resolve()
    emit.mkdir(parents=True,exist_ok=True)
    results=revise(out,emit)
    if args.prepare_only:
        (emit/"whole-cabin-surfaces.json").write_text(json.dumps(results,indent=1),encoding="utf-8")
    else:
        os.environ["K01_NATIVE_OUT"]=str(out)
        import build_native as host
        (out/"whole-cabin-surfaces.json").write_text(json.dumps(results,indent=1),encoding="utf-8")
        script=Path(__file__).with_name("ue_finish_cabin_r9.py")
        host.run("whole-cabin-finishes",[host.engine,host.project,"-run=pythonscript",
                                        f"-script={script}","-NoShaderCompile",*host.flags])
        applied=read(out/"whole-cabin-finish-readback.json")
        if set(applied) != set(results):
            raise ValueError("Incomplete independent native material readback")
        subprocess.run([sys.executable,str(Path(__file__).with_name("build_native.py")),
                        "--reuse-import","--iterate"],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
        binding_file=out/"native-surface-bindings.json"
        bindings=read(binding_file)
        for name,maps in applied.items():
            bindings[name].update(maps)
        binding_file.write_text(json.dumps(bindings,indent=1),encoding="utf-8")
