"""One-off: turn the copied r30_detail.py into r31_detail.py (kept for the record of what changed)."""
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
t = path.read_text(encoding="utf8")


def swap(a, b, count=1):
    global t
    if t.count(a) < 1 or (count and t.count(a) != count):
        raise SystemExit(("unexpected occurrences", a[:60], t.count(a)))
    t = t.replace(a, b)


doc_end = t.index('"""', 3) + 3
t = '''"""R31 geometry: the R30 windscreen furniture and deck hardware rebuilt on the revised R29b scene,
with the five reworks asked for after the Shipping client frames.

1. Sun visor: quilted cloth panel (four pads on a backing board, bound edge), arms and hinge tube in
   the rail's charcoal anodise, stow clip in the rail's field grey.
2. Map light: unlit smoked glass in place of the emissive reading lens.
3. Deviation card: rag paper set back inside a raised holder rim, still blank.
4. Deck seam strips: bead-blasted aluminium, 0.45 cm high with a 40 degree chamfer that stays a hard
   edge, black-oxide screw heads.
5. Bow grab handles: bar and feet in the graphite enamel of the instrument pulls.
Every new part also gets a box-projected UV layer so mapped finishes have coordinates.

Authoring follows r29_detail.py (Frame / Part, closed shells, finishes already in the scene).
Every mounting face is measured again by ray in the opened R29b scene; nothing that exists is edited.
"""''' + t[doc_end:]

swap('GROUP = "R30 | Windscreen furniture and deck hardware"', 'GROUP = "R31 | Windscreen furniture and deck hardware"')
swap('SKIN = "Binnacle | deep green-grey grained glare skin"\n',
     'CLOTH = "Cabin | flax grey pin-grain headliner"\n'
     'BOXING = "K01 upholstery | dense charcoal boxing"\n'
     'BINDING = "E2 | upholstery binding"\n'
     'CHARCOAL = "Binnacle | warm charcoal anodised aluminium"\n'
     'FIELDGREY = "Binnacle | field-grey stoved enamel"\n'
     'GRAPHITE = "K01 quadrant | graphite blue cast enamel"\n'
     'OXIDE = "K01 quadrant | black oxide sleeve"\n'
     'PAPER = "Field | matt rag paper"\n')
swap('LENS = "K01 working finish | console reading lens"', 'SMOKED = "E2 | unpowered smoked indicator glass"')
swap('raise ValueError(("Open R30 shell", self.name))', 'raise ValueError(("Open R31 shell", self.name))')
swap('''        mesh.set_sharp_from_angle(angle=math.radians(38))
''', '''        mesh.set_sharp_from_angle(angle=math.radians(38))
        layer = mesh.uv_layers.new(name="UVMap")   # box projection, 25 cm per tile
        for poly in mesh.polygons:
            n = poly.normal
            axis = max(range(3), key=lambda i: abs(n[i]))
            i, j = [k for k in range(3) if k != axis]
            for li in poly.loop_indices:
                co = mesh.vertices[mesh.loops[li].vertex_index].co
                layer.data[li].uv = (co[i] / 25.0, co[j] / 25.0)
''')
swap('''def flush_screw(part, frame, a, b, top, radius=0.34, sides=8):''',
     '''def flush_screw(part, frame, a, b, top, radius=0.34, sides=8, head=STAINLESS):''')
swap('''(0.40, top - 0.02))], [STAINLESS, STAINLESS, STAINLESS, SEAL])''',
     '''(0.40, top - 0.02))], [head, head, head, SEAL])''')

# ---- sun visor
a, b = t.index("def sun_visor(group, probe):"), t.index("def saddle(part, frame, half_length, boss):")
visor = t[a:b]
p0 = visor.index("    chord, half, width = 26.0, 0.45, 23.0")
p1 = visor.index("    rows = [panel]")
visor = visor[:p0] + '''    chord, half, width = 26.0, 0.56, 23.0
    slab = Frame(hinge, aft, up, Y.copy())
    mid = chord / 2 + 0.2

    panel = Part(tag + "quilted visor panel with bound edge, hinge tube and pull tab", SHELL)
    outline = rrect(chord / 2 - 0.3, width - 0.3, 2.3, 5)
    panel.loft([[slab.P(mid + a, b, c) for a, c in outline] for b in (-0.28, 0.28)], BINDING)   # backing board
    for da in (-6.2, 6.2):                                 # four stuffed pads; the gaps are the seams
        for dc in (-11.45, 11.45):
            panel.loft([[slab.P(mid + da + a, b, dc + c)
                         for a, c in rrect(5.75 - d, 10.55 - d, max(1.5 - d, 0.4), 4)]
                        for b, d in ((-half, 0.5), (-0.42, 0.12), (-0.2, 0), (0.2, 0), (0.42, 0.12), (half, 0.5))],
                       CLOTH)
    tube(panel, [slab.P(mid + a, 0, c) for a, c in outline], 0.5, 8, BOXING, up, closed=True)   # bound edge
    turned(panel, hinge - Y * 20.0, Y, aft, up, ((0, 0.42), (0.12, 0.52), (39.88, 0.52), (40, 0.42)), 16,
           CHARCOAL)
    panel.box(slab, (chord - 2.4, chord + 1.7), (-half - 0.16, -half + 0.06), (-15.1, -12.9), OLIVE)
    panel.box(slab, (chord - 2.1, chord - 1.2), (-half - 0.22, -half + 0.06), (-15.3, -12.7), BLACK)

''' + visor[p1:]
for old, new in ((", 1.3, c0, c1, ALLOY)", ", 1.3, c0, c1, CHARCOAL)"),
                 ("((0, 0.85), (c1 - c0 + 0.06, 0.85)), 20,\n                   ALLOY)",
                  "((0, 0.85), (c1 - c0 + 0.06, 0.85)), 20,\n                   CHARCOAL)"),
                 ("for c, d in ((-0.08, 0), (0.22, 0), (0.3, 0.08))], STEEL)",
                  "for c, d in ((-0.08, 0), (0.22, 0), (0.3, 0.08))], FIELDGREY)"),
                 ("(0.5, -0.6), (-0.3, -0.7), (-1.3, -0.66)], 0.12, -0.8, 0.8, STEEL)",
                  "(0.5, -0.66), (-0.3, -0.76), (-1.3, -0.74)], 0.12, -0.8, 0.8, FIELDGREY)")):
    if visor.count(old) != 1:
        raise SystemExit(("visor", old))
    visor = visor.replace(old, new)
t = t[:a] + visor + t[b:]

# ---- saddles, handles
swap("def saddle(part, frame, half_length, boss):", "def saddle(part, frame, half_length, boss, finish=ALLOY):")
swap("for c, d in ((-0.04, 0), (0.3, 0), (0.4, 0.1))], ALLOY)", "for c, d in ((-0.04, 0), (0.3, 0), (0.4, 0.1))], finish)")
swap("turned(part, frame.o, frame.w, frame.u, frame.v, boss, 20, ALLOY)",
     "turned(part, frame.o, frame.w, frame.u, frame.v, boss, 20, finish)")
swap("((0.3, 0.95), (0.9, 0.86), (1.5, 0.8)))", "((0.3, 0.95), (0.9, 0.86), (1.5, 0.8)), GRAPHITE)")
swap("0.8, 12, ALLOY, frame.u)", "0.8, 12, GRAPHITE, frame.u)")

# ---- deviation card, lens
swap("    under.box(window, (-1.5, 1.5), (-6.5, -4.2), (-1.4, -1.3), DARK)\n"
     "    under.box(window, (-1.3, 1.3), (-6.3, -4.4), (-1.32, -1.27), IVORY)\n",
     "    under.box(window, (-1.5, 1.5), (-6.5, -4.2), (-1.42, -1.34), DARK)             # holder back\n"
     "    under.box(window, (-1.3, 1.3), (-6.3, -4.4), (-1.36, -1.31), PAPER)            # blank card, set back\n"
     "    for a0, a1, b0, b1 in ((-1.5, -1.25, -6.5, -4.2), (1.25, 1.5, -6.5, -4.2), (-1.5, 1.5, -4.45, -4.2),\n"
     "                           (-1.5, 1.5, -6.5, -6.25)):\n"
     "        under.box(window, (a0, a1), (b0, b1), (-1.42, -1.2), DARK)                  # raised rim\n")
swap("[BLACK, BLACK, BLACK, BLACK, DARK, DARK, DARK, DARK, DARK, DARK, LENS]",
     "[BLACK, BLACK, BLACK, BLACK, DARK, DARK, DARK, DARK, DARK, DARK, SMOKED]")

# ---- seam strips
swap("    section = ((-hw, -0.05), (-hw, 0.10), (-hw + 0.28, 0.22), (hw - 0.28, 0.22), (hw, 0.10), (hw, -0.05))",
     "    top = 0.45                                           # R30 was 0.22 with a 23 degree, smoothed chamfer\n"
     "    section = ((-hw, -0.05), (-hw, 0.12), (-hw + 0.4, top), (hw - 0.4, top), (hw, 0.12), (hw, -0.05))")
swap("    k = (hw - 0.25) / hw\n", "    k = (hw - 0.4) / hw\n")
swap("for t, s, cap in ((t0, k, 0.10), (t0 + 0.25, 1, 1), (t1 - 0.25, 1, 1), (t1, k, 0.10))], CHAMPAGNE)",
     "for t, s, cap in ((t0, k, 0.12), (t0 + 0.4, 1, 1), (t1 - 0.4, 1, 1), (t1, k, 0.12))], ALLOY)")
swap("        flush_screw(part, frame, *((t, fixed) if along == \"x\" else (fixed, t)), 0.22)",
     "        flush_screw(part, frame, *((t, fixed) if along == \"x\" else (fixed, t)), top, 0.42, 8, OXIDE)")

t = t.replace("R30 |", "R31 |").replace("R30 parts already present", "R31 parts already present")
t = t.replace("# all rays see the R29 scene only", "# all rays see the R29b scene only")
t = t.replace('"""Joints found in the R29 scene', '"""Joints found in the R29b scene')
if "R30 |" in t:
    raise SystemExit("R30 left over")
path.write_text(t, encoding="utf8", newline="\n")
print("patched", len(t))
