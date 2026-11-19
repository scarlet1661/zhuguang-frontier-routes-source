# ART-K01-01 (Claude, MAIN406): read-only binary FBX reader, float64, no Blender. The node parser is the one of
# ART-GP-005-precision-main161/source/coplanar_raw.py (same reading as Codex's checks, copied via ART-OPT-02 fbx_raw.py). batch_models() parses a
# batch ONCE and returns every wanted model with numpy arrays: vertices (file coords, metres, part-local), per-corner vertex index, polygon starts /
# sizes, per-corner normals, UV layers by name, per-polygon material index, slot names in connection order (= the import's slot order), Lcl props.
# UE cm = file coords x (100, -100, 100) + manifest origin; the Blender frame used here is B = (UE x, -UE y, UE z) / 100 = file coords + (ox, -oy, oz) / 100.
import struct, zlib
from collections import defaultdict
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
            dt = {"f": "<f4", "d": "<f8", "l": "<i8", "i": "<i4", "b": "?"}[t]; return np.frombuffer(raw, dtype=dt, count=n).copy(), o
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
    return {q[1][0].decode(): list(q[1][4:]) for q in (p[0][2] if p else [])}


def _per_corner(geo, kind, data, index, width, ncorner):
    out = {}
    for L in find(geo[2], kind):
        nm = find(L[2], "Name")[0][1][0].decode(); vals = np.asarray(find(L[2], data)[0][1][0], float).reshape(-1, width)
        ref = find(L[2], "ReferenceInformationType")[0][1][0]; mp = find(L[2], "MappingInformationType")[0][1][0]
        assert mp == b"ByPolygonVertex", (kind, mp)
        if ref == b"IndexToDirect": vals = vals[np.asarray(find(L[2], index)[0][1][0], int)]
        assert len(vals) == ncorner, (kind, nm, len(vals), ncorner)
        out[nm] = vals
    return out


def global_settings(top): return props70(find(top, "GlobalSettings")[0])


def batch_models(path, wanted=None, top=None):
    top = top or parse_fbx(path); objs = find(top, "Objects")[0][2]
    kids = defaultdict(list)
    for c in find(find(top, "Connections")[0][2], "C"):
        if c[1][0] == b"OO": kids[c[1][2]].append(c[1][1])                       # parent -> children in connection order
    geos = {g[1][0]: g for g in find(objs, "Geometry")}; mats = {m[1][0]: m[1][1].split(b"\x00")[0].decode() for m in find(objs, "Material")}
    out = {}
    for m in find(objs, "Model"):
        name = m[1][1].split(b"\x00")[0].decode()
        if wanted is not None and name not in wanted: continue
        ch = kids[m[1][0]]; g = [geos[k] for k in ch if k in geos]
        if not g: continue
        geo = g[0]; slots = [mats[k] for k in ch if k in mats]
        V = np.asarray(find(geo[2], "Vertices")[0][1][0], float).reshape(-1, 3); I = np.asarray(find(geo[2], "PolygonVertexIndex")[0][1][0], np.int64)
        ends = np.nonzero(I < 0)[0]; corners = I.copy(); corners[ends] = -corners[ends] - 1
        starts = np.r_[0, ends[:-1] + 1]; sizes = ends - starts + 1; nc = len(corners)
        lm = find(geo[2], "LayerElementMaterial"); mat = np.zeros(len(starts), np.int32)
        if lm:
            mp = find(lm[0][2], "MappingInformationType")[0][1][0]; arr = np.asarray(find(lm[0][2], "Materials")[0][1][0], np.int32)
            mat = arr.copy() if mp == b"ByPolygon" else np.full(len(starts), int(arr[0]), np.int32)
        out[name] = {"name": name, "V": V, "corners": corners, "starts": starts, "sizes": sizes, "mat": mat, "slots": slots,
                     "N": _per_corner(geo, "LayerElementNormal", "Normals", "NormalsIndex", 3, nc).get(""),
                     "UV": _per_corner(geo, "LayerElementUV", "UV", "UVIndex", 2, nc), "lcl": props70(m)}
    return out


def triangles(mm):
    """corner index triples of every polygon fanned (all source parts are triangles already)"""
    T = []
    for s, n in zip(mm["starts"], mm["sizes"]):
        for k in range(1, n - 1): T.append((s, s + k, s + k + 1))
    return np.asarray(T, np.int64)
