# MAIN-161 P3 follow-up (Claude): strict positive-area coplanar check on the RAW FBX vertex values, in float64, matching Codex's
# SurfaceRoutes-20261025/check_port_assembly.py. The earlier coplanar_check.py went through Blender's importer, whose float32 transforms
# (axis conversion, Lcl Rotation 180, pivot add) re-round every coordinate and can hide a sub-ulp sliver; this one never leaves float64.
# Per piece: binary FBX -> Geometry Vertices / PolygonVertexIndex (fan-triangulated in file order, as Codex) -> local UE metres (x, -y, z)
# -> + declared pivot (build.json pivot_ue_cm / 100). Horizontal triangles (z spread <= 1e-6 m) on the same plane (z equal within 1e-6 m)
# are clipped pairwise (convex, float64); overlap area > 1 mm^2 is a hit. Shared edges / vertices give zero area.
# Usage: python coplanar_raw.py <out json> <label>=<staging dir>[,<staging dir> ...] ...   (a later dir's FBX replaces an earlier one's
#        piece of the same name, e.g. base staging then fix staging; pivots come from each dir's data/build.json)
import sys, os, json, glob, math, struct, zlib, collections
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
            fmt = {"f": "f", "d": "d", "l": "q", "i": "i", "b": "?"}[t]; return list(struct.unpack("<%d%s" % (n, fmt), raw)), o
        if t in "SR":
            n = struct.unpack_from("<I", b, o)[0]; o += 4; return b[o:o + n], o + n
        raise ValueError("FBX property type %r in %s" % (t, path))
    def node(o):
        if wide: end, nprop, plen = struct.unpack_from("<QQQ", b, o); o += 24
        else: end, nprop, plen = struct.unpack_from("<III", b, o); o += 12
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
    p = find(n[2], "Properties70")
    return {q[1][0].decode(): q[1][4:] for q in (p[0][2] if p else [])}
def piece(path, pivot_cm):
    top = parse_fbx(path); objs = find(top, "Objects")[0][2]
    gs = props70(find(top, "GlobalSettings")[0]); geos = [g for g in find(objs, "Geometry") if g[1][2] == b"Mesh"]
    models = [m for m in find(objs, "Model") if m[1][2] == b"Mesh"]; assert len(geos) == 1 and len(models) == 1, path
    rot = props70(models[0]).get("Lcl Rotation", [0, 0, 0]); usf = gs.get("UnitScaleFactor", [1])[0]
    assert usf in (100.0, 1.0) and [round(r, 4) for r in rot] == [0, 0, 180], (path, usf, rot)
    s = usf / 100.0                                                    # ART-GP-011: file values in m (UnitScaleFactor 100) or native cm (exactly 1)
    V = find(geos[0][2], "Vertices")[0][1][0]; I = find(geos[0][2], "PolygonVertexIndex")[0][1][0]
    P = [(V[3 * i] * s + pivot_cm[0] / 100, -V[3 * i + 1] * s + pivot_cm[1] / 100, V[3 * i + 2] * s + pivot_cm[2] / 100) for i in range(len(V) // 3)]
    tris, poly = [], []
    for k in I:
        if k < 0: poly.append(-k - 1); tris += [(P[poly[0]], P[poly[j]], P[poly[j + 1]]) for j in range(1, len(poly) - 1)]; poly = []
        else: poly.append(k)
    return tris
def area(p): return .5 * abs(sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p)))) if len(p) > 2 else 0.0
def ccw(t): return t if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) > 0 else (t[0], t[2], t[1])
def clip(s, c):
    for i in range(3):
        a, q = c[i], c[(i + 1) % 3]; inp, s = s, []
        if not inp: break
        side = lambda p: (q[0] - a[0]) * (p[1] - a[1]) - (q[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            p, r = inp[j], inp[(j + 1) % len(inp)]; sp, sr = side(p), side(r)
            if sr >= 0:
                if sp < 0: t = sp / (sp - sr); s.append((p[0] + t * (r[0] - p[0]), p[1] + t * (r[1] - p[1])))
                s.append(r)
            elif sp >= 0: t = sp / (sp - sr); s.append((p[0] + t * (r[0] - p[0]), p[1] + t * (r[1] - p[1])))
    return s
def main():
  report = {"method": "raw binary FBX in float64 (no Blender import), local UE m = (x, -y, z) + pivot, fan triangulation in file order, horizontal "
                      "triangles on equal planes (1e-6 m), convex clipping, overlap > 1 mm^2; within and between pieces - same as Codex check_port_assembly.py",
            "minArea_mm2": 1.0, "sets": {}}
  for s in sys.argv[2:]:
    label, dirs = s.split("=", 1); files, pivots = {}, {}
    for d in dirs.split(","):
        bj = json.load(open(os.path.join(d, "data", "build.json"), encoding="utf-8"))
        for r in bj["pieces"]:
            f = os.path.join(d, r["fbx"])
            if os.path.exists(f): files[r["name"]] = f; pivots[r["name"]] = r["pivot_ue_cm"]
    T, H = [], 0
    for name in sorted(files):
        for i, t in enumerate(piece(files[name], pivots[name])):
            zs = [v[2] for v in t]
            if max(zs) - min(zs) > 1e-6: continue
            H += 1; T.append((name, i, ccw(tuple((v[0], v[1]) for v in t)), sum(zs) / 3))
    grid = collections.defaultdict(list)
    for k, (_, _, t, z) in enumerate(T):
        for gx in range(math.floor(min(p[0] for p in t)), math.floor(max(p[0] for p in t)) + 1):
            for gy in range(math.floor(min(p[1] for p in t)), math.floor(max(p[1] for p in t)) + 1): grid[(gx, gy)].append(k)
    seen, hits = set(), []
    for cell in grid.values():
        for x in range(len(cell)):
            for y in range(x + 1, len(cell)):
                i, j = cell[x], cell[y]
                if (i, j) in seen or abs(T[i][3] - T[j][3]) > 1e-6: continue
                seen.add((i, j)); a, b = T[i][2], T[j][2]
                if max(p[0] for p in a) <= min(p[0] for p in b) or max(p[0] for p in b) <= min(p[0] for p in a): continue
                if max(p[1] for p in a) <= min(p[1] for p in b) or max(p[1] for p in b) <= min(p[1] for p in a): continue
                ar = area(clip(list(a), b))
                if ar > 1e-6: hits.append({"a": [T[i][0], T[i][1]], "b": [T[j][0], T[j][1]], "area_mm2": round(ar * 1e6, 4), "height_ue_cm": round(T[i][3] * 100, 3),
                                           "triA_m": [list(p) for p in a], "triB_m": [list(p) for p in b]})
    report["sets"][label] = {"pieces": {n: os.path.relpath(f, os.path.dirname(os.path.dirname(f))) for n, f in sorted(files.items())},
                             "horizontalTriangles": H, "pairsClipped": len(seen), "positiveAreaPairs": len(hits), "hits": hits}
    print("RAWCOPLANAR", label, "pieces", len(files), "horizontal", H, "pairs", len(hits), [(h["a"], h["b"], h["area_mm2"]) for h in hits[:5]])
  json.dump(report, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if __name__ == "__main__": main()
