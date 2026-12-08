# ART-FUT-NAV-01 r2 (Claude): fixture-states-r2.json for MAIN-174 items 3 and 4 - no model is changed.
#   3  Berth07Marker today: ONE slot (MI_AGP006_Berth07Green, emissive) on all 72 triangles - the two boards (24 tris, solid, carry the
#      text sockets) and the four guide bars (48 tris, decoration). The guide bars therefore cannot be driven alone; three candidates
#      to make them separable, with what each changes, for engineering to choose BEFORE anything is re-exported.
#   4  approach guidance, occupancy and docking permission kept apart; values / numbers / durations are runtime data, never baked.
# Usage: python nav_fixtures_r2.py <006A-r4 manifest.json> <out json>
import sys, json, hashlib
MAN, OUTJ = sys.argv[1:3]
m = json.load(open(MAN, encoding="utf-8")); p = next(x for x in m["parts"] if x["id"] == "SM_AGP006_Haven_Berth07Marker")
el = {e["id"]: e for e in p["elements"]}
cur = {"piece": p["id"], "fbx": p["fbxFile"], "fbxSha256": p["fbxSha256"], "materialSlots": p["materialSlots"], "triangles": p["lods"][0]["triangleCount"],
       "elements": {k: {"role": v["collisionRole"], "boundsSiteM": v["boundsSiteM"], "triangles": 12 if k.startswith("board") else 24} for k, v in el.items()},
       "material": m["materials"]["MI_AGP006_Berth07Green"], "consequence": "boards and guide bars share one emissive slot: any state change of the bars also changes the board face behind the runtime text"}
OPT = [
 {"id": "A", "name": "split piece", "zh": "分件", "what": "SM_AGP006_Haven_Berth07Board (2 boards + both text sockets, solid) and SM_AGP006_Haven_Berth07Guides (4 bars, decoration), same pivot (0,0,0)",
  "changes": ["one more FBX / OBJ / manifest part", "sockets move with the board piece (node names kept, read-back again)", "collision proposals unchanged (only the boards have them)", "two actors to place / cull; guides can get their own LOD / culling distance"],
  "engineering": "bind the guides actor material alone"},
 {"id": "B", "name": "second material slot", "zh": "独立材质槽", "what": "same piece, slot 0 MI_AGP006_Berth07Board (board face) + slot 1 MI_AGP006_Berth07Guide (bars)",
  "changes": ["re-export Berth07Marker FBX: identical vertices / indices, only per-face material index and the slot list change", "manifest materialSlots 1 -> 2", "sockets, collision proposals, OBJ geometry unchanged"],
  "engineering": "dynamic material instance on slot 1 of the same component", "recommended": True},
 {"id": "C", "name": "mask in one slot", "zh": "遮罩", "what": "keep one slot; add a vertex-colour (or UV1) mask = 1 on the bars, 0 on the boards; the material applies state emission only where mask = 1",
  "changes": ["re-export FBX with a colour layer", "material graph needs a mask input (engineering)", "any other mesh using the slot must carry the mask too"],
  "engineering": "one material, one scalar parameter, mask-driven"}]
SEM = {"approachGuidance": {"zh": "进近指示", "meaning": "the player's ship is in the local approach stage toward THIS berth (implemented: MAIN-171 approach readouts)", "fixture": "guide bars", "states": {"off": 0.0, "approachActive": "steady 1.0"},
                            "proposalOnly": "sequenced flow toward the mouth - not to be built until engineering allows animated emission"},
       "occupancy": {"zh": "占用", "meaning": "a ship is docked in this berth (implemented docked state)", "fixture": "runtime text on the board (number / state words), NOT the guide bars", "states": "drawn by the runtime"},
       "dockingPermission": {"zh": "停靠许可", "meaning": "not a separate implemented state - docking is the C flow, and the readouts are not a clearance", "fixture": "none", "rule": "no 'cleared to dock' light or colour until such a state exists"},
       "runtimeOnly": ["berth number", "state words", "distances / times / counts", "any countdown"]}
PAD = {"fixture": "SM_AGP005(B)_PadMarkings MI_AGP005(B)_LampAmber (installed)", "states": {"off": 0.0, "descentActive": "steady 1.0", "docked": 0.0}, "proposalOnly": "blink on hold - the ship interlock is shown in the HUD, the pad does not know it",
       "note": "r1 also drove 'standby' and 'hold' on station / pad lamps; r2 drops both - station hardware only shows what the station knows"}
json.dump({"batch": "ART-FUT-NAV-01 concept r2", "status": "concept - NOT for install, no model changed", "berth07Current": cur, "berth07SplitOptions": OPT, "semantics": SEM, "padEdgeLamps": PAD,
           "engineeringToFreeze": ["choose A / B / C (or none)", "state source for approachGuidance per berth", "brightness budget of guides vs board face (board face may need far less emission for text contrast)", "whether animated emission is allowed at all"]},
          open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("NAV_FIXTURES_R2_OK", cur["triangles"], [o["id"] for o in OPT])
