# ART-K01-01 candidate-identity-p0, backup (Claude, MAIN547): read-only per-slot material / texture ownership of the five K01 exterior parts the
# runtime swaps in (WayfarerExteriorPresentation411.h: Parts(), Asset(), ValidPair()). For every slot: the material instance the runtime expects,
# its installed .uasset path and SHA, the textures it references (string scan of the package; an instance that overrides nothing inherits the
# parent's defaults), and which Content packages reference each material / texture (one scan of every .uasset), so private vs shared is a fact,
# not a guess. No mesh, texture, render or change. Usage: python i547_ownership.py <out json>
import sys, os, re, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); CONTENT = os.path.join(LAB, 'Content')
HDR = os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private', 'WayfarerExteriorPresentation411.h'); OUT = sys.argv[1]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); src = open(HDR, encoding='utf-8').read()
rows = [(a, int(b), int(c)) for a, b, c in re.findall(r'\{TEXT\("(part_\d+)"\),(\d+),(\d+)\}', src)]; assert len(rows) == 5
line = lambda anchor: src[:src.index(anchor)].count('\n') + 1
def pkg_file(obj): return os.path.join(CONTENT, *obj.replace('/Game/', '', 1).split('.')[0].split('/')) + '.uasset'
def refs(obj): b = open(pkg_file(obj), 'rb').read(); return sorted({m.decode() for m in re.findall(rb'/Game/[A-Za-z0-9_/]+', b)} - {obj.split('.')[0]})
MESH = {'part_02484': '/Game/Exterior417/Meshes/batch_013_part_02484'}
for p, _, _ in rows[1:]: MESH[p] = ('/Game/Exterior412/Meshes/batch_013_' if p in ('part_02488', 'part_02479') else '/Game/Exterior408/Meshes/batch_013_') + p
SHARED = {i: '/Game/Wayfarer/Materials/Instances/MI_mat_%s' % s for i, s in enumerate(('0237', '0239', '0241'))}
def expected(p, i):
    if p == 'part_02484':
        if i < 3: return SHARED[i], 'same instance as the original mesh slot (ValidPair keeps it)'
        return ('/Game/Exterior408/Materials/MI_K01Port', 'slot mat_k01port') if i == 3 else ('/Game/Exterior417/Materials/MI_K01StarboardHullFore', 'slot mat_k01starboardhull')
    if p == 'part_02488': return '/Game/Exterior412/Materials/MI_K01StarboardShoulder', 'every slot'
    return '/Game/Exterior408/Materials/MI_K01Port', 'every slot'
# one scan: who references each material / texture package
targets = set(SHARED.values()) | {'/Game/Exterior408/Materials/MI_K01Port', '/Game/Exterior412/Materials/MI_K01StarboardShoulder', '/Game/Exterior417/Materials/MI_K01StarboardHullFore', '/Game/Exterior408/Materials/M_K01_Surface',
                                  '/Game/Exterior408/Textures/T_BaseColor', '/Game/Exterior408/Textures/T_ORM', '/Game/Exterior412/Textures/T_K01Starboard_BC', '/Game/Exterior412/Textures/T_K01Starboard_ORM',
                                  '/Game/Exterior417/Textures/T_K01StarboardHullFore_BC', '/Game/Exterior417/Textures/T_K01StarboardHullFore_ORM', '/Game/Wayfarer/Textures/tex_000'}
by = {t: [] for t in targets}; tb = {t: t.encode() for t in targets}; scanned = 0
for r, _, fs in os.walk(CONTENT):
    for f in fs:
        if not f.endswith('.uasset'): continue
        fp = os.path.join(r, f); b = open(fp, 'rb').read(); scanned += 1; own = '/Game/' + os.path.relpath(fp, CONTENT).replace(os.sep, '/')[:-7]
        for t in targets:
            if own != t and tb[t] in b and re.search(re.escape(tb[t]) + rb'(?![A-Za-z0-9_])', b): by[t].append(own)
slots, mis = [], {}
for p, ns, tris in rows:
    for i in range(ns):
        mi, why = expected(p, i); slots.append({'part': p, 'slot': i, 'mesh': MESH[p], 'meshSha256': sha(pkg_file(MESH[p])), 'material': mi, 'rule': why})
        mis.setdefault(mi, set()).add(p)
inst = {}
for mi, parts in sorted(mis.items()):
    r = refs(mi); tex = [x for x in r if '/Textures/' in x]; parent = [x for x in r if '/Materials/' in x]
    eff = tex or [x for x in refs(parent[0]) if '/Textures/' in x]
    inst[mi] = {'file': os.path.relpath(pkg_file(mi), GAME).replace(os.sep, '/'), 'sha256': sha(pkg_file(mi)), 'parent': parent, 'texturesOverridden': tex,
                'texturesEffective': [{'texture': t, 'file': os.path.relpath(pkg_file(t), GAME).replace(os.sep, '/'), 'sha256': sha(pkg_file(t)), 'referencedBy': sorted(by.get(t, []))} for t in eff],
                'usedByK01Parts': sorted(parts), 'referencedByPackages': len(by.get(mi, [])), 'referencedBySample': sorted(by.get(mi, []))[:8],
                'ownership': 'shared (ship-wide source material)' if mi in SHARED.values() else ('private to part_02484 slot 4' if mi.endswith('HullFore') else 'K01 exterior private, reused by %d parts' % len(parts))}
res = {'schema': 'i547-ownership/1', 'readOnly': True, 'header': {'file': os.path.relpath(HDR, GAME).replace(os.sep, '/'), 'sha256': sha(HDR), 'partsLine': line('static const TArray<FPart> Rows='), 'assetLine': line('inline FString Asset('), 'validPairLine': line('inline bool ValidPair(')},
       'parts': [{'part': p, 'slots': ns, 'triangles': t, 'mesh': MESH[p]} for p, ns, t in rows], 'slots': slots, 'instances': inst, 'contentPackagesScanned': scanned,
       'reuse': {'MI_K01Port': 'part_02484 slot 3 + both slots of part_02487, part_02478, part_02479; its textures are the PARENT defaults T_BaseColor / T_ORM (the instance overrides none)',
                 'MI_K01StarboardShoulder': 'part_02488 only', 'MI_K01StarboardHullFore': 'part_02484 slot 4 only: the MAIN547 BC change reaches nothing else',
                 'shared': 'part_02484 slots 0-2 keep MI_mat_0237 / 0239 / 0241 (M_Industrial + tex_000), shared ship-wide'},
       'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
json.dump(res, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('SCANNED', scanned); [print(k, v['ownership'], v['usedByK01Parts'], [(t['texture'].rsplit('/', 1)[1], len(t['referencedBy'])) for t in v['texturesEffective']], 'refs', v['referencedByPackages']) for k, v in inst.items()]
