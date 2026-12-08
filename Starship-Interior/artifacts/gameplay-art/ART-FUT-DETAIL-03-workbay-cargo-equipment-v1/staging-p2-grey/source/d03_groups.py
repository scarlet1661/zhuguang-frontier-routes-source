# ART-FUT-DETAIL-03 (Claude): per-group constants shared by the build, survey and review render scripts (no Blender import).
#   TAG     batch tag of the contract group
#   PAD     context region around the group's union box: (minus, plus) per axis in UE cm (the side towards the walkway is larger)
#   VIEWS   review cameras: name -> (eye, target, horizontal fov, resolution); contract camera names are filled in from the contract
#   RIG     review light rig (area lights: name, position, target, size, watts, colour), one per area
GROUPS = {
    "P1_port_service_cabinet": {"TAG": "P1", "PAD": ([160, 60, 10], [160, 330, 80])},
    "P2_starboard_service_cabinet": {"TAG": "P2", "PAD": ([160, 330, 10], [160, 60, 80])},
    "P3_rear_diagnostic_and_tool_mounts": {"TAG": "P3", "PAD": ([20, 60, 10], [300, 60, 80])},
    "P4_cargo_cold_unit_and_upper_pipe_fittings": {"TAG": "P4", "PAD": ([60, 30, 10], [60, 30, 40])}}
TAG_TO_GROUP = {v["TAG"]: k for k, v in GROUPS.items()}
WORKBAY_RIG = (("L_aisle_ceiling", (-860, -110, 245), (-865, -205, 100), (2.4, 0.8), 160.0, (1.0, 0.97, 0.92)), ("L_aisle_fill", (-760, 40, 175), (-865, -204, 110), (1.0, 0.6), 45.0, (0.85, 0.92, 1.0)),
               ("L_rear_rim", (-990, -120, 210), (-865, -205, 110), (1.0, 0.4), 30.0, (0.9, 0.95, 1.0)))
def mirror_rig(rig): return tuple((n, (p[0], -p[1], p[2]), (t[0], -t[1], t[2]), s, w, c) for n, p, t, s, w, c in rig)
REAR_RIG = (("L_rear_ceiling", (-880, 0, 245), (-955, 0, 120), (1.2, 2.4), 150.0, (1.0, 0.97, 0.92)), ("L_rear_fill", (-780, 60, 175), (-955, 0, 120), (1.0, 0.6), 45.0, (0.85, 0.92, 1.0)),
            ("L_rear_side", (-880, -150, 200), (-955, 0, 120), (0.8, 0.4), 25.0, (0.9, 0.95, 1.0)))
CARGO_RIG = (("L_cargo_ceiling", (-480, -150, 255), (-480, -295, 150), (2.4, 0.8), 160.0, (1.0, 0.97, 0.92)), ("L_cargo_fill", (-480, 20, 175), (-480, -295, 150), (1.0, 0.6), 45.0, (0.85, 0.92, 1.0)),
             ("L_cargo_rim", (-380, -250, 230), (-490, -295, 150), (0.8, 0.4), 25.0, (0.9, 0.95, 1.0)))
RIGS = {"P1": WORKBAY_RIG, "P2": mirror_rig(WORKBAY_RIG), "P3": REAR_RIG, "P4": CARGO_RIG}
def mirror_views(views): return {k: ((e[0], -e[1], e[2]), (t[0], -t[1], t[2]), f, r) for k, (e, t, f, r) in views.items()}
P1_VIEWS = {"walk_front_2m": ((-860, -10, 168), (-865, -205, 105), 60, (1600, 900)), "walk_oblique_fwd": ((-720, -60, 168), (-860, -205, 110), 60, (1600, 900)),
            "walk_oblique_aft": ((-935, -40, 168), (-870, -205, 110), 60, (1600, 900)), "walk_far": ((-640, 40, 168), (-865, -205, 110), 60, (1600, 900)),
            "canister_close": ((-800, -150, 135), (-840, -204, 115), 45, (1280, 720)), "top_close": ((-860, -150, 200), (-865, -205, 150), 50, (1280, 720)),
            "plinth_close": ((-790, -130, 40), (-820, -210, 10), 50, (1280, 720)), "rail_close": ((-770, -120, 120), (-805, -204, 110), 45, (1280, 720))}
VIEWS = {"P1": (("service_aisle", "service_rear"), P1_VIEWS),
         "P2": ((), {**mirror_views(P1_VIEWS), "service_aisle_mirror": ((-760, 0, 168), (-865, 204, 120), 76, (1600, 900))}),
         "P3": (("service_rear",), {"walk_rear_2m": ((-760, 0, 168), (-955, 0, 120), 60, (1600, 900)), "walk_rear_left": ((-820, 60, 160), (-950, -50, 120), 60, (1600, 900)),
                                    "walk_rear_right": ((-820, -60, 160), (-950, 50, 120), 60, (1600, 900)), "drawer_close": ((-880, -30, 140), (-947, -43, 120), 45, (1280, 720)),
                                    "toolboard_close": ((-860, -60, 150), (-956, -135, 115), 50, (1280, 720))}),
         "P4": (("cargo_cold_unit",), {"walk_cold_oblique": ((-380, -150, 168), (-480, -300, 140), 60, (1600, 900)), "grille_close": ((-450, -220, 150), (-480, -292, 140), 50, (1280, 720)),
                                       "connector_close": ((-470, -230, 215), (-484, -294, 207), 45, (1280, 720)), "clamps_port": ((-500, -150, 200), (-568, -290, 243), 55, (1280, 720)),
                                       "clamps_starboard": ((-500, 150, 200), (-568, 290, 243), 55, (1280, 720)), "walk_cargo_far": ((-300, 0, 168), (-480, -250, 180), 70, (1600, 900))})}
