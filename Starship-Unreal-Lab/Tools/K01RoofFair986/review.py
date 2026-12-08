"""Compare the actual matched Shipping captures without a contrast or exposure adjustment."""
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from K01RoofFair986.client import game, out, baseline, base
from K01Spine983.review import pair

def main():
    mount = Path(game.read(out/"selected-assets.json")["directory"])
    review = out/"review"
    assert game.read(mount/"create.json") == game.read(mount/"reopen.json")
    row = game.read(out/"model/hatches.json")
    assert game.digest(out/"model"/row["fbx"]) == game.read(mount/"recipe.json")["rows"][row["part"]]["sha256"]
    sources = {}
    for height in ("720", "1080"):
        dirs = [baseline.out/"shipping"/base.name/height, out/"shipping"/mount.name/height]
        before, after = [game.read(d/"captures.json") for d in dirs]
        samples = [report["samples"][0] for report in (before, after)]
        assert before["clientSha256"] == after["clientSha256"]
        assert all(samples[0][k] == samples[1][k] for k in
                   ("file","camera","rotation","fov","exposure","vpWidth","vpHeight"))
        old_parts,new_parts=[s["meshParts"] for s in samples]
        assert old_parts.keys()==new_parts.keys()
        assert [k for k in old_parts if old_parts[k]!=new_parts[k]]==[row["part"]]
        old_hull,new_hull=old_parts[row["part"]],new_parts[row["part"]]
        assert [k for k in old_hull if old_hull[k]!=new_hull[k]]==["triangles"]
        assert game.digest(dirs[0]/"crew-seed.json") == game.digest(dirs[1]/"crew-seed.json")
        paths = [d/"roof-service.png" for d in dirs]
        for p, report in zip(paths, (before, after)):
            assert game.digest(p) == report["images"][p.name]
        phase = game.read(dirs[1]/"phase-110.json")
        assert phase["actualPackagedClient"] and phase["passed"] and not phase["personalSaveAccessed"]
        sources[height] = [str(p) for p in paths]
    labels = ["改前  MAIN985", "改后  MAIN986"]
    for name, crop, width in (("nozzle-before-after.jpg",(1190,388,1450,524),528),
                              ("roof-before-after.jpg",(432,177,1552,687),640)):
        pair(review/name,*sources["1080"],labels,box=crop,width=width)
    pair(review/"grey-pair.jpg",review/"grey-near.png",review/"grey-grazing.png",
         ["灰模 · 斜俯口沿","灰模 · 反向低角度"],width=560)
    fit = game.read(out/"model/fit.json")
    summary = dict(shipping=sources,sectionPeakDegrees={k:fit["section"][k]["peakDegrees"] for k in ("before","after")},
                   sourceFbx=row["sha256"], retainedTriangles=fit["unchangedTriangles"],
                   launcher=game.read(out/"playable.json")["launcher"])
    assert Path(summary["launcher"]).is_file()
    game.write(review/"comparison.json",summary)

if __name__=="__main__":
    main()
