# ART-FUT-KIT-01 (Claude): the K-01 procedural components (Godot builders in Starship-Interior/src) that a future industrial kit can
# re-build instead of re-designing - surveyed read-only (file:line, size literals, material keys, what else the same code couples to).
# Spot-checked against the source: workbay_art.gd pipe :27 / flange :81 / pump :179 / cold_unit :207, cabin_art.gd bunk :483-487,
# station_dock_detail.gd plate :33 / cargo_shutter :47 / shore_services :74 / pressure_door :114, assets/pbr/LICENSE.txt.
# coupling: "visual" = the builder only makes meshes; anything else means the same code also makes collision / interaction / animation /
# labels, so the shape can be re-used but the node cannot be lifted out of the K-01 scene.
# Usage: python kit_components_k01.py <out json>
import sys, json
R = [
 # kit category, component, source, builds, size (m, literals in code), materials, coupling
 ("rail", "ship.rail", "ship.gd:208", "2-bar guard rail, post every ~1.6 m", "top bar .065 @ h1.05, mid .045 @ .57, posts .07 x 1.07", "trim", "collision"),
 ("rail", "hangar_services.rail", "hangar_services.gd:16", "single square bar between two points", ".065 sq", "station_steel", "collision"),
 ("rail", "FoldingGuards / SideRailHinge", "ship_freight.gd:34-38", "hinged lift-platform side rail", "top 1.62 x .055 @ h1.0, posts .055 x 1.0", "trim", "collision + fold animation"),
 ("rail", "stair parallelogram hand rail (RailLink / RailPin / grip)", "ship_boarding.gd:41-50", "hand rail that stays parallel while the stair folds", "links .055 x .8, pin .085, grip .055 x .68", "trim, dark", "collision + animation"),
 ("rail", "LandingRailHinge (back rail)", "ship_boarding.gd:64-66", "landing guard rail", "bar 1.42 @ .85, posts .055 x .85", "trim", "collision + fold"),
 ("rail", "cockpit padded grab rail", "cabin_art.gd:281", "bent tube handle", "r .035, ~.65 tall", "cabin_accent", "visual"),
 ("rail", "habitat grab / strain / shelf / towel / tray rails", "cabin_art.gd:500,521-522,582,715", "thin tube rails", "r .012-.018", "cabin_edge", "visual"),
 ("rail", "AGP005 Fence (perimeter rail + kerb)", "SurfacePorts162 SM_AGP005_Fence / SM_AGP005B_Fence", "kerb + galvanised posts + yellow top rail around the pad", "140 x 120 m loop, 1.99 m high", "MI_AGP005_SteelGalv / RailYellow / Concrete", "NoCollision render mesh (port UBoxes are engineering's)"),
 ("hatch/cover", "hull_surface.hatch", "hull_surface.gd:333", "exterior access hatch: rubber seat, raised cover, paired recessed handles, hinge blocks", "param (UV rect); pad .055; handle .09 x .16", "rubber, gasket, steel, edge + coat", "visual (batched into HullArmor per material)"),
 ("hatch/cover", "hull_surface.cooling_cover", "hull_surface.gd:463", "hatch with 9 louvre slats", "param; slat heights .105-.146", "blue_dark, rubber, edge", "visual (batched)"),
 ("hatch/cover", "hull_surface.plate", "hull_surface.gd:202", "replaceable armour plate: gasket seat, bevel rim, 4 bolts", "h .075; gap .025; bolt inset .105", "gasket, edge + coat", "visual (batched)"),
 ("hatch/cover", "hull_surface.bolt", "hull_surface.gd:188", "hex bolt head with slot", "r .025; slot .028 x .008", "steel, gasket", "visual"),
 ("hatch/cover", "console_service_cover", "cabin_art.gd:276-279", "cabinet cover: seal frame, panel, D-handle", ".66 x .94 / .59 x .87; handle r .012", "cabin_seal, cabin_panel, cabin_edge", "visual (collision boxes separate)"),
 ("hatch/cover", "wall_panel", "cabin_art.gd:112", "wall access panel with two edge tabs", "1.65 x 1.42 x .075; insert 1.56 x 1.32", "cabin_seal, cabin_ivory, cabin_edge", "visual"),
 ("hatch/cover", "fasteners()", "cabin_art.gd:525", "4 captive screws scaled to a panel", "r .012, h .008", "cabin_edge", "visual"),
 ("hatch/cover", "floor service plate + studs", "kestrel_art.gd:449-452", "floor plate + 4 studs", ".78 x .008 x .48; studs r .016", "navy, trim", "visual"),
 ("hatch/cover", "raceway access cover", "workbay_art.gd:103-105", "2-layer cover", ".27 x 1.42 / .20 x 1.31", "cabin_seal, cabin_panel", "visual"),
 ("hatch/cover", "diagnostic backplane covers", "workbay_art.gd:156-163", "inset covers + captive screws", "board .75 x 1.5; covers .56 x .28", "cabin_seal, panel, ivory, edge", "labels"),
 ("hatch/cover", "PressureLeafSkin", "airlock_art.gd:79-91", "door-leaf skin: panel, kick plate, manual-release recess, witness / caution lines", "panel .9 x 2.09; kick .9 x .45; recess .11 x .12", "blue, edge, gasket, steel, mark, caution", "rides on the animated ship door leaf"),
 ("hatch/cover", "station pressure_door", "station_dock_detail.gd:114", "closed double leaf: frame, gasket, pulls, 3 compression catches per leaf", "frame 3.2 x 3.0 x .18; leaf 1.3 x 2.56; catch r .075", "station_steel, rubber, enamel, dark, mark", "visual + label, no animation"),
 ("hatch/cover", "cargo_shutter", "station_dock_detail.gd:47", "5-slat roller shutter, frame, threshold, rubber fenders", "6.8 x 4.8; slat 5.8 x .66; fender .68 x 1.55", "station_dark, enamel, steel, rubber, mark", "labels"),
 ("hatch/cover", "belly gear-bay doors", "berth_art.gd:17-21", "recess, frame, split doors", "frame 1.12 x 1.72 x .10; door .50 x 1.60 x .055", "cabin_edge, recess, navy", "slide animation"),
 ("pipe/conduit", "workbay.pipe", "workbay_art.gd:27", "swept tube with rounded elbows (6-step bend), 20 sides, twist-free frame - the most reusable pipe builder", "default r .035", "coolant_pipe", "visual"),
 ("pipe/conduit", "workbay.collar", "workbay_art.gd:75", "axis-aligned collar / sleeve", "param", "service_metal", "visual"),
 ("pipe/conduit", "workbay.flange", "workbay_art.gd:81", "flange: collar, gasket ring, 6 bolts", ".06 / .035 thick; bolt r .012", "service_metal, cabin_seal, cabin_edge", "visual"),
 ("pipe/conduit", "freight supply / return raceway", "workbay_art.gd:100-111", "twin pipes, clamps, brackets, flange, risers", "r .035; clamps r .049; risers r .055", "coolant_pipe, cabin_seal, cabin_edge", "visual"),
 ("pipe/conduit", "Detail.tube / cabin_art.tube", "kestrel_art.gd:111", "12-sided polyline tube, no elbows", "param", "any", "visual"),
 ("pipe/conduit", "station_art.pipe / beam", "station_art.gd:32 / :28", "straight 12-sided pipe / square beam", "param", "port_metal", "visual"),
 ("pipe/conduit", "Pipe_n01673_port / _stbd (+ clamps)", "Unity ArtSource/Corridor/CorridorSample.blend (README)", "corridor pipes, flange pair, ochre safety band", "Ø100 mm / Ø70 mm", "FrameMetal, Ochre", "visual (installed K-01 parts)"),
 ("pipe/conduit", "shore_services", "station_dock_detail.gd:74", "shore power / coolant panel: capped couplings, coiled cable, hanging hose", "5.8 x 3.8; coupling r .21; cable r .047; hose r .045", "station_dark, steel, rubber, hose", "labels"),
 ("pipe/conduit", "pump() C-02 coolant pump", "workbay_art.gd:179", "casing with bands, piping + flanges, isolation hand wheel", "collar r .19 x .51; flange r .10; wheel .095 / .12", "cabin_slate, edge, service_metal, panel, coolant_pipe, accent", "hidden collision + valve rotation + label (gameplay)"),
 ("cargo lock", "CaptiveLatch (LatchBody + LatchLever)", "cargo_bay_art.gd:63-67", "berth latch body + rotating lever", "body .14 x ~.12 x .09; lever .10 x .018 x .035", "paint 47575e, mark b69a65", "body collision; lever animated by the cargo manifest (gameplay)"),
 ("cargo lock", "SupportBed / GuideRail / WearStrip / BackStop / AlignmentMark", "cargo_bay_art.gd:57-69", "cargo receiver hardware", "bed 1.18 x .066 x .10; rail 1.30 x .10 x .045; stop .055 x .88", "steel, rubber, paint, mark", "collision on solid pieces"),
 ("cargo lock", "deck tie-down rails + anchor studs", "workbay_art.gd:95-99", "2 rails per side, 11 studs each", "rail .11 x 4.48 x .055; stud r .027", "service_metal, cabin_seal", "visual (deck collision separate)"),
 ("cargo lock", "pallet + case + webbing straps (populate)", "cargo_payload.gd:20-42", "pallet with 3 runners, rounded case, edge bands, grips, straps when secured", "pallet 1.18 x .045 x 1.08; strap .035", "cabin_edge, seal, accent, ivory, slate, panel, cargo_webbing", "collision via apply_profile (gameplay)"),
 ("cargo lock", "seat_restraint", "cabin_art.gd:643", "flat woven strap swept along a path", ".045 x .006 section", "cargo_webbing", "visual"),
 ("hazard stripe", "floor warning chevrons", "kestrel_art.gd:453-456", "6 diagonal stripes", ".09 x .006 x .2, yaw -.45", "ochre 9b6235", "visual"),
 ("hazard stripe", "hull caution bands", "hull_surface.gd:529,585,728", "caution bands on sides and stern", "UV param", "caution bf8745", "visual"),
 ("hazard stripe", "stair tread nosing", "ship_boarding.gd:39", "nosing strip", "1.12 x .008 x .035", "ochre", "collision + animation (stair)"),
 ("hazard stripe", "AisleLine / ServiceBoundary", "cargo_bay_art.gd:24-33", "flush floor lines (+ KEEP CLEAR text)", ".025 x .004 x 4.65", "mark", "label"),
 ("hazard stripe", "AGP005 PadMarkings / CargoGuide / WalkGuide", "SurfacePorts162", "floor paint lanes over concrete (yellow / black / teal / white), paint-mask wear", "pad 137 x 117 m; cargo lane 3.2 x 24 m; walk lane 1.2 x 8.8 m", "MI_AGP005_Paint* + T_AGP005_PaintMask", "NoCollision render mesh"),
 ("hazard stripe", "006 MI_AGP006_HazardAmber", "ART-GP-006A-haven-r4 (staged)", "amber hazard bands on berth doors / frames", "parameter material", "baseColor linear in manifest", "render only (not installed)"),
 ("sign face", "station_dock_detail.plate", "station_dock_detail.gd:33", "chamfered octagon plate set into a wall - a good blank mount", "param, cut .16", "any", "visual"),
 ("sign face", "CapacityPlate + CapacityCell", "cargo_bay_art.gd:70-78", "bay plate with status cells", "1.10 x .33 x .035; cell .08 x .018", "paint; empty 344449 / filled 97b9ac / moving cf9f5c", "collision + label + state colours (gameplay)"),
 ("sign face", "CargoOverview plate", "cargo_bay_art.gd:35-37", "wall plate for read-only status", ".045 x .52 x 1.35", "paint", "collision + label"),
 ("sign face", "rack label panel", "upgrade_art.gd:55-56", "side panel + label", ".18 x .84", "cabin_seal", "label"),
 ("sign face", "FreightArt132 SIGN_* plates", "SourceData/FreightArt132/signage", "21 cabin signs: petrol plate, ink, fasteners; 1 mm off the mount face", "e.g. header 86 x 16 cm, cartridge 12 x 8 cm", "MI_Sign_PlatePetrol / PlateDeep / Ink* / Fastener", "render only, words modelled per location"),
 ("sign face", "CargoLabels163 P2 / P3 faces", "SourceData/CargoLabels163/contract.json", "runtime label face layout: colour band, icon cell, text-safe area", "P2 26 x 9 cm, P3 30 x 20 cm", "shared atlas material (pending)", "runtime text; quads pending"),
 ("sign face", "SM_AGP005 ServiceDesk nameplate / screen sockets", "SurfacePorts162", "blank nameplate + screen with sockets, runtime text", "desk .7 x .8 x 1.91 m", "MI_AGP005_Nameplate / DeskScreen", "sockets Nameplate / Screen (runtime)"),
 ("sign face", "Berth07 blank board + sockets", "ART-GP-006A-haven-r4 (staged)", "18 x 2.8 m blank board, FBX socket = text facing", "18 x 2.8 m", "MI_AGP006_Berth07Green", "socket (runtime text), not installed"),
 ("furniture", "form / slab / outline", "cabin_art.gd:60 / :97 / :38", "lofted rounded-rectangle profile solids, rounded panels - the core furniture builders", "param", "any", "visual"),
 ("furniture", "soft_box", "interior_art.gd:6", "rounded-box mesh generator", "radius <= .012 (fabric <= .13)", "-", "mesh only"),
 ("furniture", "captain's bunk + bedding + under-bunk drawers", "cabin_art.gd:482-500; kestrel_art.gd:412", "bed base, mattress, folded blanket, pillow, drawers, wall pads, reading shelf", "mattress 1.12 x 2.3 x .21; drawer .38 x 1.02", "cabin_slate, fabric, blanket, cushion, stitch, pad", "collision (cabin_art.gd:483-484)"),
 ("furniture", "curtain", "cabin_art.gd:531", "track, folded sheet, rings, pull tab", "track r .024; sheet 1.68 x .48", "cabin_curtain, edge, accent", "visual"),
 ("furniture", "pilot seat", "cabin_art.gd:230-250", "bucket seat on suspension pedestal", "pedestal r .27; seat .68 x .66; back to h 1.82", "cabin_edge, seal, slate, pad, insert", "hidden collision + [E] seat interaction"),
 ("furniture", "galley + basin + kettle / cups / tiles", "cabin_art.gd:552,585,577-581,712; interior_art.gd:128", "cabinet, counter, upper cabinet, sink, small props", "base 1.15 x 1.0 x 1.65; rim .64 x .46", "cabin_slate, top, seal, ivory, edge, ceramic", "collision + label"),
 ("furniture", "desk + AIR & WATER cabinet", "cabin_art.gd:610", "desk top on tube legs, holdall, notepad, cabinet", "top 1.1 x 1.4 x .095; cabinet 1.8 x .8", "cabin_top, edge, fabric, accent, insert, ivory", "collision + screen + label"),
 ("furniture", "screen() instrument mount", "cabin_art.gd:119", "frame, seal, glare hood, grips, screws, live display face", "param (helm 1.3 x .65)", "cabin_edge, seal, insert, slate", "live display (gameplay)"),
 ("furniture", "task_terminal", "cabin_art.gd:730", "wall terminal: body, seal, screen, bezels", ".55 x .37 x .10", "cabin_slate, seal, screen, edge", "interaction + labels (gameplay)"),
 ("furniture", "cockpit side cabinets + worktop", "cabin_art.gd:272,704", "cabinet run with worktop", ".55 x 2.2 x 1.07; top .36 x 1.88", "cabin_slate, cabin_insert", "collision"),
 ("equipment", "cold_unit THERMAL / 02", "workbay_art.gd:207", "cold-chain wall unit: housing, grille, 2 pipes + collars", "1.45 x .78 x .13", "cabin_seal, ivory, coolant_pipe, edge", "label; state light mission_props.gd:84"),
 ("equipment", "service cartridges FILTER / POWER A-B + cabinets", "workbay_art.gd:130-154", "removable cartridge collars, cradles, covers", "collar r .145 x .72", "cabin_slate, seal, ivory, edge, service_metal, accent", "collision + labels (maintenance gameplay)"),
 ("equipment", "tool board (spanners / sockets)", "workbay_art.gd:165-172", "retained hand tools on a wall board", "r .014-.018", "service_metal, cabin_insert, accent", "visual"),
 ("equipment", "CargoRack / InsulationCassette / ReliabilityController (upgrades)", "upgrade_art.gd:33 / :62 / :82", "upgrade hardware: rack, vacuum-jacket panels, electronics box", "stanchion .065 x 2.12; cassette .68 x .79; box .76 x .57 x .14", "service_metal, edge, seal, ivory, accent, slate, cyan", "upgrade toggles + labels (gameplay)"),
 ("equipment", "landing gear legs", "berth_art.gd:26-37", "oleo strut, drag brace, ankle collar, contact shoe", "oleo .14; collar r .12; shoe .78 x 1.04 x .13", "service_metal, edge, accent, slate, seal", "fold animation"),
 ("equipment", "AirlockCollar (fit)", "airlock_art.gd:28", "painted pressure-door surround, compression strips, keepers", "outer 2.5 x 2.85", "blue_dark, edge", "visual (frame collision elsewhere)"),
 ("equipment", "BridgeLandingShoe", "airlock_art.gd:93", "gasketed landing pad with drain channels", ".94 x 1.76", "gasket, edge, rubber", "visual"),
 ("equipment", "boarding stairs (two folding flights)", "ship_boarding.gd:22", "treads, stringers, hinge cheeks, rams, heel pads, landing", "tread 1.20 x .035 x .235", "floor, ochre, dark, trim", "collision + deploy animation (protected)"),
 ("equipment", "CargoLift (platform, masts, ram / reach stages, track)", "ship_freight.gd:28", "folding cargo lift", "deck 1.64 x .02 x 1.9", "floor, ochre, trim, dark", "collision + animation (protected)"),
 ("equipment", "CargoRover", "cargo_rover.gd:25", "side-loader: chassis, 4 steerable wheels, amber lamps, 3-stage reaches, 5-stage forks", "half extents .75 x .69; wheel r .085", "cabin_slate, accent, seal, service_metal, edge, amber", "collision + animation (gameplay)"),
 ("equipment", "engine nacelle", "kestrel_art.gd:349", "lathed nacelle, cowl plates, intake, nozzle bell, collars, ribs", "barrel r <= 1.04; bell r .48 / .82", "drive_paint, chalk, orange, drive_steel, alloy", "hull collision role + exhaust FX"),
 ("equipment", "maneuver_bank (RCS)", "hull_surface.gd:385", "painted socket with 3 nozzles", ".78 x 1.2; nozzle r .17 / .125 / .075", "blue, blue_dark, steel, edge, gasket", "visual (batched)"),
 ("equipment", "radiator cassette", "hull_surface.gd:346", "shoulder heat-exchanger cassette, 6 sloped blades", "param", "transition, blue_dark, rubber, edge, steel", "visual (batched)"),
 ("equipment", "apron light mast / dock task light / hangar light bars", "station_art.gd:139-146; station_dock_detail.gd:109; station_hangar.gd:59-62", "light fixtures with hoods", "head .9 x .18 x .46; hood 2.5 x .18 x 1.11", "port_dark, metal, warm", "spot lights"),
 ("light fixture", "Detail.ceiling tray", "kestrel_art.gd:436", "octagonal ceiling tray, 2 diffusers, down light", "tray 1.6 x 2.0 x .045", "seal, warm_light / cyan", "light node"),
 ("light fixture", "service task light", "workbay_art.gd:152-154", "housing + diffuser", ".14 x 1.15", "cabin_seal, warm_light", "omni light"),
 ("structure", "station_art shell / rib / cladding / pressure_ring / tower / arc / deck", "station_art.gd:37-243", "generic station structure builders", "param", "port_*", "visual"),
 ("structure", "ContinuousPressureLiner", "pressure_liner.gd:7", "interior lining shell", "x +-3.32, top 2.98", "coating 47575e", "visual (K-01 specific)"),
]
KIT = {"rail": "护栏", "hatch/cover": "检修盖", "pipe/conduit": "管线接头", "cargo lock": "货柜锁扣", "hazard stripe": "警示漆线", "sign face": "标牌空面",
       "furniture": "家具", "equipment": "设备", "light fixture": "灯具", "structure": "结构"}
def layer(s):                                                                             # r2: where the row's numbers come from (kit-index.json "layers")
    if s.startswith(("SourceData", "SurfacePorts162")): return "unreal-binding"
    if s.startswith("ART-GP-006"): return "staged"
    if s.startswith("Unity"): return "export-snapshot"
    return "godot-historical-source"
rows = [{"kitCategory": c, "kitCategoryZh": KIT[c], "component": n, "source": s, "layer": layer(s), "builds": b, "sizeM": d, "materials": m, "coupling": cp,
         "reuse": "re-build the shape / proportions in a new kit piece" if cp.startswith("visual") or cp.startswith("NoCollision") or cp.startswith("render") else
                  "reference only: the same code drives collision / interaction / animation of the live K-01 or port - never lift or move it"} for c, n, s, b, d, m, cp in R]
json.dump({"source": "Starship-Interior/src (Godot procedural K-01 / ports), Unity ArtSource READMEs, SourceData snapshots", "layerNote": "godot-historical-source rows: shape / proportion reference only - their colours, light values and coordinates are NOT the current Unreal binding", "rows": rows}, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("K01_COMPONENTS", len(rows))
