# ART-GP-010-P0 (Claude): copy of the frozen GP007-P1 source/g007_fbx.py (unchanged code). Read-only binary FBX reader in float64, no Blender.  parse_fbx is the reader of ART-GP-006-NPC source/fbx_raw.py
# (from ART-GP-005-precision-main161 coplanar_raw.py, the same reading as Codex's checks); component() returns the single mesh model of a
# component FBX: file vertices, triangles (fan order as written), per-triangle material name, Lcl transform and GlobalSettings.
import struct, zlib
import numpy as np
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
    return top, ver
def find(nodes, name): return [n for n in nodes if n[0] == name]
def props70(n):
    p = find(n[2], "Properties70")
    return {q[1][0].decode(): q[1][4:] for q in (p[0][2] if p else [])}
def component(path):
    top, ver = parse_fbx(path); objs = find(top, "Objects")[0][2]; gs = props70(find(top, "GlobalSettings")[0])
    models = [m for m in find(objs, "Model") if m[1][2] == b"Mesh"]; geos = [g for g in find(objs, "Geometry") if g[1][2] == b"Mesh"]
    assert len(models) == 1 and len(geos) == 1, (path, len(models), len(geos))
    conns = [c[1] for c in find(find(top, "Connections")[0][2], "C")]; mid = models[0][1][0]
    mats = {m[1][0]: m[1][1].split(b"\x00")[0].decode() for m in find(objs, "Material")}
    order = [c[1] for c in conns if c[2] == mid and c[1] in mats]                      # material slot order = connection order
    g = geos[0]; V = np.array(find(g[2], "Vertices")[0][1][0], float).reshape(-1, 3); I = find(g[2], "PolygonVertexIndex")[0][1][0]
    tris, poly, pid, npoly = [], [], [], 0
    for k in I:
        if k < 0:
            poly.append(-k - 1); tris += [(poly[0], poly[j], poly[j + 1]) for j in range(1, len(poly) - 1)]; pid += [npoly] * (len(poly) - 2); poly = []; npoly += 1
        else: poly.append(k)
    lm = find(g[2], "LayerElementMaterial"); pm = np.zeros(npoly, int)
    if lm:
        mp = find(lm[0][2], "MappingInformationType")[0][1][0]; arr = find(lm[0][2], "Materials")[0][1][0]
        pm = np.array(arr, int) if mp == b"ByPolygon" else np.full(npoly, arr[0], int)
    names = [mats[i] for i in order]
    return {"vertices": V, "triangles": np.array(tris, int), "polygons": npoly, "triMaterial": [names[pm[p]] for p in pid], "materials": names,
            "lcl": props70(models[0]), "global": gs, "modelName": models[0][1][1].split(b"\x00")[0].decode(), "fbxVersion": ver,
            "uvLayers": len(find(g[2], "LayerElementUV")), "normalLayers": len(find(g[2], "LayerElementNormal"))}
