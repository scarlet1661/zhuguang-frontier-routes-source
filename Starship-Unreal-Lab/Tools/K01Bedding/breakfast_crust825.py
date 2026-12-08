"""Bake pan-contact browning across the egg UV island, measured from its actual rim."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

LAB = Path(__file__).resolve().parents[2]
ORIGINAL = LAB / "Automation/Evidence/K01Breakfast823/finish/T_K01_Breakfast_BC.png"
OUT = LAB / "Automation/Evidence/K01Breakfast825/finish"


def smooth(lo, hi, x):
    t = np.clip((x-lo)/(hi-lo), 0., 1.)
    return t*t*(3.-2.*t)


def mix(a, b, weight):
    return a + (b-a)*weight[..., None]


def bake():
    shape = json.loads((OUT / "edge.json").read_bytes())
    img = Image.open(ORIGINAL).convert("RGB")
    cell = img.height//2
    col, row = np.meshgrid((np.arange(cell)+.5)/cell, (np.arange(cell)+.5)/cell)
    # Inverse of the planar egg UV and the existing atlas's four-percent inset.
    x = (col-.5)*2.23/.92
    y = (.5-row)*2.23/.92
    a = np.arctan2(y, x)
    outline = np.asarray(shape["radii"])
    t = (a/(2*np.pi) % 1)*len(outline)
    i = np.floor(t).astype(int)
    rim = outline[i]*(1-(t-i)) + outline[(i+1) % len(outline)]*(t-i)
    cm_per_radius = np.hypot(shape["halfWidthCm"]*np.cos(a), shape["halfHeightCm"]*np.sin(a))
    depth = (rim-np.hypot(x,y))*cm_per_radius
    hot = np.zeros_like(depth)
    for centre, width, strength in shape["hotspots"]:
        delta = np.arctan2(np.sin(a-centre), np.cos(a-centre))
        hot = np.maximum(hot, strength*np.exp(-(delta/width)**2))

    base = np.asarray(img)[:cell,:cell].astype(float)
    # Sample the existing photographic blister pattern in physical centimetres.
    # Its luminance breaks up the contact line and the darkest spots within it.
    lace = np.asarray(img)[:cell,cell:2*cell].astype(float)
    px, py = x*shape["halfWidthCm"], y*shape["halfHeightCm"]
    def mirrored(v):
        return np.rint((cell-1)*(1-np.abs(v%2-1))).astype(int)
    speck = lace[mirrored((py-.28*px)/2.1), mirrored((px+.28*py)/2.1)]
    fleck = np.clip((166.-speck@np.array([.21, .72, .07]))/63., -1., 1.)
    depth += .065*np.sin(17*a+.85) + .032*np.sin(41*a-.2) - .065*fleck
    amber_width = .08 + .29*hot
    halo = smooth(.05,.53,hot)*(1-smooth(amber_width-.04, amber_width+.40, depth))
    amber = smooth(.22,.85,hot)*(1-smooth(amber_width-.19, amber_width+.12, depth))
    dark = smooth(.53,1.,hot)*(1-smooth(.00,.21,depth))*(.28+.62*smooth(-.48,.58,fleck))

    rgb = mix(base, np.array([235,207,158.])+fleck[...,None]*-6., halo*.93)
    rgb = mix(rgb, np.array([205,153,92.])+fleck[...,None]*-11., amber*.90)
    rgb = mix(rgb, np.array([147,92,47.])+fleck[...,None]*-10., dark*.87)
    img.paste(Image.fromarray(np.uint8(np.clip(np.rint(rgb),0,255))), (0,0))
    destination = OUT / ORIGINAL.name
    img.save(destination)
    old, updated = np.asarray(Image.open(ORIGINAL)), np.asarray(Image.open(destination))
    assert np.array_equal(old[:,cell:],updated[:,cell:]) and np.array_equal(old[cell:,:cell],updated[cell:,:cell])
    assert np.array_equal(old[cell//2-8:cell//2+8,cell//2-8:cell//2+8],
                          updated[cell//2-8:cell//2+8,cell//2-8:cell//2+8])
    print("Updated egg white tile; remaining seven swatches are identical.")


if __name__ == "__main__":
    bake()
