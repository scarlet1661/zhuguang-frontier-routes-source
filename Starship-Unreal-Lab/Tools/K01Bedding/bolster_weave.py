"""Author matched pigment and tangent-normal maps for the B backrest's 32 cm repeat."""
from pathlib import Path
import json

import numpy as np
from PIL import Image

from wall_fabric import OUT as BASE, TEX


OUT = BASE.parent / "bedside-wall-b-weave-r2"
SIZE = 1024
WARP, WEFT = 208, 180
TILE_MM = 320.0


def sample_grid(grid, x, y):
    """Smooth interpolation across a periodic array of dye or yarn offsets."""
    h, w = grid.shape
    col, row = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    a, b = x - col, y - row
    a = a * a * (3 - 2 * a)
    b = b * b * (3 - 2 * b)
    lo = grid[row % h, col % w] * (1-a) + grid[row % h, (col+1) % w] * a
    hi = grid[(row+1) % h, col % w] * (1-a) + grid[(row+1) % h, (col+1) % w] * a
    return lo * (1-b) + hi * b


def build():
    rng = np.random.default_rng(78312)
    def yarn_field(h,w):
        return rng.standard_normal((h,w)).astype(np.float32)

    warp_path, weft_path = yarn_field(17, 24), yarn_field(22, 19)
    warp_dyes, weft_dyes = yarn_field(46, WARP), yarn_field(WEFT, 49)
    warp_flecks, weft_flecks = yarn_field(121, WARP), yarn_field(WEFT, 119)
    nap = yarn_field(100, 105)
    mottling = yarn_field(31, 29)
    y, x = np.ogrid[:SIZE, :SIZE]
    height = np.zeros((SIZE,SIZE), dtype=np.float32)
    pigment = np.zeros((SIZE,SIZE,3), dtype=np.float32)
    # Four subpixel fabric samples per texel. Mips can average the yarn ends at aisle distance.
    for oy, ox in ((.25,.25),(.25,.75),(.75,.25),(.75,.75)):
        u, v = (x + ox)/SIZE, (y + oy)/SIZE
        wx = WARP*u + .27*sample_grid(warp_path,24*u,17*v)
        wy = WEFT*v + .25*sample_grid(weft_path,19*u,22*v)
        ix, iy = np.floor(wx).astype(np.int32), np.floor(wy).astype(np.int32)
        warp = sample_grid(warp_dyes, ix, 46*v)
        weft = sample_grid(weft_dyes, 49*u, iy)
        warp_tip = sample_grid(warp_flecks, ix, 121*v)
        weft_tip = sample_grid(weft_flecks, 119*u, iy)
        # Elliptical, slightly unequal yarns. The upper yarn passes over two neighbours.
        cross_x = (2*(wx-ix)-1) / (1.02 + .085*np.tanh(warp_tip))
        cross_y = (2*(wy-iy)-1) / (1.01 + .095*np.tanh(weft_tip))
        warp_top = .5 + .5*np.sin((wy-ix)*np.pi/2)
        weft_top = .5 - .5*np.sin((iy+1-wx)*np.pi/2)
        hw = (.148 + .151*warp_top)*np.sqrt(np.maximum(0,1-cross_x**2))
        hf = (.153 + .155*weft_top)*np.sqrt(np.maximum(0,1-cross_y**2))
        warp_visible = .5 + .5*np.tanh((hw-hf)/.027)
        dye = warp_visible*warp + (1-warp_visible)*weft
        tip = warp_visible*warp_tip + (1-warp_visible)*weft_tip
        pile = sample_grid(nap,105*u,100*v)
        cloud = sample_grid(mottling,29*u,31*v)
        # The nap is compressed by the upholstery, with two fine ply traces on the exposed yarn.
        twist_w = np.sin(2*np.pi*(1.5*wx+.4*wy))
        twist_f = np.sin(2*np.pi*(1.5*wy-.375*wx))
        twist = warp_visible*twist_w + (1-warp_visible)*twist_f
        relief = .66*np.maximum(hw,hf) + .008*tip + .003*pile + .005*twist
        height += relief * .25
        # Yarn shades die out within millimetres. No colour offset runs along an entire yarn.
        # Give the over/under direction a little more weight than the short dyed ends.
        # A stronger dye mixture broke into blotches under the actual berth lamp.
        value = 6.7*np.tanh(.78*dye+.36*tip) + 1.25*pile + .85*cloud
        value += 7.0*(warp_visible-.5) + 1.65*twist
        value -= 3.0*np.clip((.18-np.maximum(hw,hf))/.11, 0, 1)
        fleck = np.tanh(.8*dye-.4*tip)
        pigment[:,:,0] += (value + 1.0*fleck) * .25
        pigment[:,:,1] += value * .25
        pigment[:,:,2] += (.97*value - .75*fleck) * .25

    folder = OUT/"textures"
    folder.mkdir(parents=True,exist_ok=True)
    previous = np.asarray(Image.open(BASE/"textures"/(TEX+"BC.png")).convert("RGB"),dtype=np.float32)
    pigment += previous.mean(axis=(0,1),dtype=np.float64) - pigment.mean(axis=(0,1),dtype=np.float64)
    albedo = np.rint(np.clip(pigment,0,255)).astype(np.uint8)
    Image.fromarray(albedo).save(folder/(TEX+"BC.png"))
    # mm per texel; wrap derivatives at the repeat. Same DirectX tangent convention as B.
    scale = SIZE / (2*TILE_MM)
    dx = scale*(np.roll(height,-1,1) - np.roll(height,1,1))
    dy = scale*(np.roll(height,-1,0) - np.roll(height,1,0))
    n = np.stack((-dx,dy,np.ones_like(dx)),axis=-1)
    n /= np.linalg.norm(n,axis=-1,keepdims=True)
    Image.fromarray(np.rint((.5*n+.5)*255).astype(np.uint8)).save(folder/(TEX+"N.png"))

    def stats(rgb):
        luma = rgb @ np.array([.2126,.7152,.0722],dtype=np.float32)
        return dict(meanRGB=rgb.mean(axis=(0,1),dtype=np.float64).round(3).tolist(),
                    localSD=round(float(luma.std()),3),
                    rowMeanSD=round(float(luma.mean(1).std()),3),
                    columnMeanSD=round(float(luma.mean(0).std()),3))
    info = dict(resolution=SIZE,tileMm=TILE_MM,warpEnds=WARP,weftPicks=WEFT,
                previous=stats(previous),candidate=stats(albedo))
    (OUT/"swatch.json").write_text(json.dumps(info,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(info),flush=True)


def review():
    from PIL import ImageDraw
    import hashlib
    import wall_review

    wall_review.ROOT = OUT
    frames = {}
    for height in (720,1080):
        folders = [BASE/"shipping/after"/str(height), OUT/"shipping"/str(height)]
        receipts = [json.loads((p/"captures.json").read_bytes()) for p in folders]
        assert receipts[0]["samples"]==receipts[1]["samples"]
        for name in ("aisle","backrest-near"):
            files = [p/(name+".png") for p in folders]
            for p,r in zip(files,receipts):
                assert hashlib.sha256(p.read_bytes()).hexdigest()==r["images"][p.name]
            frames[f"{height}/{name}"] = [str(f.relative_to(BASE.parent)) for f in files]
            if (height,name) in ((720,"aisle"),(1080,"backrest-near")):
                wall_review.panel(files,["原 B 版", "细化后"],name+"-compare.jpg",1120)
            if height==1080 and name=="backrest-near":
                # Native pixels from the lit left cushion through the first dart. No re-sampling.
                box = (402,383,994,719)
                w,h = box[2]-box[0],box[3]-box[1]
                board = Image.new("RGB",(2*w+6,h+44),wall_review.BACKGROUND)
                draw = ImageDraw.Draw(board)
                for i,(p,label) in enumerate(zip(files,("原 B 版","细化后"))):
                    x = i*(w+6)
                    draw.text((x+12,6),label,font=wall_review.FONT,fill=(237,235,228))
                    with Image.open(p) as image:
                        board.paste(image.crop(box),(x,44))
                board.save(OUT/"weave-detail-1to1.png")
    (OUT/"view-index.json").write_text(json.dumps(frames,indent=2)+"\n",encoding="utf-8")


if __name__ == "__main__":
    import sys
    if sys.argv[1:]==["review"]:
        review()
    else:
        build()
