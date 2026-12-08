"""Check the single changed FBX group and compare the original pixels at the locker camera."""
import os
import sys

os.environ["WF_TL26_ENTRY_REVISION"] = "r2"
sys.dont_write_bytecode = True

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scope import ART, BASE, OUT, HELM, PACK, PART, read, sha, write
from r1_identity import R1, actual_pieces
from compare_crew import faces


def verify_mesh():
    def exported(pack):
        return faces(ART / pack / "fbx" / (PART + ".fbx"))
    g2, old, new = (exported(pack) for pack in (HELM, R1, PACK))
    assert g2[0] == old[0] == new[0]
    inherited = (g2[1] & old[1])
    assert inherited.total() == 1219 and not (inherited - new[1])
    before, _, _, _ = actual_pieces(R1, old[1])
    after, zones, coords, error = actual_pieces(PACK, new[1])
    changed = sorted(n for n in before.keys() | after.keys() if before[n] != after[n])
    prefix = "suit_locker_cradle_latch"
    assert changed == [prefix, prefix + "_base", prefix + "_paddle"]
    assert {n: set(zones[n]) for n in changed} == {
        prefix: {"ring"}, prefix + "_base": {"console"}, prefix + "_paddle": {"rail"}}
    plan = read(BASE / "after/inspection-plan.json")
    box = next(b for b in plan["boxes"] if b["name"] == "suit_locker")
    keeper = np.vstack([np.vstack(coords[n]) for n in changed])
    assert (keeper.min(axis=0) >= box["min"]).all() and (keeper.max(axis=0) <= box["max"]).all()
    selection = read(OUT / "selection.json")
    prior = read(BASE / "selection.json")
    assert selection["before"] == prior["after"] and selection["collisionSHA256"] == prior["collisionSHA256"]
    assert {n for n in selection["after"] if selection["after"][n] != selection["before"][n]} == {PART}
    write(OUT / "review/mesh.json", dict(changed=changed, cornerJoinMaxErrorCm=error,
        identicalG2Polygons=inherited.total(), identicalR1Polygons=(old[1] & new[1]).total(),
        triangleDelta=5253-5181, setup=new[0], keeperBoundsCm=[keeper.min(0).tolist(),keeper.max(0).tolist()],
        box=box, keeperSwatches={n:dict(zones[n]) for n in changed}, otherMeshes=48))


def photo():
    from b2_kit import Pieces
    from w1_view import Cam, raster
    view, = read(OUT / "after/inspection-plan.json")["shots"]
    cam = Cam(view["eye"],view["target"],view["hfov"],1280,720)
    transforms = {k: np.vstack([np.reshape(v,(3,4)),[0,0,0,1]]) for k,v in view["transforms"].items()}
    originals = read(OUT / "client-review.json")["originals"]["r2-entry-locker.png"]
    images = []
    entries = {}
    for key, pack in (("before",R1),("after",PACK)):
        from pathlib import Path
        raw = Path(originals[key]["path"])
        assert sha(raw) == originals[key]["sha256"]
        with Image.open(raw) as source:
            img = source.convert("RGB")
        images.append(img)
        scene = Pieces(ART / pack / "data/pieces.npz")
        triangles, polygons = scene.tris(scene.part != "SM_TL26_Glass", transforms)
        ids, _ = raster(cam, triangles, polygons, window=(500,130,800,300))
        def mask(prefix):
            return np.isin(ids,np.flatnonzero(np.char.startswith(scene.piece,prefix)))
        def ranges(row):
            hits = np.flatnonzero(row) + 500
            return [[int(a[0]),int(a[-1])] for a in np.split(hits,np.flatnonzero(np.diff(hits)!=1)+1) if len(a)]
        ring = mask("suit_helmet_neck_ring")
        latch = mask("suit_locker_cradle_latch")
        paddle = mask("suit_locker_cradle_latch_paddle")
        def color(region):
            rgb = np.asarray(img)[130:300,500:800][region]
            return np.median(rgb,axis=0).round().astype(int).tolist()
        entries[key] = dict(sha256=sha(raw),ringRow236=ranges(ring[106]),keeperRow236=ranges(latch[106]),
            ringProjectedPx=int(ring.sum()), paddleProjectedPx=int(paddle.sum()),
            screenshotMedianRGB=dict(ring=color(ring),bodyAndBase=color(latch & ~paddle),paddle=color(paddle)),
            actualPreviouslyHiddenStripMedianRGB=np.median(np.asarray(img)[236,598:630],axis=0).round().astype(int).tolist())
    assert entries["before"]["keeperRow236"]==[[598,629]]
    assert entries["after"]["ringRow236"]==[[595,720]] and entries["after"]["keeperRow236"]==[[578,594]]
    write(OUT/"review/keeper-pixels.json",dict(pixelLabels="Geometry projected at the 720p Shipping camera. RGB values are sampled from the unmodified captures.",originals=entries))
    crop=(487,48,815,285)
    canvas=Image.new("RGB",(688,284),"#202426")
    draw=ImageDraw.Draw(canvas)
    font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",17)
    for index,label in enumerate(("返修一　扣体在颈环正前方","返修二　弧形扣移向舱壁")):
        x=10 + index*341
        draw.text((x,4),label,font=font,fill="#efefea")
        canvas.paste(images[index].crop(crop),(x,36))
    canvas.save(OUT/"review/keeper-before-after.png")
    print(entries, flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "mesh":
        verify_mesh()
    elif sys.argv[1] == "photo":
        photo()
