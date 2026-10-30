# ART-GP-010-P0 (Claude, MAIN244): read-only K-01 reference loader. CPU, numpy only.
# Geometry sets by exact identity as TRANSIT r4 (transit_r4_clearance.py) and Codex's engineering data, counts asserted:
#   currentImportMatched = k01 objects with reference-membership currentImportedAndBound (the ship as imported now; required basis),
#   legacyExcluded       = the rest (retired armour n01815-n01825 / n01829-n01831, dorsal plate n01763 ...; never a seat or datum).
# Frames:
#   K-01 reference (KestrelExterior.blend dump): metres, +x starboard, +y nose, +z up.
#   UE ship (this package):                     cm, +X forward, +Y right, +Z up.   UE = 100 * (y_ref, x_ref, z_ref)
#   Blender build scene (as GP007-P1):           cm, +X forward, +Y port, +Z up.   B  = 100 * (y_ref, -x_ref, z_ref) = (X, -Y, Z)
# tri_box / extreme / raymap are the exact helpers of transit_r4_clearance.py (frozen TRANSIT r4), copied unchanged in behaviour.
import os, json, hashlib
import numpy as np
GA = 'Starship-Interior/artifacts/gameplay-art/'
UL = 'Starship-Unreal-Lab/'
REF = {
    'k01Tris': GA + 'ART-FUT-TRANSIT-01-concept/work/k01_tris.npz',
    'k01Objects': GA + 'ART-FUT-TRANSIT-01-concept/work/k01.json',
    'membership': UL + 'Automation/Evidence/TransitR3-20261026/reference-membership.json',
    'engineering': UL + 'Automation/Evidence/TransitR3-20261026/engineering-data.json',
    'gp007Spec': GA + 'ART-GP-007-interceptor-concept/staging/data/gp007-spec.json',
    'gp007R3Sums': GA + 'ART-GP-007-interceptor-concept-r3/staging/SHA256SUMS.txt',
    'transitR4Sums': GA + 'ART-FUT-TRANSIT-01-concept-r4/staging/SHA256SUMS.txt',
    'transitR4Clearance': GA + 'ART-FUT-TRANSIT-01-concept-r4/staging/data/clearance-r4.json',
    'contract': UL + 'Docs/ArtContracts/ART-GP-010-K01-defense-grey-main244.json',
    'request': UL + 'Docs/ArtRequests.md',
}
PINNED = {  # contract referencesBySha (MAIN244) - a different file stops the build
    'gp007Spec': '7032b1faec1dc2bc8fb68fc6a3903d50a57c3dce9d026830d555c438804a1368',
    'gp007R3Sums': '4208fb5109a7a834ba232e2b7d0d23fc67c76e25f8b778c24ba23943fdfee84d',
    'transitR4Sums': '4b6480ff2d7d94e8d355d3113887f8a779b27f1b29cc19eaf059aa49ae431133',
    'membership': 'd6237bc74d9257fc18fdf08fead76aa9b46f5d775433914ca909d13a891ab7c0',
    'engineering': 'd12fb2bbccd85c61e2f808b791a09788fc68cccadfb0f56fde7d6d7f4216462a',
}


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def ref_to_ue(p):
    p = np.asarray(p, float)
    return 100.0 * p[..., [1, 0, 2]]


def ue_to_ref(p):
    p = np.asarray(p, float) / 100.0
    return p[..., [1, 0, 2]]


def ue_to_bl(p):
    return np.asarray(p, float) * np.array([1.0, -1.0, 1.0])


bl_to_ue = ue_to_bl


class Ship:
    """currentImportMatched / legacy triangles in UE cm with object ids; counts asserted against Codex's engineering data."""
    def __init__(self, root):
        self.root = root
        self.sha = {k: sha(os.path.join(root, v)) for k, v in REF.items()}
        bad = {k: self.sha[k] for k, v in PINNED.items() if self.sha[k] != v}
        assert not bad, ('pinned reference changed', bad)
        T = np.load(os.path.join(root, REF['k01Tris']))['tris'].astype(np.float64)
        self.objects = json.load(open(os.path.join(root, REF['k01Objects']), encoding='utf-8'))['objects']
        MB = {o['referenceObject']: o for o in json.load(open(os.path.join(root, REF['membership']), encoding='utf-8'))['objects']}
        EN = json.load(open(os.path.join(root, REF['engineering']), encoding='utf-8'))
        assert set(MB) == {o['name'] for o in self.objects} and len(MB) == len(self.objects)
        OBJ = np.concatenate([np.full(o['triangles'], k) for k, o in enumerate(self.objects)]); assert len(OBJ) == len(T)
        cur = np.array([bool(MB[o['name']]['currentImportedAndBound']) for o in self.objects])[OBJ]
        assert int(cur.sum()) == EN['geometrySets']['currentImportMatched'], (int(cur.sum()), EN['geometrySets']['currentImportMatched'])
        self.membership = MB
        self.cur_ids = OBJ[cur]; self.leg_ids = OBJ[~cur]
        self.cur = ref_to_ue(T[cur]); self.legacy = ref_to_ue(T[~cur])          # (N, 3, 3) UE cm
        self.info = {'currentImportMatched': {'triangles': int(cur.sum()), 'objects': int(len(set(self.cur_ids.tolist())))},
                     'legacyExcluded': {'triangles': int((~cur).sum()), 'objects': int(len(set(self.leg_ids.tolist())))}}
        self.engineering = EN
        self.r4 = json.load(open(os.path.join(root, REF['transitR4Clearance']), encoding='utf-8'))
        self.gp007 = json.load(open(os.path.join(root, REF['gp007Spec']), encoding='utf-8'))['k01Turret']

    def name(self, k):
        return self.objects[k]['name']

    def category(self, k):
        """protected-item class of a current-import object (names / collections of the k01 dump; the antenna is n01894 per Codex D3)"""
        o = self.objects[k]; n = o['name']; c = o['collections'][0]; sid = self.source_id(k)
        if sid == 'n01894':
            return 'antenna'
        if 'Radiator' in n:
            return 'radiator'
        if 'ShipFreight' in n or 'FreightBay' in n:
            return 'freight_lift'
        if any(s in n for s in ('Boarding', 'PressureDoor', 'Airlock', 'DoorBrow', 'MechanismBay', 'EntryLight')):
            return 'door_stairs'
        if 'Canopy' in n or 'Cockpit' in n or 'canopy' in n:
            return 'cockpit'
        if 'Landing' in n or 'Gear' in n:
            return 'landing_gear'
        if c.startswith('05 '):
            return 'drives_rcs'
        if c.startswith('01c') or (c.startswith('01 ') and any(s in n for s in ('CabinDetail', 'HabitatMesh', 'CargoMesh', 'ServiceMesh', 'PressureLiner', 'Pressure'))):
            return 'interior'
        return 'hull'

    def source_id(self, k):
        return self.membership[self.objects[k]['name']].get('sourceId')


# ---------------------------------------------------------------- exact helpers (TRANSIT r4)
def tri_box(tris, box, pad=0.0):
    """exact triangle / AABB overlap (separating axis theorem, Akenine-Moller); closed boxes, so touching counts. box = {'x': (lo, hi), ...}"""
    c = np.array([(box[a][0] + box[a][1]) / 2 for a in 'xyz']); h = np.array([(box[a][1] - box[a][0]) / 2 + pad for a in 'xyz'])
    v = tris - c; ok = np.all(v.min(1) <= h, 1) & np.all(v.max(1) >= -h, 1); idx = np.nonzero(ok)[0]; v = v[idx]
    v0, v1, v2 = v[:, 0], v[:, 1], v[:, 2]; edges = (v1 - v0, v2 - v1, v0 - v2); keep = np.ones(len(v), bool); Z = np.zeros(len(v))
    for e in edges:
        for a in (np.stack([Z, -e[:, 2], e[:, 1]], 1), np.stack([e[:, 2], Z, -e[:, 0]], 1), np.stack([-e[:, 1], e[:, 0], Z], 1)):
            p = np.stack([(v0 * a).sum(1), (v1 * a).sum(1), (v2 * a).sum(1)], 1); r = (np.abs(a) * h).sum(1)
            keep &= ~((p.min(1) > r) | (p.max(1) < -r))
    n = np.cross(edges[0], edges[1]); keep &= ~(np.abs((n * v0).sum(1)) > (np.abs(n) * h).sum(1))
    out = np.zeros(len(tris), bool); out[idx[keep]] = True
    return out


def raymap(tris, ua, va, wa, us, vs, want_max):
    """value of coordinate wa where a ray along wa through each (u, v) grid point meets the triangles: max (top) or min"""
    out = np.full((len(vs), len(us)), np.nan)
    m = (tris[:, :, ua].max(1) >= us[0]) & (tris[:, :, ua].min(1) <= us[-1]) & (tris[:, :, va].max(1) >= vs[0]) & (tris[:, :, va].min(1) <= vs[-1])
    for t in tris[m]:
        a, b, c = t[:, ua], t[:, va], t[:, wa]; den = (b[1] - b[2]) * (a[0] - a[2]) + (a[2] - a[1]) * (b[0] - b[2])
        if abs(den) < 1e-14:
            continue
        i0, i1 = np.searchsorted(us, a.min()), np.searchsorted(us, a.max(), 'right'); j0, j1 = np.searchsorted(vs, b.min()), np.searchsorted(vs, b.max(), 'right')
        if i0 >= i1 or j0 >= j1:
            continue
        U, V = np.meshgrid(us[i0:i1], vs[j0:j1]); l1 = ((b[1] - b[2]) * (U - a[2]) + (a[2] - a[1]) * (V - b[2])) / den; l2 = ((b[2] - b[0]) * (U - a[2]) + (a[0] - a[2]) * (V - b[2])) / den
        l3 = 1 - l1 - l2; ins = (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9); w = l1 * c[0] + l2 * c[1] + l3 * c[2]; sub = out[j0:j1, i0:i1]
        upd = ins & (np.isnan(sub) | ((w > sub) if want_max else (w < sub))); sub[upd] = w[upd]
    return out
