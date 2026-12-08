# ART-FUT-SHIP-ROLES-01 (Claude, concept): data/ship-roles.json - the role spec (ship_roles_spec) plus the measured extents of every
# proportion model and comparison hull, the readability summary and the albatross sweep clearances. Run after the two board scripts.
# Usage: python ship_roles_data.py <batch dir> <game root> <font ttf>
import sys; sys.dont_write_bytecode = True
import os, json
import ship_roles_common as C
import ship_roles_models as M
import ship_roles_spec as SP
batch, root, FONT, P = C.setup()
def ext(T):
    lo, hi = M.bounds(T); e = hi - lo
    return {"lengthM": round(float(e[1]), 2), "widthM": round(float(e[0]), 2), "heightM": round(float(e[2]), 2), "boundsMin": [round(float(v), 3) for v in lo], "boundsMax": [round(float(v), 3) for v in hi], "triangles": int(len(T))}
models = {"SHRIKE": ext(M.soup(M.shrike())[0]), "ALBATROSS_stowed": ext(M.soup(M.albatross("stowed"))[0]), "ALBATROSS_deployed": ext(M.soup(M.albatross("deployed"))[0]),
          "STORK": ext(M.soup(M.stork())[0]), "EGRET": ext(M.soup(M.egret())[0])}
ref = {s["key"]: dict(ext(s["tris"]), source=s["src"], dims=s["dims"]) for s in C.ships(P) if s["existing"]}
RD = json.load(open(os.path.join(P["out"], "data", "readability.json"), encoding="utf-8"))
RB = json.load(open(os.path.join(P["out"], "data", "role-boards-info.json"), encoding="utf-8"))
out = {"schema": "claude-ship-roles/1", "deliveryId": "ART-FUT-SHIP-ROLES-01-concept", "conceptOnly": True, "installable": False, "unrealVerified": False,
       "basis": SP.ART_REQUESTS, "frame": "Blender metres: x starboard, y forward (nose +y), z up",
       "note": "all sizes of the reserve ships are proportion assumptions; nothing (length, cargo U, speed, price, crew) is frozen",
       "ships": SP.SHIPS, "proportionModels": models, "comparisonHulls": ref,
       "albatrossArray": {"deployedPolygonStarboard": M.ARRAY_DEPLOYED, "hinge": M.ARRAY_HINGE, "z": M.ARRAY_Z, "stowAngleDeg": RB["ALBATROSS"]["stowAngleDeg"],
                          "sweepClearanceTopViewM": RB["ALBATROSS"]["sweepClearanceTopViewM"], "note": "proportion-model numbers, not mechanism data"},
       "readability": {"allPass": RD["allPass"], "failed": [dict(r) for r in RD["nearest"] if not r["pass"]] + [c for c in RD["checks"] if not c["pass"]],
                       "explicitChecks": [{"id": c["id"], "view": c["view"], "pass": c["pass"]} for c in RD["checks"]], "file": "data/readability.json"},
       "notInThisPackage": SP.NOT_IN_THIS_PACKAGE}
json.dump(out, open(os.path.join(P["out"], "data", "ship-roles.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("SHIP_ROLES_DATA_OK", {k: (v["lengthM"], v["widthM"], v["heightM"]) for k, v in models.items()}, "failed:", len(out["readability"]["failed"]))
