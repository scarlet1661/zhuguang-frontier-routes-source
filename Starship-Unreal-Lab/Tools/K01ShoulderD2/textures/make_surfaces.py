"""D2 corner shoe and liner finishes. Coordinates below are native FBX UVs."""
from pathlib import Path
import argparse
import json
import shutil

import numpy as np
from PIL import Image


HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
SOURCE = LAB.parent / "Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-port-section-p0"


def noise(rng, shape, lattice):
    samples = rng.uniform(-1, 1, size=lattice).astype("float32")
    resized = Image.fromarray(samples).resize((shape[1], shape[0]), Image.Resampling.BICUBIC)
    return np.asarray(resized).clip(-1, 1)


def axes(height, width):
    y, x = np.mgrid[:height, :width]
    return (x + .5) / width, 1 - (y + .5) / height


def smooth(lo, hi, value):
    t = np.clip((value - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def to_image(data):
    return Image.fromarray(np.round(np.clip(data, 0, 255)).astype("uint8"))


def write(prefix, bc, roughness, metal, slopes, folder=HERE):
    # PNG row order points down: DirectX tangent +green points down the map.
    nx, ny = -slopes[1], -slopes[0]
    normal = np.stack((nx, ny, np.ones_like(nx)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    orm = np.stack((np.ones_like(roughness), roughness, metal), axis=-1)
    for suffix, array in (("BC", bc), ("ORM", orm * 255), ("N", (normal + 1) * 127.5)):
        to_image(array).save(folder / f"T_K01_D2_{prefix}_{suffix}.png")


def base(role):
    channels = Image.open(SOURCE / "textures/T_K01Port_BC.png").convert("RGB")
    swatches = np.asarray(channels, dtype=float)[::4, ::4]
    target = np.frombuffer(bytes.fromhex(role["hex"].lstrip("#")), dtype=np.uint8)
    matching = np.linalg.norm(swatches - target, axis=-1) < 3
    return np.median(swatches[matching], axis=0)


def cheek(role, catch, *, marked=True, has_catch=True, folder=HERE):
    shape = 1024, 1024
    u, v = axes(*shape)
    rng = np.random.default_rng(2357)
    spray = noise(rng, shape, (560, 420))
    peel = noise(rng, shape, (195, 115))
    broad = noise(rng, shape, (9, 6))
    # Keep the outer heel the original colour. Wear lies beside the catch,
    # where a glove or tool enters from the front, and along short lip patches.
    cu, cv = catch
    q = np.hypot((u-cu)/.055, (v-cv)/.027)
    finger = np.exp(-((q - 1.02)/.36)**2) * smooth(cv-.009, cv+.010, v)
    pos = v + .0014 * broad
    contacts = np.exp(-((pos-.23)/.031)**2) + .8*np.exp(-((pos-.70)/.020)**2)
    lip = contacts * np.exp(-((u-.045-.0014*peel)/.0027)**2)
    contact = np.clip((.84*finger if has_catch else 0.) + lip, 0, 1)
    roughness = np.clip(role["rough"]+.032*spray+.035*peel+.012*broad-.15*contact, .30, .70)
    rgb = base(role) + (1.25*spray+1.75*peel+.8*broad)[:,:,None]
    rgb += contact[:,:,None] * np.array([6.0, 5.0, 3.0])
    # Paired alignment marks straddle the real crown/shoe joint. The bare gap
    # belongs to the mesh. UV dimensions here give a 1.4cm wide, 8cm long mark.
    joint_v = .04+.92*(23.25+32)/106
    across=np.abs(v-joint_v)
    ticks = ((1-smooth(.0065,.009,np.abs(u-.39))) *
             smooth(.002,.0035,across) * (1-smooth(.020,.023,across)))
    ink = ticks*.86 if marked else 0*ticks
    rgb=rgb*(1-ink[:,:,None])+np.array([177.,139.,74.])*ink[:,:,None]
    roughness = roughness*(1-ink)+.48*ink
    height = (.048*spray + .095*peel) * (1 - .65*contact)
    write("Cheek", rgb, roughness, np.zeros(shape), np.gradient(height), folder)
    return dict(size=[1024,1024], swatch=base(role).tolist(),
                roughnessMedian=float(np.median(roughness)), markedPercent=float(100*(ticks>.3).mean()) if marked else 0.)


def liner(role):
    shape = 256, 512
    u,v = axes(*shape)
    rng=np.random.default_rng(669)
    rows=noise(rng,shape,(136,1)); grain=noise(rng,shape,(219,8))
    # Feed marks follow circumference (U). Irregular spacing and low height keep
    # the end ring from reading as separate ribs when the map is minified.
    slow=noise(rng,shape,(18,1))
    turn=.55*rows+.24*grain+.21*np.sin(2*np.pi*(45*v+.21*slow))
    roll = np.exp(-((v-.15)/.038)**2)
    rou=role["rough"]+.090*turn+.035*(1-roll)-.052*roll
    rgb=base(role) + (3.0*turn+1.5*roll)[:,:,None]
    write("Liner",rgb,rou,np.ones(shape),np.gradient(.045*turn))
    return dict(size=[512,256],swatch=base(role).tolist(),roughnessMedian=float(np.median(rou)))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    variants=parser.add_mutually_exclusive_group()
    variants.add_argument('--continuous', action='store_true', help='Remove the seam witness marks for the continuous cheek variant.')
    variants.add_argument('--flush', action='store_true', help='Also remove contact wear at the filled catch.')
    args=parser.parse_args()
    roles=json.loads((SOURCE/"data/materials.json").read_bytes())["roles"]
    if args.continuous or args.flush:
        variant='continuous-flush' if args.flush else 'continuous'
        folder=HERE.parent/'geometry'/variant/'textures'
        folder.mkdir(parents=True,exist_ok=True)
        cheek(roles['coat'],(.34,.77),marked=False,has_catch=not args.flush,folder=folder)
        for path in HERE.glob('T_K01_D2_Liner_*.png'):
            shutil.copyfile(path,folder/path.name)
        raise SystemExit(0)
    result={"source":"candidate-port-section-p0, T_K01Port_BC and data/materials.json",
            "cheek":cheek(roles["coat"],(.34,.77)), "liner":liner(roles["bare"]),
            "BC":"sRGB / Default","ORM":"linear / Masks, R=AO G=roughness B=metallic",
            "N":"linear / normal map, DirectX +Y down, do not flip green",
            "mipmaps":"enabled","texturesUsed":["K01_D2_Cheek","K01_D2_Liner"]}
    (HERE/"surface.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
