# ART-WORLD-03 P1 terrain r2 (Claude): read-only check that a candidate LOD set uses the delivered material sample correctly
# (staging-p1-material-sample, frozen; nothing re-rendered). For each of the 24 FBX:
#   materials   every material slot (in the model's connection order) is a delivered MI or an installed AGP005B reuse MI;
#               MI_W03_HaulRoad is not used (MAIN274: the installed flat VHaulRoad stays)
#   tangents    every corner of the three normal-mapped MIs (Regolith / pit rock / dump rock) has a finite unit tangent orthogonal to
#               its normal (the E277-01 rule) - the delivered DirectX normal maps need a valid basis on every corner
#   uvScale     box-projected UVs are world metres / 4 on the projection axes (= the delivered 4 m tile, 512 px/m at 2048 px)
#   slots       triangles per MI (dump faces on MI_W03_DumpRock)
# Usage: python w03p1_material_check.py --fbx DIR --p0 STAGING_P0 --mat STAGING_P1_MATERIAL_SAMPLE --report OUT.json
import sys, os, json, argparse
import numpy as np
HERE = os.path.dirname(os.path.realpath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import w03p1_fbx_tangents as FT
ap = argparse.ArgumentParser()
for a in ('fbx', 'p0', 'mat', 'report'):
    ap.add_argument('--' + a, required=True)
A = ap.parse_args(); REP = os.path.join(os.path.realpath(os.path.dirname(os.path.abspath(A.report))), os.path.basename(A.report))
for d in (A.p0, A.mat, os.path.join(os.path.dirname(os.path.realpath(A.p0)), 'prep-p1')):
    if os.path.normcase(os.path.commonpath([os.path.realpath(d), REP])) == os.path.normcase(os.path.realpath(d)):
        raise SystemExit('the report must be written outside %s' % d)
MP = json.load(open(os.path.join(A.mat, 'params', 'material_params.json'), encoding='utf-8'))
DELIVERED = {k for k in MP['materials'] if k != 'reuse'}; REUSE = set(MP['materials']['reuse']); TEXTURED = {'MI_W01_MoonRegolith', 'MI_W01_MinePitRock', 'MI_W03_DumpRock'}
TILE = MP['texture']['tileM']; R = []


def chk(name, ok, detail):
    R.append({'check': name, 'ok': bool(ok), 'detail': detail}); print('%-10s %s %s' % (name, 'OK  ' if ok else 'FAIL', json.dumps(detail, ensure_ascii=False, default=str)[:280]), flush=True)


def materials(f, geo_id_kids):
    top = f['top']; objs = FT.find(top, 'Objects')[0][2]
    mid = {struct_id(m): sval(m[1][1]).split(b'\x00')[0].decode() for m in FT.find(objs, 'Material')}
    model = [m for m in FT.find(objs, 'Model')][0]; mod_id = struct_id(model); order = []
    for c in FT.find(FT.find(top, 'Connections')[0][2], 'C'):
        ch, pa = val(c[1][1]), val(c[1][2])
        if pa == mod_id and ch in mid:
            order.append(mid[ch])
    return order


def val(raw):
    import struct
    t = chr(raw[0]); return struct.unpack_from({'L': '<q', 'I': '<i'}[t], raw, 1)[0]


def struct_id(node):
    return val(node[1][0])


def sval(raw):                                             # raw FBX string property: 'S' + uint32 length + bytes
    import struct
    assert chr(raw[0]) in 'SR'; return raw[5:5 + struct.unpack_from('<I', raw, 1)[0]]


rows = {}; used = set(); worst_dot = 0.0; zero_tex = 0; uv_err = 0.0; slots = {}
for fn in sorted(x for x in os.listdir(A.fbx) if x.endswith('.fbx')):
    f = FT.parse(open(os.path.join(A.fbx, fn), 'rb').read()); g = FT.basis(f); order = materials(f, None); used |= set(order)
    geo = g['geo']; mi = FT.arr(FT.find(FT.find(geo[2], 'LayerElementMaterial')[0][2], 'Materials')[0][1][0])[0]; ntri = len(g['cv']) // 3
    if len(mi) != ntri:                                    # MappingInformationType AllSame: one index for the whole mesh
        mi = np.full(ntri, mi[0])
    tri_mi = np.array(order)[mi]; corner_mi = np.repeat(tri_mi, 3)
    tex = np.isin(corner_mi, list(TEXTURED)); T, N = g['T'], g['N'] / np.linalg.norm(g['N'], axis=1)[:, None]; lt = np.linalg.norm(T, axis=1)
    zero_tex += int((tex & (lt <= 1e-6)).sum()); worst_dot = max(worst_dot, float(np.abs((N * T).sum(1))[tex & (lt > 1e-6)].max()) if (tex & (lt > 1e-6)).any() else 0.0)
    V = g['V']; P = V[g['cv']].reshape(-1, 3, 3); Bf = np.stack([-P[..., 1], P[..., 0], P[..., 2]], -1)          # FBX raw -> B frame
    nn = np.cross(Bf[:, 1] - Bf[:, 0], Bf[:, 2] - Bf[:, 0]); ax = np.argmax(np.abs(nn), axis=1); UV = g['UV'].reshape(-1, 3, 2); exp = np.zeros_like(UV)
    for k, (a, b) in {0: (1, 2), 1: (0, 2), 2: (0, 1)}.items():
        m = ax == k; exp[m, :, 0] = Bf[m][:, :, a] / TILE; exp[m, :, 1] = Bf[m][:, :, b] / TILE
    uv_err = max(uv_err, float(np.abs(UV - exp).max()))
    cnt = {m: int((tri_mi == m).sum()) for m in order}; rows[fn] = cnt
    for m, c in cnt.items():
        slots[m] = slots.get(m, 0) + c
chk('materials', used <= (DELIVERED | REUSE) and 'MI_W03_HaulRoad' not in used, {'used': sorted(used), 'notDeliveredOrReuse': sorted(used - DELIVERED - REUSE)})
chk('tangents', zero_tex == 0 and worst_dot <= 1e-4, {'zeroTangentsOnTexturedCorners': zero_tex, 'worstNormalTangentAbsDot': worst_dot})
chk('uvScale', uv_err <= 1e-4, {'maxUvErrorVsWorldOver4m': uv_err, 'tileM': TILE, 'texelsPerMetre': MP['texture']['sizePx'] / TILE})
chk('slots', slots.get('MI_W03_DumpRock', 0) > 0, {'trianglesPerMiAllLods': slots})
ok = all(r['ok'] for r in R)
json.dump({'ok': ok, 'checks': R, 'perFile': rows}, open(REP, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('W03P1_MATERIAL', 'OK' if ok else 'FAILED', flush=True)
sys.exit(0 if ok else 1)
