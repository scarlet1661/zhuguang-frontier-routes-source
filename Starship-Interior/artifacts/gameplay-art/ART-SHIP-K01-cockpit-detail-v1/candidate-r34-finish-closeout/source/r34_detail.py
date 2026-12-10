"""K01 cockpit R34 (ZG-K01-R34-FINISH-CLOSEOUT): three finish changes on the R33 build, nothing else.

The R32 and R33 generators are byte-identical copies (r32_detail.py, r33_detail.py). This file swaps
three things in the R32 generator before it runs, so every other part comes out exactly as in R33:

  1. deviation card paper      Field | matt rag paper  ->  E2 | warm ivory infill
       In the client the rag paper finish carries the flight-dispatch text map, which printed its strokes
       across the blank card. Warm ivory has no map and is already on the compass card in the same part group.
  2. deck seam strip top face   Binnacle | field-grey stoved enamel  ->  Cabin | warm grey glass-reinforced trim
       Client metalness 0.41 left the enamel almost as dark as the bare strip. The trim is metal 0.07 and is
       already used by retained cabin parts and by the R32 fascia panels. Section, heads and chamfers unchanged.
  3. map light lens             E2 | unpowered smoked indicator glass  ->  K01 service bridge | anti-reflective
       smoke crystal, plus a dark backing disc behind the lens (the barrel's own dark anodise) so the glass
       shows a dark lamp cavity. Retaining ring and bowl unchanged.

Geometry: identical to R33 except the backing disc (92 triangles) inside the map light head.
"""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r33_detail as r33  # unmodified copy of the R33 generator
d = r33.d                 # unmodified copy of the R32 generator, as loaded by it

CRYSTAL = "K01 service bridge | anti-reflective smoke crystal"
CARD = "R32 | standby compass | compensator box and blank deviation card holder"
LAMP = "R32 | starboard bow map light | eyeball, fluted barrel and lens"
STRIPS = "R32 | deck seam | "
FINISHES_CHANGED = [
    dict(part="deviation card paper (card face and the tongue in the thumb notch)", object=CARD,
         module=d.HARDWARE, was=d.PAPER, now=d.IVORY),
    dict(part="deck seam strip top lamina (every strip)", object=STRIPS + "*", module=d.SHELL,
         was=d.FIELDGREY, now=d.GRP),
    dict(part="map light lens dome", object=LAMP, module=d.HARDWARE, was=d.SMOKED, now=CRYSTAL),
    dict(part="map light backing disc behind the lens (new geometry, 92 triangles)", object=LAMP,
         module=d.HARDWARE, was=None, now=d.DARK),
]


def seam_strip(group, name, along, fixed, t0, t1, panels, hw):
    """r32_detail.seam_strip with one finish changed: the 0.2 mm top lamina."""
    X, Y, Z = d.X, d.Y, d.Z
    part = d.Part(name, d.SHELL, panels)
    top = 0.45
    section = ((-hw, -0.05), (-hw, 0.12), (-hw + 0.4, top), (hw - 0.4, top), (hw, 0.12), (hw, -0.05))

    def point(t, a, h):
        return Vector((t, fixed + a, d.DECK_TOP + h)) if along == "x" else Vector((fixed + a, t, d.DECK_TOP + h))

    k = (hw - 0.4) / hw
    part.loft([[point(t, a * s, min(h, cap)) for a, h in section]
               for t, s, cap in ((t0, k, 0.12), (t0 + 0.4, 1, 1), (t1 - 0.4, 1, 1), (t1, k, 0.12))], d.ALLOY)
    lamina = hw - 0.4 - 0.06
    part.loft([[point(t0 + 0.5, -lamina, h), point(t1 - 0.5, -lamina, h), point(t1 - 0.5, lamina, h),
                point(t0 + 0.5, lamina, h)] for h in (top - 0.03, top + 0.02)], d.GRP)       # R32: FIELDGREY
    count = max(2, round((t1 - t0) / 18.0) + 1)
    frame = d.Frame(Vector((0, 0, d.DECK_TOP)), X.copy(), Y.copy(), Z.copy())
    for i in range(count):
        t = t0 + 2.2 + (t1 - t0 - 4.4) * i / (count - 1)
        d.flush_screw(part, frame, *((t, fixed) if along == "x" else (fixed, t)), top + 0.02, 0.42, 8, d.DARK)
    return part.build(group)


def map_light(group, probe):
    """r32_detail.map_light with the lens in real glass and a dark backing disc behind it."""
    Z = d.Z
    BLACK, DARK, NICKEL, AMBER = d.BLACK, d.DARK, d.NICKEL, d.AMBER
    frame, _, bow = d.bow_frame(probe, "starboard", 1.5, 2.9)
    tag = "R32 | starboard bow map light | "
    foot = d.Part(tag + "bow saddle, socket and screws", d.HARDWARE, (bow,))
    d.saddle(foot, frame, 2.9, ((0.3, 1.0), (0.8, 1.25), (1.5, 1.25), (1.7, 1.05)))
    ball = frame.P(0, 0, 1.9)
    g = (Vector((722, -12, 105)) - ball).normalized()
    e1 = Z.cross(g).normalized()
    e2 = g.cross(e1).normalized()
    head = d.Part(tag + "eyeball, fluted barrel and lens", d.HARDWARE)
    d.turned(head, ball, g, e1, e2,
             ((-1.1, 0.3), (-0.8, 0.85), (0.0, 1.15), (0.7, 0.95), (0.9, 0.95), (0.9, 1.05), (2.6, 1.05),
              (2.7, 1.2), (3.3, 1.2), (3.4, 1.12), (3.47, 1.1), (3.47, 0.84), (3.4, 0.8),
              (2.8, 0.48), (2.85, 0.4), (2.92, 0.25), (2.95, 0.1)), 24,
             [BLACK, BLACK, BLACK, BLACK, DARK, DARK, DARK, DARK, DARK, NICKEL, NICKEL, NICKEL, NICKEL,
              CRYSTAL, CRYSTAL, CRYSTAL], flutes=(7, 8))                                    # R32: SMOKED
    for k in (0, 1):
        spot = ball + g * 3.47 + (e1 if k == 0 else -e1) * 0.97
        d.turned(head, spot, g, e1, e2, ((-0.06, 0.08), (0.004, 0.08)), 6, DARK)
    lens = ball + g * 2.9
    d.MEASURED["map light front"] = dict(ringFaceCm=[1.68, 2.2], bowlMouthCm=1.6, bowlDepthCm=0.6, lensCm=0.96,
                                         emission="none", lensCentre=[round(v, 3) for v in lens],
                                         closeViewEye=[round(v, 3) for v in lens + (g * 0.92 + e1 * 0.3 + e2 * 0.25).normalized() * 26])
    d.turned(head, ball + g * 1.75, e1, g, e2, ((0.95, 0.3), (1.28, 0.3), (1.36, 0.2)), 10, AMBER)
    # New in R34: a dark disc 0.2 mm behind the lens seat, inside the closed barrel, so that the glass
    # shows a dark cavity. It is the last shell added, so every R32 vertex keeps its index.
    d.turned(head, ball, g, e1, e2, ((2.70, 0.47), (2.78, 0.47)), 24, DARK)
    d.MEASURED["map light lens"] = dict(lens=CRYSTAL, backingDisc=dict(finish=DARK, diameterCm=0.94,
                                                                       behindLensSeatCm=0.02, thicknessCm=0.08))
    return [p.build(group) for p in (foot, head)]


def build():
    if CRYSTAL not in d.bpy.data.materials:
        raise ValueError("The smoke crystal finish is not in the R29b scene")
    d.PAPER = d.IVORY            # PAPER is used only for the deviation card (two boxes in compass())
    d.seam_strip = seam_strip
    d.map_light = map_light
    rows32, rows33 = r33.build()
    for obj in d.bpy.data.objects:
        if obj.name.startswith("R32 |") and obj.type == "MESH":
            used = {m.name for m in obj.data.materials}
            if "Field | matt rag paper" in used or d.SMOKED in used \
                    or (obj.name.startswith(STRIPS) and d.FIELDGREY in used):
                raise ValueError(("A replaced finish is still in use", obj.name))
    return rows32, rows33
