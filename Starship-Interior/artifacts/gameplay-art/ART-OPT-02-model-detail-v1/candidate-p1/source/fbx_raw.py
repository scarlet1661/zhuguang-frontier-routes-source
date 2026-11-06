# ART-GP-006-NPC engineer v1 (Claude), copied unchanged from ART-FUT-DETAIL-01 r3: read-only binary FBX reader, float64, no Blender. The parser is the one of
# ART-GP-005-precision-main161/source/coplanar_raw.py (same reading as Codex's checks); added helpers return one model's geometry with its
# per-polygon-vertex layers expanded (IndexToDirect resolved), so nothing is re-rounded on the way.
import struct, zlib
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
def _layer(geo, kind, data, index):
    out = {}
    for L in find(geo[2], kind):
        nm = find(L[2], "Name")[0][1][0].decode(); vals = find(L[2], data)[0][1][0]; width = 2 if kind == "LayerElementUV" else 3
        ref = find(L[2], "ReferenceInformationType")[0][1][0]; mp = find(L[2], "MappingInformationType")[0][1][0]; assert mp == b"ByPolygonVertex", (kind, mp)
        idx = find(L[2], index)[0][1][0] if ref == b"IndexToDirect" else None
        n = len(idx) if idx is not None else len(vals) // width
        out[nm] = [tuple(vals[width * (idx[k] if idx is not None else k) + j] for j in range(width)) for k in range(n)]
    return out
def model_mesh(path, model_name):
    """vertices (file coords, float64), triangles/polygons, per-corner normals and UV layers, material names, Lcl transform, GlobalSettings"""
    top = parse_fbx(path); objs = find(top, "Objects")[0][2]; gs = props70(find(top, "GlobalSettings")[0])
    models = [m for m in find(objs, "Model") if m[1][1].split(b"\x00")[0] == model_name.encode()]; assert len(models) == 1, (model_name, len(models))
    mid = models[0][1][0]; conns = [c[1] for c in find(find(top, "Connections")[0][2], "C")]
    kids = {c[1] for c in conns if c[2] == mid}; geo = [g for g in find(objs, "Geometry") if g[1][0] in kids][0]
    mats = [m[1][1].split(b"\x00")[0].decode() for m in find(objs, "Material") if m[1][0] in kids]
    V = find(geo[2], "Vertices")[0][1][0]; I = find(geo[2], "PolygonVertexIndex")[0][1][0]
    polys, cur = [], []
    for k in I:
        if k < 0: cur.append(-k - 1); polys.append(cur); cur = []
        else: cur.append(k)
    return {"name": model_name, "vertices": [tuple(V[3 * i:3 * i + 3]) for i in range(len(V) // 3)], "polygons": polys,
            "normals": _layer(geo, "LayerElementNormal", "Normals", "NormalsIndex"), "uvs": _layer(geo, "LayerElementUV", "UV", "UVIndex"),
            "materials": mats, "lcl": props70(models[0]), "global": gs}
