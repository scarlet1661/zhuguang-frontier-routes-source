"""Writes one manifest per family (mapping, parameters, atlas, binding) from the survey, the measures and the parameters.

python finish_manifest.py <package dir>
"""
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True

BIND = dict(
    instance="MI_{finish}", parent="/Game/K01HelmNative/Materials/M_Cabin_CoatBON", textureParameters=["BaseColor", "ORM", "Normal"],
    files="T_{finish}_BaseColor.png, T_{finish}_ORM.png, T_{finish}_Normal.png in the staged zone folder; Tools/K01Interior/ue_zone.py imports them by these names",
    importSettings=dict(BaseColor="sRGB on, default compression", ORM="sRGB off, TC_Masks; R = 1 (no AO baked), G = roughness, B = metallic", Normal="sRGB off, TC_Normalmap; tangent space, same green sign as the shipped maps"),
    alpha="none: all maps are 8-bit RGB without an alpha channel, as shipped",
    switch="per family: after the zone's bake and before ue_zone.py imports, copy this folder's T_{finish}_*.png over the same names in the staged zone folder. To switch the family off, leave the baked files in place. No material, parameter, mesh or UV changes; the three families do not depend on each other.",
    notDoneHere="nothing in Tools/, the zone folders, the pak or the shared materials was edited; the swap has not been run in the engine")

NOTES = dict(
    coat=dict(pattern="shipped BaseColor is used as it is (no BaseColor exported): colour, door outlines, palm marks and scuffs stay",
              kept="every shipped roughness departure (palm polish, rolled door edges, scuffs) after a 1-texel filter; shipped normal features after a 3-texel filter",
              replaced="normal detail finer than 3 texels by band-limited orange peel with most of its slope in the 3-30 mm bands; mean roughness 0.57 -> 0.50",
              expect="roughness 0.50 mean, 0.02 std, down to 0.23 in the palm marks; normal slope 0.023 rms (1.3 degrees) at mip 0, 0.019 at mip 1, 0.011 at mip 2: one texel is 0.85-1 mm, so the peel lives in mips 0-1 and is gone by mip 3, where the slope equals the shipped map's (0.008)",
              limits=["the 28 small tabs and stop rails (H21) tile this map at 32 cm per repeat, five times finer than the doors: on them the peel is five times too small. They are a few cm wide and in shadow under the cabinet.",
                      "the peel height implied by the slope is an estimate (see references.json)", "inner linings share the door islands: they get the same peel"]),
    basin=dict(pattern="shipped BaseColor and the metallic channel are used as they are",
               kept="tap ring, scuff arcs and drain marks from the shipped roughness and normal",
               replaced="lay that ran along U everywhere by lay that stays along U on the deck and floor and turns round the bowl on its walls; bends burnished",
               expect="roughness 0.51 mean (as shipped), 0.03 std; normal slope 0.015 rms, across the lay 4 times the slope along it on the deck",
               limits=["the unwrap is a top-down projection: a texel on the steep walls spans up to several millimetres of sheet, so the lay fades to plain satin where the wall is steeper than about 73 degrees (squeeze 3.6)",
                       "the underside of the sheet shares the texels of the top and shows the same maps (it is not seen in play)", "grooves of a real No. 4 finish are below the texel; the maps hold only the visible bundling of the lay"]),
    glaze=dict(pattern="the four shipped glaze colours and the iron flecks stay; BaseColor is exported because the bare foot and the thin rim change colour",
               kept="flecks (colour, roughness, normal); the four colour columns and their edges",
               replaced="the regular sine rings (46 per V) by irregular throwing rings; uniform glaze by a thickness that gathers above the foot and thins on the rims; a bare-body foot band",
               expect="glaze roughness 0.19 (0.14 where gathered, 0.22 where thin), body 0.78; normal slope 0.024 rms, mostly along V",
               limits=["islands overlap: the stacked bowls in column 2 share texels with the mug, so their rim gets no thin band (it would ring the mug's wall); columns 1 and 3 and the mug's own rim have it",
                       "the foot band is one straight line at V 0.040 for every piece; the stacked bowls show it only on their lowest 0.2 mm",
                       "everything but flecks and body grit is a function of V only, so nothing breaks at the seam of a piece; a glaze run or drip cannot be drawn for the same reason",
                       "the dark band of column 4 (slip bands) lies wholly in glazed rows and only receives the new rings"]))


def main():
    package = Path(sys.argv[1]).resolve()
    survey = json.loads((package / "context/survey.json").read_text(encoding="utf8"))
    measures = json.loads((package / "measures.json").read_text(encoding="utf8"))
    params = json.loads((package / "source/finish_params.json").read_text(encoding="utf8"))
    for family, finish in (("coat", "Coat1035"), ("basin", "Basin1032"), ("glaze", "Glaze1035")):
        rows, m = survey[finish], measures[family]
        islands = {}
        for r in rows:
            key = (tuple(r["uvMin"]), tuple(r["uvMax"]))
            islands.setdefault(key, []).append(r["object"])
        manifest = dict(
            ticket="ZG-K01-HAB-H19-GALLEY-FINISH-CALIBRATION", family=family, finish=finish, installed=False, clientVerified=False,
            exported={c: dict(file=f"{family}/T_{finish}_{c}.png", sha256=m["exportedSHA256"][c], bytes=m["exportedBytes"][c], replacesSHA256=m["shippedSHA256"][c], replacesBytes=m["shippedBytes"][c]) for c in m["exported"]},
            notExported={c: "shipped file stays: " + m["shippedSHA256"][c] for c in ("BaseColor", "ORM", "Normal") if c not in m["exported"]},
            size=m["size"], budget=dict(texelsBefore=m["size"][0] * m["size"][1], texelsAfter=m["size"][0] * m["size"][1], pngBytesBefore=sum(m["shippedBytes"][c] for c in m["exported"]), pngBytesAfter=sum(m["exportedBytes"].values()),
                                        note="same sizes and channel count as shipped; PNG bytes are source size, the cooked size depends on the engine's compression"),
            binding={k: (v.format(finish=finish) if isinstance(v, str) else v) for k, v in BIND.items()},
            mapping=dict(objects=len(rows), triangles=sum(r["triangles"] for r in rows), uvLayers=sorted({r["uvLayer"] for r in rows}),
                         cmPerU=sorted({r["cmPerU"][1] for r in rows}), cmPerV=sorted({r["cmPerV"][1] for r in rows}),
                         islands=[dict(uvMin=list(k[0]), uvMax=list(k[1]), sharedBy=v) for k, v in sorted(islands.items())],
                         outsideUnitSquare=[r["object"] for r in rows if min(r["uvMin"]) < -0.06 or max(r["uvMax"]) > 1.06]),
            parameters=params[family], what=NOTES[family], measures=f"measures.json -> {family}")
        (package / family / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
        print("MANIFEST", family, len(rows), "objects", len(islands), "islands", manifest["budget"])


if __name__ == "__main__":
    main()
