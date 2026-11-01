# ART-WORLD-03 P1 terrain r2 (Claude): tangent-basis check and zero-tangent repair for the terrain FBX (E277-01), numpy + zlib only.
# Why a repair after export: Blender's exporter takes its tangents from MikkTSpace, which weights each face by its corner angle. On a
# constrained-Delaunay sliver a corner can be 0.006 - 0.02 deg wide; in float32 that weight is 0, and when that corner is alone in its
# tangent group (its corner normal differs from every neighbour's) the tangent comes out exactly zero. No UV choice changes that (tested
# on run-09: every projection axis and a 30 / 90 deg local UV rotation still give zero), and positions, topology and normals must stay.
# The repair rewrites only the Tangents / Binormals values of zero corners: tangent = the face's UV gradient dP/du, Gram-Schmidt against
# that corner's normal, unit length; binormal = handedness x (normal x tangent) with the handedness of dP/dv. Every other byte of every
# node is copied; node end offsets and the footer padding are recomputed (FBX 7.x binary layout).
# CLI: python w03p1_fbx_tangents.py check <fbx> | repair <in fbx> <out fbx>
import sys, struct, zlib, math, json
import numpy as np
DT = {'d': '<f8', 'f': '<f4', 'i': '<i4', 'l': '<i8', 'b': '?'}


def parse(b):
    ver = struct.unpack_from('<I', b, 23)[0]; wide = ver >= 7500; H = 25 if wide else 13

    def prop(o):
        t = chr(b[o]); s = o; o += 1
        if t in 'YCIFDL':
            o += struct.calcsize({'Y': '<h', 'C': '<?', 'I': '<i', 'F': '<f', 'D': '<d', 'L': '<q'}[t])
        elif t in 'fdlib':
            o += 12 + struct.unpack_from('<III', b, o)[2]
        elif t in 'SR':
            o += 4 + struct.unpack_from('<I', b, o)[0]
        else:
            raise ValueError('FBX property type %r' % t)
        return b[s:o], o

    def node(o):
        if wide:
            end, npr, _ = struct.unpack_from('<QQQ', b, o); o += 24
        else:
            end, npr, _ = struct.unpack_from('<III', b, o); o += 12
        if end == 0:
            return None, o
        nl = b[o]; name = b[o + 1:o + 1 + nl]; o += 1 + nl; props = []
        for _ in range(npr):
            raw, o = prop(o); props.append(raw)
        kids = []
        while o < end - H:
            k, o2 = node(o)
            if k is None:
                break
            kids.append(k); o = o2
        return [name, props, kids, b[o:end]], end
    top, o = [], 27
    while o < len(b) - H:
        n, o2 = node(o)
        if n is None:
            break
        top.append(n); o = o2
    return {'ver': ver, 'wide': wide, 'H': H, 'head': b[:27], 'top': top, 'footer': b[o:]}


def serialize(f):
    wide, H = f['wide'], f['H']; hl = 24 if wide else 12

    def size(n):
        return hl + 1 + len(n[0]) + sum(len(p) for p in n[1]) + sum(size(k) for k in n[2]) + len(n[3])
    out = bytearray(f['head'])

    def write(n):
        end = len(out) + size(n)
        out.extend(struct.pack('<QQQ' if wide else '<III', end, len(n[1]), sum(len(p) for p in n[1]))); out.append(len(n[0])); out.extend(n[0])
        for p in n[1]:
            out.extend(p)
        for k in n[2]:
            write(k)
        out.extend(n[3]); assert len(out) == end
    for n in f['top']:
        write(n)
    ft = f['footer']; tail = ft[-140:]; foot_id = ft[H:H + 16]                  # sentinel, footer id, 4 zero bytes, padding, version + 120 zeros + magic
    pad0 = len(ft) - H - 20 - 140
    if not (1 <= pad0 <= 16 and ft[:H] == b'\0' * H and ft[H + 16:H + 20] == b'\0' * 4 and tail[:4] == struct.pack('<I', f['ver'])):
        raise SystemExit('unexpected FBX footer layout; nothing written')
    out.extend(ft[:H] + foot_id + b'\0' * 4); ofs = len(out); pad = ((ofs + 15) & ~15) - ofs
    out.extend(b'\0' * (pad or 16)); out.extend(tail); return bytes(out)


def find(nodes, name):
    return [n for n in nodes if n[0] == name.encode()]


def arr(raw):
    t = chr(raw[0]); n, enc, ln = struct.unpack_from('<III', raw, 1); d = raw[13:13 + ln]
    return np.frombuffer(zlib.decompress(d) if enc else d, dtype=DT[t]).copy(), t, enc


def arr_raw(a, t, enc):
    d = np.ascontiguousarray(a, dtype=DT[t]).tobytes(); d = zlib.compress(d) if enc else d
    return t.encode() + struct.pack('<III', len(a), enc, len(d)) + d


def geometry(f):
    objs = find(f['top'], 'Objects')[0][2]; g = find(objs, 'Geometry'); assert len(g) == 1, 'one geometry per terrain FBX expected'; return g[0]


def layer(geo, kind, data, index=None):
    L = find(geo[2], kind)[0]; node = find(L[2], data)[0]; vals = arr(node[1][0])[0]
    idx = arr(find(L[2], index)[0][1][0])[0] if index and find(L[2], index) else None; return L, node, vals, idx


def basis(f):
    geo = geometry(f); V = arr(find(geo[2], 'Vertices')[0][1][0])[0].reshape(-1, 3); PVI = arr(find(geo[2], 'PolygonVertexIndex')[0][1][0])[0]
    if not np.all(PVI.reshape(-1, 3)[:, 2] < 0) or np.any(PVI.reshape(-1, 3)[:, :2] < 0):
        raise SystemExit('terrain FBX polygons are expected to be triangles')
    cv = np.where(PVI < 0, -PVI - 1, PVI)
    _, _, Nv, Ni = layer(geo, 'LayerElementNormal', 'Normals', 'NormalsIndex'); _, _, Uv, Ui = layer(geo, 'LayerElementUV', 'UV', 'UVIndex')
    _, tn, T, _ = layer(geo, 'LayerElementTangent', 'Tangents'); _, bn, B, _ = layer(geo, 'LayerElementBinormal', 'Binormals')
    Nc = Nv.reshape(-1, 3)[Ni] if Ni is not None else Nv.reshape(-1, 3); Uc = Uv.reshape(-1, 2)[Ui] if Ui is not None else Uv.reshape(-1, 2)
    return {'geo': geo, 'V': V, 'cv': cv, 'N': Nc, 'UV': Uc, 'T': T.reshape(-1, 3), 'B': B.reshape(-1, 3), 'tn': tn, 'bn': bn}


def stats(g):
    T, B, N = g['T'], g['B'], g['N'] / np.linalg.norm(g['N'], axis=1)[:, None]; lt, lb = np.linalg.norm(T, axis=1), np.linalg.norm(B, axis=1)
    ok = lt > 1e-6; nt = np.abs((N * T).sum(1)); cr = np.cross(N, T); hb = np.abs(np.abs((cr * B).sum(1)) - lt * lb)
    return {'corners': int(len(T)), 'zeroTangents': int((~ok).sum()), 'zeroBinormals': int((lb <= 1e-6).sum()), 'nonFinite': int((~np.isfinite(T).all(1) | ~np.isfinite(B).all(1)).sum()),
            'tangentLengthRange': [round(float(lt[ok].min()), 6), round(float(lt[ok].max()), 6)] if ok.any() else None,
            'normalTangentAbsDotMax': float(nt[ok].max()) if ok.any() else None, 'binormalVsNxTMaxErr': float(hb[ok].max()) if ok.any() else None, 'zeroCorners': np.nonzero(~ok)[0].tolist()}


def corner_angle(P, k):
    a, b, c = P[k], P[(k + 1) % 3], P[(k + 2) % 3]; u, v = b - a, c - a
    return math.degrees(math.acos(max(-1.0, min(1.0, float(u @ v) / (np.linalg.norm(u) * np.linalg.norm(v))))))


def repair(src, dst):
    b = open(src, 'rb').read(); f = parse(b); g = basis(f); T, B = g['T'].copy(), g['B'].copy(); fixes = []
    for c in np.nonzero(np.linalg.norm(T, axis=1) <= 1e-6)[0].tolist():
        t = c // 3; cs = [3 * t, 3 * t + 1, 3 * t + 2]; P = g['V'][g['cv'][cs]]; U = g['UV'][cs]; n = g['N'][c] / np.linalg.norm(g['N'][c])
        e1, e2 = P[1] - P[0], P[2] - P[0]; (du1, dv1), (du2, dv2) = U[1] - U[0], U[2] - U[0]; det = du1 * dv2 - du2 * dv1
        if abs(det) < 1e-12:
            raise SystemExit('corner %d: degenerate UV triangle, cannot derive a tangent' % c)
        Tu = (e1 * dv2 - e2 * dv1) / det; Bv = (e2 * du1 - e1 * du2) / det; tt = Tu - n * (n @ Tu)
        if np.linalg.norm(tt) < 1e-9:
            raise SystemExit('corner %d: UV gradient parallel to the normal' % c)
        tt /= np.linalg.norm(tt); hand = 1.0 if np.cross(n, tt) @ Bv >= 0 else -1.0; bb = hand * np.cross(n, tt)
        sib = [s for s in cs if s != c and np.linalg.norm(g['T'][s]) > 1e-6]
        fixes.append({'corner': c, 'triangle': t, 'vertex': int(g['cv'][c]), 'cornerAngleDeg': round(corner_angle(P, cs.index(c)), 5), 'normal': n.tolist(),
                      'uvTriangle': U.tolist(), 'oldTangent': g['T'][c].tolist(), 'oldBinormal': g['B'][c].tolist(), 'newTangent': tt.tolist(), 'newBinormal': bb.tolist(),
                      'handedness': hand, 'angleToSiblingTangentsDeg': [round(math.degrees(math.acos(max(-1, min(1, float(tt @ g['T'][s]) / np.linalg.norm(g['T'][s]))))), 3) for s in sib]})
        T[c], B[c] = tt, bb
    if not fixes:
        open(dst, 'wb').write(b); return fixes
    for nd, a in ((g['tn'], T), (g['bn'], B)):
        _, typ, enc = arr(nd[1][0]); nd[1][0] = arr_raw(a.ravel(), typ, enc)
    out = serialize(f); open(dst, 'wb').write(out); return fixes


def same_except_tangents(a_path, b_path):
    """every Geometry array identical between two FBX except Tangents / Binormals (positions, indices, normals, UVs, materials)"""
    ga, gb = geometry(parse(open(a_path, 'rb').read())), geometry(parse(open(b_path, 'rb').read())); diff = []

    def walk(x, y, path):
        if x[0] != y[0] or len(x[1]) != len(y[1]) or len(x[2]) != len(y[2]):
            diff.append(path); return
        for p, q in zip(x[1], y[1]):
            if p != q and x[0] not in (b'Tangents', b'Binormals'):
                if chr(p[0]) in 'fdlib' and chr(q[0]) == chr(p[0]) and np.array_equal(arr(p)[0], arr(q)[0]):
                    continue
                diff.append(path + '/' + x[0].decode())
        for k, l in zip(x[2], y[2]):
            walk(k, l, path + '/' + x[0].decode())
    walk(ga, gb, ''); return diff


if __name__ == '__main__':
    if sys.argv[1] == 'check':
        print(json.dumps(stats(basis(parse(open(sys.argv[2], 'rb').read()))))[:600])
    elif sys.argv[1] == 'repair':
        print(json.dumps(repair(sys.argv[2], sys.argv[3]))[:1500])
