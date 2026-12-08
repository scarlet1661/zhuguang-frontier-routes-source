# ART-GP-002 / 005B formal cargo labels (Claude): read the two delivered quad FBX back from the raw binary (float64, no Blender) and
# check them against the MAIN-163 contract: one mesh, 4 vertices, 2 triangles; Unreal local cm = raw (x, -y, z) * 100 (the frame of
# the ART-GP-005 port pieces); corners at +-w/2 / +-h/2 on X = 0 with the origin at the centre; both triangles' winding normal and the
# exported normals along +X (viewer's right -Y); UV0 top-left (0,0) .. bottom-right (1,1) after Unreal's V flip; one slot
# MI_CargoLabel_Graphic; UnitScaleFactor 100 and Lcl Rotation (0,0,180) as the port FBX; no other model (no UCX / collision).
# Usage: python verify_quads.py <staging dir> <contract.json> <out json>
import sys, os, json, struct, zlib
import numpy as np
ST, CONTRACT, OUT = sys.argv[1:4]; C = json.load(open(CONTRACT, encoding="utf-8"))
def parse_fbx(path):
    b = open(path, "rb").read(); assert b[:20] == b"Kaydara FBX Binary  ", path
    ver = struct.unpack_from("<I", b, 23)[0]; wide = ver >= 7500; hdr = 25 if wide else 13
    def prop(o):
        t = chr(b[o]); o += 1
        if t in "YCIFDL":
            fmt = {"Y": "<h", "C": "<?", "I": "<i", "F": "<f", "D": "<d", "L": "<q"}[t]; return struct.unpack_from(fmt, b, o)[0], o + struct.calcsize(fmt)
        if t in "fdlib":
            n, enc, ln = struct.unpack_from("<III", b, o); o += 12; raw = b[o:o + ln]; o += ln
            if enc == 1: raw = zlib.decompress(raw)
            return list(struct.unpack("<%d%s" % (n, {"f": "f", "d": "d", "l": "q", "i": "i", "b": "?"}[t]), raw)), o
        if t in "SR":
            n = struct.unpack_from("<I", b, o)[0]; o += 4; return b[o:o + n], o + n
        raise ValueError(t)
    def node(o):
        end, nprop, plen = struct.unpack_from("<QQQ" if wide else "<III", b, o); o += 24 if wide else 12
        if end == 0: return None, o + 1
        nl = b[o]; name = b[o + 1:o + 1 + nl].decode("ascii", "replace"); o += 1 + nl; props = []
        for _ in range(nprop): v, o = prop(o); props.append(v)
        kids = []
        while o < end - hdr:
            k, o2 = node(o)
            if k is None: break
            kids.append(k); o = o2
        return (name, props, kids), end
    top, o = [], 27
    while o < len(b) - hdr:
        n, o2 = node(o)
        if n is None: break
        top.append(n); o = o2
    return top
def find(nodes, name): return [n for n in nodes if n[0] == name]
def props70(n):
    p = find(n[2], "Properties70"); return {q[1][0].decode(): q[1][4:] for q in (p[0][2] if p else [])}
def layer(g, lname, dname, iname):
    le = find(g[2], lname)[0]; kid = {k[0]: k[1] for k in le[2]}; D = np.array(kid[dname][0])
    mapping, ref = kid["MappingInformationType"][0], kid["ReferenceInformationType"][0]
    idx = np.array(kid[iname][0]) if ref == b"IndexToDirect" else None
    return D, idx, mapping
R = {"contractRevision": C["revision"], "items": {}}; ok_all = True
for kind in ("P2", "P3"):
    w, h = C["layouts"][kind]["size"]; path = os.path.join(ST, "fbx", "SM_CargoLabel_%s.fbx" % kind); top = parse_fbx(path); objs = find(top, "Objects")[0][2]
    geos = [g for g in find(objs, "Geometry") if g[1][2] == b"Mesh"]; models = find(objs, "Model"); mats = [m[1][1].split(b"\x00")[0].decode() for m in find(objs, "Material")]
    gs = props70(find(top, "GlobalSettings")[0]); g = geos[0]; mp = props70([m for m in models if m[1][2] == b"Mesh"][0])
    V = np.array(find(g[2], "Vertices")[0][1][0]).reshape(-1, 3); I = find(g[2], "PolygonVertexIndex")[0][1][0]
    polys, cur = [], []
    for k in I:
        if k < 0: cur.append(-k - 1); polys.append(cur); cur = []
        else: cur.append(k)
    U = np.stack([V[:, 0], -V[:, 1], V[:, 2]], 1) * 100.0                              # Unreal local cm
    want = {(0.0, w / 2, h / 2), (0.0, -w / 2, h / 2), (0.0, -w / 2, -h / 2), (0.0, w / 2, -h / 2)}
    got = {tuple(round(float(c), 4) for c in p) for p in U}                         # 1 um: metres are stored as float32 (0.15 -> 0.15000000596)
    wn = [np.cross(V[p[1]] - V[p[0]], V[p[2]] - V[p[0]]) for p in polys]; wn = [n / np.linalg.norm(n) for n in wn]
    N, nidx, nmap = layer(g, "LayerElementNormal", "Normals", "NormalsIndex"); N = N.reshape(-1, 3)
    N = N[nidx] if nidx is not None else N
    UVd, uidx, umap = layer(g, "LayerElementUV", "UV", "UVIndex"); UVd = UVd.reshape(-1, 2); UVc = UVd[uidx] if uidx is not None else UVd
    corners = [v for p in polys for v in p]; uv_ue = {}
    for ci, vi in enumerate(corners):
        p = tuple(round(float(c), 4) for c in U[vi]); uv_ue.setdefault(p, set()).add((round(float(UVc[ci][0]), 6), round(float(1 - UVc[ci][1]), 6)))
    expect_uv = {(0.0, w / 2, h / 2): (0.0, 0.0), (0.0, -w / 2, h / 2): (1.0, 0.0), (0.0, -w / 2, -h / 2): (1.0, 1.0), (0.0, w / 2, -h / 2): (0.0, 1.0)}
    uv_ok = all(uv_ue.get(k) == {v} for k, v in expect_uv.items())
    r = {"meshes": len(geos), "models": [m[1][1].split(b"\x00")[0].decode() for m in models], "materials": mats, "vertices": len(V), "triangles": len(polys),
         "cornersMatchContract_cm": got == want, "windingNormalsRaw": [np.round(n, 6).tolist() for n in wn],
         "exportedNormalsAllPlusX": bool(np.allclose(N / np.linalg.norm(N, axis=1, keepdims=True), [1, 0, 0], atol=1e-6)),
         "uvTopLeftZeroUE": uv_ok, "uvUE_byCorner": {str(k): sorted(v) for k, v in uv_ue.items()},
         "unitScaleFactor": gs.get("UnitScaleFactor", [None])[0], "lclRotation": [round(x, 4) for x in mp.get("Lcl Rotation", [0, 0, 0])],
         "sha256": __import__("hashlib").sha256(open(path, "rb").read()).hexdigest()}
    r["pass"] = bool(r["meshes"] == 1 and len(r["models"]) == 1 and r["materials"] == ["MI_CargoLabel_Graphic"] and r["vertices"] == 4 and r["triangles"] == 2
                     and r["cornersMatchContract_cm"] and all(np.allclose(n, [1, 0, 0], atol=1e-9) for n in wn) and r["exportedNormalsAllPlusX"] and uv_ok
                     and r["unitScaleFactor"] == 100.0 and r["lclRotation"] == [0.0, 0.0, 180.0])
    R["items"][kind] = r; ok_all &= r["pass"]; print("QUAD", kind, "pass", r["pass"], {k: r[k] for k in ("vertices", "triangles", "materials", "cornersMatchContract_cm", "exportedNormalsAllPlusX", "uvTopLeftZeroUE", "unitScaleFactor", "lclRotation")})
R["pass"] = bool(ok_all)
R["note"] = ("Winding / normals are +X in the exported right-handed frame, like every ART-GP-005 port face that Codex has imported "
             "(e.g. the floors' +Z faces): Unreal's FBX import flips Y and reverses the winding together, so the face looks along +X "
             "with the viewer's right at -Y. Codex re-checks the imported triangle order and normals, as the contract asks.")
json.dump(R, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("VERIFY_QUADS", R["pass"])
