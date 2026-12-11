"""Writes coat/manifest.json and glaze/manifest.json: files, hashes of the three states, binding, switch and rollback.

python r2_manifest.py <package dir>
"""
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True

NOTES = dict(
    coat=dict(
        kept="shipped base colour (mean unchanged), door outlines, palm polish and scuffs; round 1's orange peel in the 3-30 mm bands",
        added=["convex folds of the pressed panel and the door edges: coat drawn thin, 4 levels paler, roughness 0.40 (a crisp line where the fold catches light)",
               "creases of the pressed panel: coat gathered, 4 levels darker, occlusion 0.83",
               "a 5 mm margin round the four grip feet, the hinge flanges and the pintle bosses: 6-7 levels darker, occlusion 0.75",
               "the shipped hand-polish marks get a tone (3.5 levels darker, 1 level warmer); round 1 and the shipped map had them in roughness only",
               "film build over 6-28 cm: roughness +-0.028, tone +-1.2 levels; oil-canning of the thin sheet over 10-45 cm, slope 0.0035 rms"],
        expect="roughness 0.48 mean (field 0.49, folds 0.40, polished 0.35); normal slope 0.021 rms at mip 0, 0.017 / 0.011 / 0.008 at mips 1-3; BaseColor steps of 4-7 levels on lines 2-5 mm wide; ORM red (occlusion) 0.75-1.0, was 1.0 everywhere",
        limits=["ORM red was 255 in every shipped map: whether M_Cabin_CoatBON reads it is not known to the author. If it does not, the creases and contact margins still show through BaseColor.",
                "the fold lines are 2-3 texels (2-3 mm) wide; beyond mip 2 they fade into the panel (see measures.json toneMipsAgainstShipped)",
                "the H21 tabs and stop rails tile this map at 32 cm per repeat: they pick up arbitrary pieces of the door's lines. They are a few cm wide, under the cabinet.",
                "linings share the door islands' texel space only where their own islands lie; each island gets the lines of its own geometry"]),
    glaze=dict(
        kept="the four glaze colours, the iron flecks, round 1's irregular throwing rings and thin lips",
        added=["the glaze stops 2.3-4.6 mm above the table on the mug in a line that wanders (round 1: a straight line at 2.2 mm); the bare body below it",
               "a gathered bead of glaze over the line (up to twice the nominal thickness, darker and more saturated), fading into the wall over about 3 mm",
               "tone follows thickness twice as strongly: ring valleys darker, crests and lips paler",
               "glaze roughness 0.16 (round 1: 0.19), 0.12 in the bead, 0.20 on the thin lip"],
        expect="glaze roughness median 0.16, body 0.78; BaseColor: bare band about 35 texel rows on the mug, bead about 9 levels darker than the wall; normal slope 0.050 rms at mip 0 (the bead's edge), 0.045 / 0.032 / 0.017 at mips 1-3",
        limits=["islands overlap in the atlas. The mug lies inside the island of the second stack of cupboard bowls, and the third stack inside the dining bowl's: those stacks take the other piece's glaze line over part of their circumference (a step of at most 0.6 mm at their seam). They stand behind shut doors.",
                "the second stack still has no thin lip (it would ring the mug's wall), as in round 1",
                "the line is one height for inner and outer surfaces that share a row; insides of the pieces start above it"]))

BIND = dict(instance="MI_{finish}", parent="/Game/K01HelmNative/Materials/M_Cabin_CoatBON", textureParameters=["BaseColor", "ORM", "Normal"],
            importSettings=dict(BaseColor="sRGB on", ORM="sRGB off, TC_Masks; R = occlusion, G = roughness, B = metallic", Normal="sRGB off, TC_Normalmap; tangent space, green as shipped"),
            alpha="none; 8-bit RGB", switch="copy this folder's three T_{finish}_*.png over the same names in the staged zone folder before ue_zone.py imports; the two families are independent of each other and of Basin1032")


def main():
    package = Path(sys.argv[1]).resolve()
    measures = json.loads((package / "measures.json").read_text(encoding="utf8"))
    params = json.loads((package / "source/r2_params.json").read_text(encoding="utf8"))
    for family, finish in (("coat", "Coat1035"), ("glaze", "Glaze1035")):
        m = measures[family]
        chans = ("BaseColor", "ORM", "Normal")
        manifest = dict(
            ticket="ZG-K01-HAB-H19-DOOR-AND-GLAZE-R2", family=family, finish=finish, installed=False, clientVerified=False,
            files={c: dict(file=f"{family}/T_{finish}_{c}.png", sha256=m["exportedSHA256"][c], bytes=m["bytes"][c]["round2"]) for c in chans},
            rollback=dict(
                to63A={c: m["round1_63ASHA256"][c] for c in chans}, to58A={c: m["shipped58ASHA256"][c] for c in chans},
                how="63A = round 1 as installed in zone ...58A63A (Coat1035: BaseColor is the 58A file, ORM and Normal are round 1's; Glaze1035: all three are round 1's). To go back, restore the files with these hashes from that zone folder; to go back further, the 58A zone folder holds the shipped ones.",
                basis="every hash here was read from the zone folders when r2_make.py ran; the 63A hashes equal galley-maps.json of the 63A zone and round 1's SHA256SUMS.txt"),
            size=m["size"], budget="same sizes, channels and count as shipped (PNG source bytes: " + ", ".join(f"{c} {m['bytes'][c]['shipped58A']} -> {m['bytes'][c]['round2']}" for c in chans) + ")",
            binding={k: (v.format(finish=finish) if isinstance(v, str) else v) for k, v in BIND.items()},
            parameters=params[family], what=NOTES[family], measures=f"measures.json -> {family}")
        (package / family / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
        print("MANIFEST", family)


if __name__ == "__main__":
    main()
