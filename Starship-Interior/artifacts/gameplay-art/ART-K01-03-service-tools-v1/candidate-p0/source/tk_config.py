# ART-K01-03 service tools (Claude, MAIN595): constants shared by the build, bake, check and render scripts (no Blender import).
# Contract: Starship-Unreal-Lab/Docs/ArtContracts/ART-K01-03-service-tools-main595.json.
#   main    four wall tools, three parts each: shaft (20-gon tube R 1.8, z 90..140), open head (20-gon tube R 1.4 along a fork path of 20
#           source rings), end ring (torus, 32 x 10-gon). The four tools are translated copies; shafts / heads keep the ship origin, rings their own.
#   backup  the handwheel (rim torus + two spokes): UV0 and private material only, geometry untouched (raw FBX edit, not built here).
# Every new section is drawn INSIDE the source section of the same station (points given in the section's own frame), so material is only
# removed: the in-plane extremes of each section stay on source vertices (tool outline, jaw opening and ring hole as before).
CONTRACT = "ART-K01-03-service-tools-main595.json"
TAGS = {"main": "MAIN", "backup": "BACKUP"}
TOOLS = [("part_01676", "part_01677", "part_01678"), ("part_01679", "part_01680", "part_01681"), ("part_01682", "part_01683", "part_01684"), ("part_01685", "part_01686", "part_01687")]   # shaft, head, ring
ROLE = {}
for s, h, r in TOOLS: ROLE.update({s: "ToolShaft", h: "ToolHead", r: "ToolRing"})
ROLE.update({"part_01720": "WheelRim", "part_01721": "WheelSpoke", "part_01722": "WheelSpoke"})
PAD = ([60, 330, 60], [340, 330, 80])                       # context region around the tools (minus, plus) in UE cm: rear wall, both cabinets, aisle
ATLAS = 1024; TEXNAME = "T_K0103_Tools"; PREFIX = "SM_K0103"; GAP = 8; AO_FLOOR = 0.3
MI = {"main": "MI_K0103_ToolSteel", "backup": "MI_K0103_Handwheel"}   # private instances; the FBX slots keep the original slot names
# zone: id, sRGB base colour, roughness, metallic. Original tool slot mat_0026: (0.486, 0.537, 0.537), 0.61, 0.8.
#   Attempt 1 used polished (0.640, 0.665, 0.665) 0.30 / 0.90, satin (0.455, 0.500, 0.500) 0.58 / 0.80, dark (0.215, 0.235, 0.240) 0.70 / 0.70: the mirror-like
#   flats picked up the dark side of the room and the shaded heads came out darker than the originals. Attempt 2 (delivered) keeps the geometry and makes the
#   flats lighter and less mirror-like, the satin zone exactly the original slot values, the channel a little lighter.
ZONES = {"tool_polished": (0, (0.660, 0.690, 0.690), 0.42, 0.80),   # machined flats, rails and bevels
         "tool_satin": (1, (0.486, 0.537, 0.537), 0.61, 0.80),      # forged round bosses, clip collar, transitions: the original mat_0026 values
         "tool_dark": (2, (0.250, 0.270, 0.275), 0.72, 0.60),       # recessed forged channel of the handle
         "wheel_coat": (3, (0.573, 0.416, 0.224), 0.38, 0.0),       # mat_0012 warm yellow coat on the rim, glossier than the original 0.55
         "wheel_metal": (4, (0.560, 0.595, 0.590), 0.34, 1.0)}      # spokes: bare metal (mat_0003 hue, brighter and smoother)
# ---- shaft: stations (z, kind) and the bar outline. Outline points are (y, x) offsets from the axis for the 20 source directions k
# (k = 0 at +y, towards +x = the aisle side); the back half mirrors the front half.
SHAFT_Z = [(90.0, "round"), (91.9, "round"), (92.9, "bar"), (108.0, "bar"), (109.0, "round"), (117.0, "round"), (118.0, "bar"), (137.1, "bar"), (138.1, "round"), (140.0, "round")]
#   the clips part_00263 / 264 / 266 / 267 cover z 110..116: the source section is kept from z 109 to 117 (1 cm margin either side)
BAR_FRONT = [(1.8, 0.0), (1.5, 0.475), (1.2, 0.95), (0.85, 0.95), (0.7, 0.62), (0.0, 0.62), (-0.7, 0.62), (-0.85, 0.95), (-1.2, 0.95), (-1.5, 0.475), (-1.8, 0.0)]
BAR = BAR_FRONT + [(y, -x) for y, x in BAR_FRONT[-2:0:-1]]   # 20 points
BAR_ZONE = ["tool_polished", "tool_polished", "tool_polished", "tool_dark", "tool_dark", "tool_dark", "tool_dark", "tool_polished", "tool_polished", "tool_polished"]   # columns k -> k + 1, front half; back half the same
SHAFT_KEEP = {0: list(range(20)), 1: list(range(0, 20, 2)), 2: [0, 2, 8, 10, 12, 18]}   # source directions used per LOD
# ---- head: hexagon in the frame of each source ring: b = in-plane direction (source vertex 5), x = thickness direction (source vertex 10)
HEAD_HEX = [(-1.4, 0.0), (-0.85, 0.85), (0.85, 0.85), (1.4, 0.0), (0.85, -0.85), (-0.85, -0.85)]     # (b, x); tips are the source vertices 15 and 5
HEAD_HEX_ZONE = ["tool_satin", "tool_polished", "tool_satin", "tool_satin", "tool_polished", "tool_satin"]
HEAD_DIAMOND = [(-1.4, 0.0), (0.0, 0.85), (1.4, 0.0), (0.0, -0.85)]
# ---- ring: hexagon in (rho, x) around the torus centre line; tips are the source vertices at the radial extremes
RING_HEX = [(0.65, 0.0), (0.3, 0.5), (-0.3, 0.5), (-0.65, 0.0), (-0.3, -0.5), (0.3, -0.5)]
RING_HEX_ZONE = ["tool_satin", "tool_polished", "tool_satin", "tool_satin", "tool_polished", "tool_satin"]
RING_DIAMOND = [(0.65, 0.0), (0.0, 0.5), (-0.65, 0.0), (0.0, -0.5)]
RING_SEG = (32, 16, 8)
WORKBAY_RIG = (("L_aisle_ceiling", (-860, -110, 245), (-865, -205, 100), (2.4, 0.8), 160.0, (1.0, 0.97, 0.92)), ("L_aisle_fill", (-760, 40, 175), (-865, -204, 110), (1.0, 0.6), 45.0, (0.85, 0.92, 1.0)),
               ("L_rear_rim", (-990, -120, 210), (-865, -205, 110), (1.0, 0.4), 30.0, (0.9, 0.95, 1.0)),
               ("L_rear_ceiling", (-880, 0, 245), (-955, 0, 120), (1.2, 2.4), 150.0, (1.0, 0.97, 0.92)), ("L_rear_fill", (-780, 60, 175), (-955, 0, 120), (1.0, 0.6), 45.0, (0.85, 0.92, 1.0)))   # DETAIL-03 workbay rig + its rear-wall key and fill
# installed neighbours shown / checked in their installed state (read only): package dir, build report, texture stem, parts that are NOT installed
INSTALLED = [("ART-FUT-DETAIL-03-workbay-cargo-equipment-v1/staging-p1", "data/build-report.json", "textures/T_D03_WorkbayA_%s.png", ("BaseColor", "ORM"), ()),
             ("ART-FUT-DETAIL-03-workbay-cargo-equipment-v1/staging-p2", "data/build-report.json", "textures/T_D03_WorkbayA_%s.png", ("BaseColor", "ORM"), ("part_00240", "part_00241", "part_00243")),
             ("ART-FUT-DETAIL-03-workbay-cargo-equipment-v1/staging-p3", "data/build-report.json", "textures/T_D03_WorkbayB_%s.png", ("BaseColor", "ORM"), ()),
             ("ART-K01-02-service-pump-v1/candidate-p0", "reports/build-report.json", "textures/T_K0102_Pump_%s.png", ("BC", "ORM"), ("part_01702", "part_01703", "part_01711", "part_01712"))]
