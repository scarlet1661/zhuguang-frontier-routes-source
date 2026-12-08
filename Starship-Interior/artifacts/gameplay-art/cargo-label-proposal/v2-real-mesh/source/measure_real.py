# Cargo-label PROPOSAL v2 (Claude): measure the REAL runtime crate meshes (dump of SourceData/RuntimeCargo/FBX/batch_004.fbx) and
# derive the candidate label frames P2 (aisle faces, case-local +-Y) and P3 (end faces, +-X) for Codex to freeze. Not a label delivery.
# Frame: Unreal cm, case-local as in runtime-cargo-bindings.json (X depth, Y width, Z up from the case floor); UE = imported m*100 + origin.
# Per face: the flat (unbevelled) region of the body and every part standing on it (case-local bbox, how far it stands proud).
# Per label: face origin, normal, u (viewer's right, UE left-handed: u = up x forward) / v (up), yaw for a label mesh authored facing +X,
# size, mount offset, clearances, and the v1 placeholder layout as frozen-to-be zones (colour band, icon cell, blank runtime-text area)
# in label-local cm and as case-local corners. Also: opposite faces match (+Y/-Y, +X/-X), kind-to-kind identity of the bodies.
# Usage: python measure_real.py <cases-dump.json> <out spec json> <out measurement json>
import json, sys, collections
import numpy as np
D = json.load(open(sys.argv[1], encoding="utf-8"))["parts"]; SPEC_OUT, MEAS_OUT = sys.argv[2:4]
OFFSET_MM, TEXT_MM = 1.0, 2.0                                          # label surface / runtime-text plane, off the body face
protos = collections.defaultdict(dict)
for cid, p in D.items():
    _, proto, part = p["sourcePath"].split("/"); V = np.array(p["verts"]) * 100.0 + np.array(p["origin"])
    protos[proto][part] = {"id": cid, "V": V, "P": p["polys"]}
def flat_region(body, axis, sign):
    """Polygons of the body lying in the outermost plane of the given face: their union's extent and the plane coordinate."""
    V = body["V"]; ext = V[:, axis].max() if sign > 0 else V[:, axis].min(); polys = [p for p in body["P"] if np.all(np.abs(V[p, axis] - ext) < 1e-3)]
    other = 0 if axis == 1 else 1; idx = sorted({i for p in polys for i in p}); U, W = V[idx, other], V[idx, 2]
    area = sum(.5 * abs(np.dot(V[p][:, other], np.roll(V[p][:, 2], -1)) - np.dot(V[p][:, 2], np.roll(V[p][:, other], -1))) for p in polys)
    return {"plane": round(float(ext), 4), "span": [round(float(U.min()), 3), round(float(U.max()), 3)], "z": [round(float(W.min()), 3), round(float(W.max()), 3)],
            "polygons": len(polys), "area_cm2": round(float(area), 2), "flatnessDeviation_cm": round(float(np.abs(V[idx, axis] - ext).max()), 4)}
ROLE = {"rim": "steel rim", "plate": "dark label plate", "tag": "amber tag", "strap": "securing strap"}
def part_role(V, H):
    sx, sy, sz = V.max(0) - V.min(0)
    if sz < 4 and sx > 40 and sy > 40: return "rim"
    if sz > H - 1 and min(sx, sy) < 4: return "strap"
    if V[:, 2].min() > H - .5: return "strap(top)"
    if sz < 6.5 and (sx > 15 or sy > 15): return "plate"
    return "tag"
def face_parts(parts, axis, sign, plane, H):
    """Parts reaching this face's plane, with their footprint on it (span along the other horizontal axis, z) and how far they stand proud."""
    other = 0 if axis == 1 else 1; out = []
    for name, p in parts.items():
        if name == "Package00": continue
        V = p["V"]; role = part_role(V, H)
        if role == "strap(top)": continue
        proud = (V[:, axis].max() - plane) if sign > 0 else (plane - V[:, axis].min())
        if proud < -.05: continue
        out.append({"part": name, "cpart": p["id"], "role": ROLE[role], "bboxMin": V.min(0).round(3).tolist(), "bboxMax": V.max(0).round(3).tolist(),
                    "span": [round(float(V[:, other].min()), 3), round(float(V[:, other].max()), 3)], "z": [round(float(V[:, 2].min()), 3), round(float(V[:, 2].max()), 3)],
                    "proud_cm": round(float(proud), 3)})
    return out
def gap(rect, items):
    """Smallest clearance between the label rectangle and the footprints of the given parts (negative = overlap)."""
    g = 1e9
    for it in items:
        du = max(it["span"][0] - rect["span"][1], rect["span"][0] - it["span"][1]); dv = max(it["z"][0] - rect["z"][1], rect["z"][0] - it["z"][1]); g = min(g, max(du, dv))
    return round(g, 3)
def pair_match(fa, fb):
    """Opposite faces carry the same flat region and the same parts (footprint, proud) up to the mirror: worst difference, cm.
    (Whole-vertex mirror tests fail on the body's corner-round / bevel tessellation, which never reaches a label area.)"""
    if len(fa["parts"]) != len(fb["parts"]): return None
    d = max(abs(abs(fa["flatRegion"]["plane"]) - abs(fb["flatRegion"]["plane"])),
            max(abs(a - b) for a, b in zip(sorted(map(abs, fa["flatRegion"]["span"])) + fa["flatRegion"]["z"], sorted(map(abs, fb["flatRegion"]["span"])) + fb["flatRegion"]["z"])))
    key = lambda i: (i["role"], i["z"][0], i["span"][0])
    for a, b in zip(sorted(fa["parts"], key=key), sorted(fb["parts"], key=key)):
        d = max(d, abs(a["proud_cm"] - b["proud_cm"]), *(abs(x - y) for x, y in zip(a["z"] + a["span"], b["z"] + b["span"])))
    return round(d, 4)
AXES = {"+Y": (1, 1), "-Y": (1, -1), "+X": (0, 1), "-X": (0, -1)}
YAW = {"+X": 0.0, "+Y": 90.0, "-X": 180.0, "-Y": -90.0}                  # label mesh authored facing +X with u = -Y, v = +Z
UPAX = np.array([0, 0, 1.0])
# Label-local zones (cm; origin = label centre, u right, v up). Exactly the v1 placeholder layouts Codex reviewed (label_textures.py):
# P2 26 x 9: 0.6 colour band on the left edge, 0.35 margins, 8.3 square icon left, text right. P3 30 x 20: 1.0 band, 11 icon top-centre, text below.
LAYOUT = {"P2": {"size": [26.0, 9.0], "edgeMargin": .35,
                 "colourBand": {"u": [-13.0, -12.4], "v": [-4.5, 4.5]}, "iconCell": {"u": [-12.05, -3.75], "v": [-4.15, 4.15]},
                 "textSafe": {"u": [-3.4, 12.65], "v": [-4.15, 4.15]},
                 "text": "line 1 good name, left-aligned at u -3.4, em <= 3.0 (6 CJK chars fit at em 2.6); line 2 units, em 2.2"},
          "P3": {"size": [30.0, 20.0], "edgeMargin": .35,
                 "colourBand": {"u": [-15.0, -14.0], "v": [-10.0, 10.0]}, "iconCell": {"u": [-5.0, 6.0], "v": [-1.35, 9.65]},
                 "textSafe": {"u": [-13.65, 14.65], "v": [-9.65, -1.85]},
                 "text": "centred on u 0.5; line 1 good name, em <= 3.6; line 2 units, em 2.6"}}
def corners(centre, uax, rect):
    """Case-local corners of a label-local rectangle (lower-left, lower-right, upper-right, upper-left as seen by the viewer)."""
    return [(centre + uax * u + UPAX * v).round(3).tolist() for u, v in ((rect["u"][0], rect["v"][0]), (rect["u"][1], rect["v"][0]), (rect["u"][1], rect["v"][1]), (rect["u"][0], rect["v"][1]))]
spec = {"status": "PROPOSAL for Codex to freeze - not a label delivery", "units": "Unreal cm",
        "frame": "case-local, same as runtime-cargo-bindings.json models (X depth, Y width, Z up from the case floor, origin at the floor centre)",
        "labelAxes": "u = viewer's right when facing the label (UE left-handed: u = up x forward), v = up (+Z), normal = out of the face",
        "authoredLabelMesh": "single-sided quad facing +X, u = -Y, v = +Z, centred on its origin; place at labelCentre with yaw (deg) given per face",
        "mountOffset_mm": OFFSET_MM, "runtimeTextPlaneOffset_mm": TEXT_MM, "layouts_labelLocal_cm": LAYOUT, "prototypes": {}}
meas = {"source": "SourceData/RuntimeCargo/FBX/batch_004.fbx, read-only import (axis_forward -Y, axis_up Z); case-local cm = imported m * 100 + bindings origin",
        "prototypes": {}}
for proto in sorted(protos):
    parts = protos[proto]; body = parts["Package00"]; V = body["V"]; H = float(V[:, 2].max())
    m = {"bodyMin": V.min(0).round(3).tolist(), "bodyMax": V.max(0).round(3).tolist(), "bodyTriangles": sum(len(p) - 2 for p in body["P"]), "parts": len(parts),
         "faces": {}}
    sp = {}
    for fname, (axis, sign) in AXES.items():
        fr = flat_region(body, axis, sign); items = face_parts(parts, axis, sign, fr["plane"], H)
        m["faces"][fname] = {"flatRegion": fr, "parts": items}
        n = np.zeros(3); n[axis] = sign; uax = np.cross(UPAX, -n)
        if axis == 1:
            plate = next(i for i in items if i["role"] == "dark label plate"); tag = next(i for i in items if i["role"] == "amber tag")
            vc = (tag["z"][1] + plate["z"][0]) / 2; key = "P2"
        else:
            vc = H / 2; key = "P3"
        w, h = LAYOUT[key]["size"]; rect = {"span": [-w / 2, w / 2], "z": [vc - h / 2, vc + h / 2]}
        fu, fv = fr["span"], fr["z"]
        inside = rect["span"][0] >= fu[0] and rect["span"][1] <= fu[1] and rect["z"][0] >= fv[0] and rect["z"][1] <= fv[1]
        rims = [i for i in items if i["role"] == "steel rim"]; others = [i for i in items if i["role"] != "steel rim"]
        face_origin = n * abs(fr["plane"]); face_origin[2] = (fv[0] + fv[1]) / 2
        on_face = n * abs(fr["plane"]); on_face[2] = vc
        centre = on_face + n * OFFSET_MM / 10; text_c = on_face + n * TEXT_MM / 10
        L = LAYOUT[key]
        sp[fname] = {"kind": key, "normal": n.tolist(), "uAxis": uax.round(6).tolist(), "vAxis": [0.0, 0.0, 1.0], "yaw_deg": YAW[fname],
                     "facePlane_cm": fr["plane"], "faceOrigin_cm": face_origin.round(3).tolist(),
                     "faceFlatRegion": {"u_cm": sorted(round(float(uax[0 if axis == 1 else 1] * x), 3) for x in fu),
                                        "z_cm": fv, "size_cm": [round(fu[1] - fu[0], 3), round(fv[1] - fv[0], 3)]},
                     "labelCentre_cm": centre.round(3).tolist(), "labelCentreOnFace_cm": on_face.round(3).tolist(), "size_cm": [w, h],
                     "labelZ_cm": [round(vc - h / 2, 3), round(vc + h / 2, 3)], "onFlatRegion": bool(inside),
                     "clearance_cm": {"toRims": gap(rect, rims) if rims else None, "toOtherParts": gap(rect, others) if others else None,
                                      "toFlatRegionEdge": round(min(rect["span"][0] - fu[0], fu[1] - rect["span"][1], rect["z"][0] - fv[0], fv[1] - rect["z"][1]), 3)},
                     "labelCorners_cm": corners(centre, uax, {"u": [-w / 2, w / 2], "v": [-h / 2, h / 2]}),
                     "textSafe": {"labelLocal_cm": L["textSafe"], "size_cm": [round(L["textSafe"]["u"][1] - L["textSafe"]["u"][0], 3), round(L["textSafe"]["v"][1] - L["textSafe"]["v"][0], 3)],
                                  "cornersOnTextPlane_cm": corners(text_c, uax, L["textSafe"]),
                                  "leftAnchorOnTextPlane_cm": (text_c + uax * L["textSafe"]["u"][0] + UPAX * (sum(L["textSafe"]["v"]) / 2)).round(3).tolist()},
                     "iconCell": {"labelLocal_cm": L["iconCell"], "corners_cm": corners(centre, uax, L["iconCell"])},
                     "colourBand": {"labelLocal_cm": L["colourBand"]}}
    m["oppositeFacesMatch_cm"] = {"Y": pair_match(m["faces"]["+Y"], m["faces"]["-Y"]), "X": pair_match(m["faces"]["+X"], m["faces"]["-X"])}
    spec["prototypes"][proto] = sp; meas["prototypes"][proto] = m
groups = collections.defaultdict(list)
for proto in protos: groups[proto.split("_")[1]].append(proto)
ident = {}
for size, ps in groups.items():
    ref = np.sort(protos[ps[0]]["Package00"]["V"].round(3), axis=0)
    ident[size] = {p: bool(np.allclose(np.sort(protos[p]["Package00"]["V"].round(3), axis=0), ref, atol=1e-3)) for p in ps}
meas["bodyIdenticalAcrossKinds"] = ident
json.dump(spec, open(SPEC_OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(meas, open(MEAS_OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for proto in sorted(protos):
    m = meas["prototypes"][proto]; s = spec["prototypes"][proto]
    print(proto, "parts", m["parts"], "pairs", m["oppositeFacesMatch_cm"], " ".join("%s:%s onFlat=%s clr=%s" % (f, s[f]["labelCentre_cm"], s[f]["onFlatRegion"], s[f]["clearance_cm"]) for f in s))
print("identical bodies", ident)
