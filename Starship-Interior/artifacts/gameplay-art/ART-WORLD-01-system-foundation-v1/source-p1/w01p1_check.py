# ART-WORLD-01-P1 prep validator (Claude): read only, CPU; exit 1 on any failure, 2 when the report path is refused. Recomputes from the
# frozen packages and the frozen P0: files; reused P0 source byte-identical; every indexed FBX present with its SHA listed in its package's
# SHA256SUMS; triangles / materials re-measured from the FBX and cross-checked with the package manifests (by FBX SHA); checklist
# categories, dependencies and the three P0 decisions kept pending; every referenced path resolves; frozen packages untouched; flags / modes.
# Report policy: a frozen package or --package prints to stdout only; --report must resolve outside the package and every frozen package.
# Usage: python w01p1_check.py <prep or work dir> <游戏 root> [--package] [--report <file>]
import sys, os, json, csv, glob, importlib.util
sys.dont_write_bytecode = True
KIT, ROOT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
PACKAGE = '--package' in sys.argv
REPORT = sys.argv[sys.argv.index('--report') + 1] if '--report' in sys.argv else None
FROZEN = os.path.isfile(os.path.join(KIT, 'SHA256SUMS.txt'))


def inside_dir(path, base):
    path, base = os.path.normcase(os.path.realpath(path)), os.path.normcase(os.path.realpath(base))
    return path == base or path.startswith(base.rstrip('\\/') + os.sep)


def frozen_ancestor(path):
    d = os.path.dirname(os.path.realpath(path))
    while True:
        if os.path.isfile(os.path.join(d, 'SHA256SUMS.txt')):
            return d
        nd = os.path.dirname(d)
        if nd == d:
            return None
        d = nd


if REPORT and (inside_dir(REPORT, KIT) or frozen_ancestor(REPORT)):
    print('REPORT REFUSED: %s resolves inside %s' % (REPORT, KIT if inside_dir(REPORT, KIT) else frozen_ancestor(REPORT)))
    sys.exit(2)
SRC = os.path.join(KIT, 'source') if os.path.isdir(os.path.join(KIT, 'source')) else os.path.join(os.path.dirname(KIT), 'source-p1')
sys.path.insert(0, SRC)
import w01_common as C
_spec = importlib.util.spec_from_file_location('fbx_raw_flight01', os.path.join(ROOT, C.FLIGHT01, 'source', 'fbx_raw.py'))
FR = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(FR)
RES = []
P0 = os.path.join(ROOT, C.GA + 'ART-WORLD-01-system-foundation-v1/staging-p0'); P0_SUMS = 'bab897a7732c8de2d946a654cf25fe2efe5ce22a1b01501c4f233560afc597f9'


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False, default=str)[:900]), flush=True)


def sums_of(d):
    return {l[66:]: l[:64] for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines() if l.strip()}


CL = json.load(open(os.path.join(KIT, 'data', 'p1-resource-checklist.json'), encoding='utf-8'))
ROWS = list(csv.DictReader(open(os.path.join(KIT, 'data', 'p1-file-index.csv'), encoding='utf-8-sig')))
ITEMS = {i['id']: i for i in CL['items']}

# 1 files
P0SRC = sorted(f for f in os.listdir(os.path.join(P0, 'source')))
need = ['data/p1-resource-checklist.json', 'data/p1-resource-checklist.md', 'data/p1-file-index.csv']
if FROZEN or PACKAGE:
    need += ['README.md', 'manifest.json', 'reports/check-modes.json'] + ['source/' + f for f in P0SRC + ['w01p1_inventory.py', 'w01p1_check.py', 'package_w01p1.py']]
mis = [f for f in need if not os.path.isfile(os.path.join(KIT, f))]
check('filesPresent', not mis, missing=mis[:8])

# 2 P0 source reused byte-identical (frozen P0 package itself untouched)
p2 = [] if C.sha(os.path.join(P0, 'SHA256SUMS.txt')) == P0_SUMS and CL['basis']['p0']['sha256sums'] == P0_SUMS else ['P0 package']
p2 += [f for f in P0SRC if C.sha(os.path.join(SRC, f)) != C.sha(os.path.join(P0, 'source', f))]
check('p0SourceReusedVerbatim', not p2, problems=p2[:6], files=len(P0SRC))

# 3 every indexed FBX: present, SHA, listed in its package SHA256SUMS
p3 = []; pk_sums = {}
for r in ROWS:
    p = os.path.join(ROOT, r['file']); pkg = r['package']
    pk_sums.setdefault(pkg, sums_of(os.path.join(ROOT, pkg)))
    rel = r['file'][len(pkg) + 1:]
    if not os.path.isfile(p) or C.sha(p) != r['sha256'] or pk_sums[pkg].get(rel) != r['sha256'] or C.sha(os.path.join(ROOT, pkg, 'SHA256SUMS.txt')) != r['packageSha256Sums']:
        p3.append(r['file'])
check('fbxBySha', not p3 and len(ROWS) >= 100, problems=p3[:6], files=len(ROWS))

# 4 triangles / materials re-measured and cross-checked with the package manifests (by FBX SHA)
declared = {}
for pkg in pk_sums:
    for mp in glob.glob(os.path.join(ROOT, pkg, '**', 'manifest*.json'), recursive=True):
        m = json.load(open(mp, encoding='utf-8'))
        for part in m.get('parts') or []:
            for l in part.get('lods') or []:
                if l.get('fbxSha256'):
                    declared[l['fbxSha256']] = (l.get('triangleCount'), sorted(l.get('materialSlots') or []))
        for pc in (m.get('pieces') or []) + (m.get('replacesInBase') or []):
            if isinstance(pc, dict) and pc.get('sha256'):
                declared[pc['sha256']] = (pc.get('triangles'), sorted(pc.get('slots') or []))
mk = json.load(open(os.path.join(ROOT, C.FLIGHT01, 'markers.json'), encoding='utf-8'))['buoy']['meshes']
p4, matched = [], 0
for r in ROWS:
    top = FR.parse_fbx(os.path.join(ROOT, r['file'])); objs = FR.find(top, 'Objects')[0][2]; tris = 0
    for g in FR.find(objs, 'Geometry'):
        pv = FR.find(g[2], 'PolygonVertexIndex')
        if pv:
            n = 0
            for k in pv[0][1][0]:
                n += 1
                if k < 0:
                    tris += n - 2; n = 0
    mats = sorted({m[1][1].split(b'\x00')[0].decode('utf-8', 'replace') for m in FR.find(objs, 'Material')})
    if tris != int(r['triangles']) or ';'.join(mats) != r['materials']:
        p4.append({'file': r['file'], 'measured': tris, 'index': r['triangles']}); continue
    d = declared.get(r['sha256'])
    if d is not None:
        matched += 1
        if (d[0] is not None and d[0] != tris) or (d[1] and d[1] != mats):
            p4.append({'file': r['file'], 'manifest': d, 'measured': [tris, mats]})
for lod in ('LOD0', 'LOD1'):
    row = next(r for r in ROWS if r['file'].endswith('SM_MK_NavBuoy_%s.fbx' % lod))
    p4 += [] if int(row['triangles']) == mk[lod]['triangles'] else ['buoy ' + lod]
check('measuredMatchesManifests', not p4 and matched >= 60, problems=p4[:4], crossCheckedWithManifests=matched)

# 5 checklist categories, dependencies, pending decisions
p5 = [i['id'] for i in CL['items'] if i['category'] not in ('REUSE', 'NEW', 'DECISION')]
for i in CL['items']:
    for d in i['dependencies']:
        tok = d.split(' ')[0]
        if tok[:2] in ('N-', 'M-', 'F-', 'Q-', 'D-') and tok not in ITEMS:
            p5.append('%s -> %s' % (i['id'], tok))
    if i['category'] == 'REUSE' and not (i['sources'] or i['status']):
        p5.append(i['id'] + ' reuse without source')
    if i['category'] == 'NEW' and not i['newSpec']:
        p5.append(i['id'] + ' new without spec')
    if i['layer'] != 'decision' and not i['loadRange']:
        p5.append(i['id'] + ' no load range')
p5 += [] if all(ITEMS.get(d, {}).get('category') == 'DECISION' for d in ('D-sun-position', 'D-moon-parent', 'D-ring-shadow')) and CL['pendingFromP0'] == ['D-sun-position', 'D-moon-parent', 'D-ring-shadow'] else ['P0 decisions not kept pending']
p5 += [] if ITEMS['M-warm_giant']['category'] == 'DECISION' and {'D-moon-parent', 'D-ring-shadow'} <= set(ITEMS['M-warm_giant']['dependencies']) else ['giant must wait']
cnt = {c: len(v) for c, v in CL['byCategory'].items()}
p5 += [] if cnt == {c: sum(1 for i in CL['items'] if i['category'] == c) for c in cnt} else ['byCategory']
check('checklistComplete', not p5, problems=p5[:6], counts=cnt)


# 6 referenced paths resolve
def paths(x, out):
    if isinstance(x, dict):
        for k, v in x.items():
            if k in ('packages', 'concept', 'p0', 'p0Candidates', 'files') and isinstance(v, list):
                out += [q for q in v if isinstance(q, str)]
            elif k in ('flight01', 'file') and isinstance(v, str):
                out.append(v)
            else:
                paths(v, out)
    elif isinstance(x, list):
        for v in x:
            paths(v, out)
    return out


refs = sorted(set(paths([i['sources'] for i in CL['items']], [])))
p6 = [r for r in refs if not os.path.exists(os.path.join(ROOT, r))]
check('referencesResolve', not p6 and len(refs) >= 20, problems=p6[:6], references=len(refs))

# 7 frozen packages untouched
fz = []
for pkg in sorted(set(pk_sums) | {C.GA + 'ART-WORLD-01-system-foundation-v1/staging-p0', C.FLIGHT01}):
    d = os.path.join(ROOT, pkg); bad = [rel for rel, h in sums_of(d).items() if not os.path.isfile(os.path.join(d, rel)) or C.sha(os.path.join(d, rel)) != h]
    if bad:
        fz.append([pkg, bad[:3]])
check('frozenPackagesUntouched', not fz, problems=fz, packages=len(set(pk_sums)) + 2)

# 8 flags and modes (+ mutated packages in package mode)
fl, cmf, mx = [], [], {}
if os.path.isfile(os.path.join(KIT, 'manifest.json')):
    m = json.load(open(os.path.join(KIT, 'manifest.json'), encoding='utf-8'))
    fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed', 'newArt') if m.get(k) is not False] + [k for k in ('cpuOnly', 'prepOnly') if m.get(k) is not True]
if os.path.isfile(os.path.join(KIT, 'reports', 'check-modes.json')):
    cm = json.load(open(os.path.join(KIT, 'reports', 'check-modes.json'), encoding='utf-8')); cmf = [k for k, v in cm['modes'].items() if not v['ok']]; mx = cm.get('negativeExits', {})
neg_ok = (not (FROZEN or PACKAGE)) or (len(mx) >= 3 and all(v.get('exit') == 1 for v in mx.values()))
check('flagsAndModes', not fl and not cmf and neg_ok, flags=fl, checkerModesFailed=cmf, mutatedPackages=mx)

out = {'pass': all(r['ok'] for r in RES), 'passed': sum(r['ok'] for r in RES), 'total': len(RES), 'mode': 'frozen' if FROZEN else 'package' if PACKAGE else 'work',
       'scope': 'CPU only (raw FBX parse, frozen package SHA256SUMS and manifests); no Unreal, no GPU', 'checks': RES}
if REPORT:
    os.makedirs(os.path.dirname(os.path.abspath(REPORT)), exist_ok=True)
    json.dump(out, open(REPORT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str); print('report written outside the package:', REPORT)
elif FROZEN or PACKAGE:
    print('frozen / package mode: stdout only (use --report <file outside the package>)')
else:
    os.makedirs(os.path.join(KIT, 'reports'), exist_ok=True)
    json.dump(out, open(os.path.join(KIT, 'reports', 'check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
print('%d/%d checks passed' % (out['passed'], out['total']))
sys.exit(0 if out['pass'] else 1)
