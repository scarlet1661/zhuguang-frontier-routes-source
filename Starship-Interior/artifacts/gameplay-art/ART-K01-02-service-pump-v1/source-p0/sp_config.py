# ART-K01-02 service pump (Claude, MAIN590): constants shared by the build, bake, check and render scripts (no Blender import).
# Contract: Starship-Unreal-Lab/Docs/ArtContracts/ART-K01-02-service-pump-main590.json. Twelve static parts, all solids of revolution:
#   main    part_01693 pump body (axis z), part_01694..01699 six thermal rings, part_01700 upper casing
#   backup  part_01702 / 01711 pipe flanges (axis x), part_01703 / 01712 seals
# Every design is a profile [(w, r)] along the part's own axis (world cm), revolved over the SOURCE rim angles (32 segments, same phase),
# so the outer loop sits on the source vertices and every other vertex is inside the source solid: material is only removed.
CONTRACT = "ART-K01-02-service-pump-main590.json"
TAGS = {"main": "MAIN", "backup": "BACKUP"}
AXIS = {"main": 2, "backup": 0}                             # revolution axis (UE axes)
ROLE = {"part_01693": "PumpBody", "part_01700": "PumpCasing", "part_01702": "Flange", "part_01711": "Flange", "part_01703": "Seal", "part_01712": "Seal"}
ROLE.update({"part_%05d" % k: "ThermalRing" for k in range(1694, 1700)})
PAD = ([160, 60, 10], [340, 330, 80])                       # context region around the twelve parts (minus, plus) in UE cm: cabinet, walls, aisle
ATLAS = 1024; MATNAME = "MI_K0102_Pump"; TEXNAME = "T_K0102_Pump"; PREFIX = "SM_K0102"
U_SCALE = 0.5                                               # strip islands: texels along the circumference per texel along the profile (content is rows)
UNSEEN = 0.25                                               # UV scale of faces that are never seen (inside a neighbour)
GAP = 8                                                     # px between islands (dilation margin 8 px at 1024)
AO_FLOOR = 0.3                                              # stored AO = floor + (1 - floor) * baked AO
NECK_Z = 125.9                                              # pump body: the recessed neck starts here (UE cm)
D03_P1 = "ART-FUT-DETAIL-03-workbay-cargo-equipment-v1/staging-p1"   # installed at MAIN589: its 21 LOD0 parts stand in for their originals as neighbours
# zone: id, sRGB base colour, roughness, metallic. The first five repeat the manifest values of the original slots (colour identity kept).
ZONES = {"casing_paint": (0, (0.345, 0.494, 0.514), 0.66, 0.0),     # mat_0134 upper casing paint
         "body_metal": (1, (0.486, 0.537, 0.537), 0.61, 0.8),       # mat_0026 pump body and flanges
         "ring_coat": (2, (0.322, 0.380, 0.404), 0.70, 0.0),        # mat_0027 thermal rings
         "seal_rubber": (3, (0.094, 0.141, 0.157), 0.78, 0.0),      # mat_0000 seals (same colour, matte)
         "steel_dark": (4, (0.200, 0.215, 0.220), 0.52, 0.7),       # recessed skirt, neck, parting groove, cover riser (DETAIL-03 zone)
         "gasket": (5, (0.050, 0.053, 0.056), 0.88, 0.0)}           # flange joint groove (DETAIL-03 rubber zone)
#   segments per LOD. The body keeps 32 at LOD2: with 16 its surface behind the label text_part_02654 would sit up to 0.35 cm deeper.
SEGMENTS = {"PumpBody": (32, 32, 32),"PumpCasing": (32, 32, 16), "ThermalRing": (32, 16, 16), "Flange": (32, 16, 16), "Seal": (32, 16, 16)}
def profile(role, lod, w0, w1, R, far="last"):
    """Profile from the first end to the last end: points [(w, r)], zones [first cap, bands..., last cap].
    '!' = never seen; '~' = narrow step or groove wall (one flat colour): both take a quarter of their length in the UV strip, so a
    lower LOD that drops the step paints the groove at its real width instead of the width of its walls as well."""
    wm = (w0 + w1) / 2
    if role == "PumpBody":                                  # R 19, z 81.5 .. 132.5: metal cylinder; a recessed dark neck under the casing. The neck starts at z 125.9, above the
        #   source label text_part_02654 ("C-02 / ONLINE", z 122.57 .. 125.43, 6 cm in front of the body): the surface straight behind the label stays the original one
        if lod < 2: return [(w0, R), (NECK_Z, R), (NECK_Z, 17.4), (w1, 17.4)], ["body_metal!", "body_metal", "body_metal", "steel_dark", "body_metal!"]
        return [(w0, R), (w1, R)], ["body_metal!", "body_metal", "body_metal!"]
    if role == "ThermalRing":                               # R 21.5, 2.6 thick: tapered fin (faces fall 0.4 cm towards the rim), 0.5 cm edge chamfers, 0.8 cm rim
        if lod < 2: return ([(w0, 18.4), (w0 + 0.4, 21.0), (w0 + 0.9, R), (w1 - 0.9, R), (w1 - 0.4, 21.0), (w1, 18.4)], ["ring_coat!"] + ["ring_coat"] * 5 + ["ring_coat!"])
        return [(w0, 18.4), (w0, R), (w1, R), (w1, 18.4)], ["ring_coat!"] + ["ring_coat"] * 3 + ["ring_coat!"]
    if role == "PumpCasing":                                # R 23, z 127.5 .. 144.5: recessed dark skirt, parting groove on the pipe axis (z 136), 0.6 cm top chamfer, recessed top cover
        if lod == 2: return [(w0, 16.8), (w0, R), (w1, R), (w1, 14.0)], ["casing_paint!", "steel_dark", "casing_paint", "casing_paint", "casing_paint"]
        pts = [(w0, 16.8), (w0, 22.0), (129.3, 22.0), (129.3, R), (135.4, R), (135.4, 22.4), (136.6, 22.4), (136.6, R), (w1 - 0.6, R), (w1, R - 0.6), (w1, 14.0)]   # 0.6 cm top chamfer: a 1.2 cm one
        #   lifted the rim off the collar bolt ServiceMesh_1586 that grazes it (inherited intersection became a 0.23 cm gap)
        zn = ["casing_paint!", "steel_dark", "steel_dark", "steel_dark~", "casing_paint", "steel_dark~", "steel_dark", "steel_dark~", "casing_paint", "casing_paint", "casing_paint"]
        if lod == 0: pts.append((w1 - 0.5, 14.0)); zn.append("steel_dark")
        return pts, zn + ["casing_paint"]
    if role in ("Flange", "Seal"):                          # axis x; written with the far end (away from the pump) last, mirrored for the parts on the -x side
        if role == "Flange":                                # R 10, 6 thick: joint groove in the middle, 0.6 cm chamfer on the far rim only. The bolt face (pump side) keeps its
            pts, zn = [(w0, R), (w1, R)], ["body_metal"] * 3   # whole plane and sharp rim: a chamfer there lifted the rim off the collar ServiceMesh_1581 it grazes
            if lod < 2: pts = [(w0, R), (wm - 0.3, R), (wm - 0.3, 9.5), (wm + 0.3, 9.5), (wm + 0.3, R), (w1 - 0.6, R), (w1, 9.4)]; zn = ["body_metal", "body_metal", "gasket~", "gasket", "gasket~", "body_metal", "body_metal", "body_metal"]
        else:                                               # R 7.5, 3.5 thick: 0.5 cm chamfer on the far rim only (the near end sits inside the flange; a chamfer there
            pts, zn = [(w0, R), (w1, R)], ["seal_rubber"] * 3   # opened a 0.01 cm gap to the canister ServiceMesh_1594)
            if lod < 2: pts = [(w0, R), (w1 - 0.5, R), (w1, 7.0)]; zn = ["seal_rubber"] * 4
        if far == "first": pts = [(w0 + w1 - w, r) for w, r in reversed(pts)]; zn = zn[::-1]
        return pts, zn
    raise KeyError(role)
FAR = {"part_01702": "last", "part_01703": "last", "part_01711": "first", "part_01712": "first"}   # which end of the x axis points away from the pump
WORKBAY_RIG = (("L_aisle_ceiling", (-860, -110, 245), (-865, -205, 100), (2.4, 0.8), 160.0, (1.0, 0.97, 0.92)), ("L_aisle_fill", (-760, 40, 175), (-865, -204, 110), (1.0, 0.6), 45.0, (0.85, 0.92, 1.0)),
               ("L_rear_rim", (-990, -120, 210), (-865, -205, 110), (1.0, 0.4), 30.0, (0.9, 0.95, 1.0)))   # the DETAIL-03 P1 review rig, unchanged
