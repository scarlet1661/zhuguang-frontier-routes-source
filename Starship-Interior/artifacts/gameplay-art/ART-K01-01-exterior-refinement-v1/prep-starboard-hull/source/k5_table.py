# ART-K01-01 starboard hull prep (Claude, MAIN415): scope table for the starboard main-hull material continuation (read only, numpy only).
# Input: the raw scan of k5_scan.py. Classifies every part a starboard face touches (<= 2 cm) or nears (2-10 cm) from its manifest source path,
# splits the starboard rule faces into three zones along x (fore of / at / aft of the boarding door), lists the faces that must stay out (door,
# stairs, airlock collar, boarding mechanism bay) and the faces left to engineering (mount points without a port precedent, door-zone faces that do
# not touch the door), and writes the source / reuse index with paths + SHA of the current files. Nothing outside <out dir> is written.
# Usage: python k5_table.py <游戏 root> <dir with k1_fbx> <ART-K01-01 dir> <scan json> <out dir>
import sys, os, json, hashlib
import numpy as np
G, SRC, ART, SCAN, OUT = sys.argv[1:6]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def rel(p): return os.path.relpath(p, G).replace(os.sep, '/')
J = json.load(open(SCAN, encoding='utf-8')); F = J['faces']; P = J['parts']; LAB = os.path.join(G, 'Starship-Unreal-Lab')
DOOR_X = (-153.0, 153.0)                                    # x span of the boarding door set: mechanism bay -152.6..152.0, door brow -145..145, frame -112..112
def klass(pid):
    sp, nm = P[pid]['sourcePath'] or '', P[pid]['name']
    if nm == 'Hull_DoorBrow' or sp.startswith(('Kestrel/Boarding', 'Kestrel/ShipBoarding/', 'Kestrel/AirlockCollar/')): return 'doorStairs'
    if sp.startswith('Kestrel/LandingMechanisms/'): return 'mechanism'
    if nm.startswith(('RCS_', 'Hull_GearPod')): return 'mountNoPrecedent'
    if sp.startswith(('Kestrel/ExteriorP2/', 'Kestrel/DrivesP4a/')): return 'exterior'
    return 'interior'
CLS = {k: klass(k) for k in P}
port_names = {P[k]['name'] for k in J['portRegionContacts']}
def zone(r): x = r['centreUeCm'][0]; return 'fore' if x > DOOR_X[1] else ('aft' if x < DOOR_X[0] else 'door')
excl, pend, keep = [], [], []
for r in F:
    cc = {CLS[k] for k in r['contacts']}; nc = {CLS[k] for k in r['near']}
    ev = {'face': r['face'], 'zone': zone(r), 'slot': r['slot'], 'centreUeCm': r['centreUeCm'],
          'contactsCm': {P[k]['name']: v for k, v in r['contacts'].items() if CLS[k] not in ('exterior',)}, 'nearCm': {P[k]['name']: v for k, v in r['near'].items() if CLS[k] not in ('exterior',)}}
    if cc & {'doorStairs', 'mechanism', 'interior'}: ev['why'] = 'touches (<= 2 cm) ' + ', '.join(sorted(cc & {'doorStairs', 'mechanism', 'interior'})); excl.append(ev)
    elif 'mountNoPrecedent' in cc: ev['why'] = 'touches a mount (RCS / gear pod) the accepted port region never touched: engineering decides'; pend.append(ev)
    elif zone(r) == 'door': ev['why'] = 'inside the door span x %.0f..%.0f without touching the door set: engineering decides the door surround' % DOOR_X; pend.append(ev)
    else: keep.append(r)
ex_ids = {e['face'] for e in excl}; pd_ids = {e['face'] for e in pend}
def stats(rs):
    if not rs: return {'faces': 0}
    a = sum(r['areaCm2'] for r in rs); out = {'faces': len(rs), 'areaM2': round(a / 1e4, 2), 'slots': {s: sum(1 for r in rs if r['slot'] == s) for s in sorted({r['slot'] for r in rs})},
         'mirrorOfPortRegion': {'faces': sum(1 for r in rs if r['mirrorPortFace'] >= 0), 'areaShare': round(sum(r['areaCm2'] for r in rs if r['mirrorPortFace'] >= 0) / a, 3)},
         'xRangeUeCm': [round(min(r['centreUeCm'][0] for r in rs)), round(max(r['centreUeCm'][0] for r in rs))],
         'zRangeUeCm': [round(min(r['centreUeCm'][2] for r in rs)), round(max(r['centreUeCm'][2] for r in rs))], 'twistCorners': sum(r['twistCorners'] for r in rs), 'views': {}}
    for v in J['views']:
        vis = [r for r in rs if r['visible'][v] > 0]; px = [r['pixel1920'][v] for r in vis if r['pixel1920'][v]]
        px = [p for p in px if 0 <= p[0] <= 1920 and 0 <= p[1] <= 1080]
        out['views'][v] = {'visibleFaces': len(vis), 'visibleAreaM2': round(sum(r['areaCm2'] * r['visible'][v] for r in vis) / 1e4, 2),
                           'pixelBox1920': ([round(min(p[0] for p in px)), round(min(p[1] for p in px)), round(max(p[0] for p in px)), round(max(p[1] for p in px))] if px else None)}
    ext = {}
    for r in rs:
        for k in r['contacts']:
            if CLS[k] == 'exterior': ext[P[k]['name']] = ext.get(P[k]['name'], 0) + 1
    out['exteriorContactsFrozen'] = dict(sorted(ext.items(), key=lambda kv: -kv[1])); return out
Z = {z: [r for r in keep if zone(r) == z] for z in ('fore', 'door', 'aft')}
ZS = {'fore': stats(Z['fore']), 'aft': stats(Z['aft']), 'door': stats(Z['door']), 'all': stats(keep), 'rule': stats(F),
      'excluded': stats([r for r in F if r['face'] in ex_ids]), 'pending': stats([r for r in F if r['face'] in pd_ids])}
# ---------------------------------------------------------------- texel density of the accepted port hull region -> page share for the starboard one
P0 = os.path.join(ART, 'candidate-port-section-p0'); m84 = k1_fbx.batch_models(os.path.join(P0, 'fbx', 'part_02484.fbx'), wanted={'part_02484'})['part_02484']
t84 = k1_fbx.triangles(m84); reg = m84['mat'] == len(m84['slots']) - 1; V = m84['V'] * 100.0
def tri_area(A, B, C): return np.linalg.norm(np.cross(B - A, C - A), axis=-1) / 2
wa = tri_area(*(V[m84['corners'][t84[reg]]].transpose(1, 0, 2))).sum(); U = np.c_[m84['UV']['UVMap'], np.zeros(len(m84['UV']['UVMap']))][t84[reg]] * 2048
ua = tri_area(U[:, 0], U[:, 1], U[:, 2]).sum(); dens = ua / wa
need = ZS['all']['areaM2'] * 1e4 * dens
DEN = {'portHullRegion': {'worldAreaM2': round(wa / 1e4, 2), 'texels': int(ua), 'texelsPerCm2': round(dens, 3), 'shareOf2K': round(ua / 2048 ** 2, 3)},
       'starboardProposedRegion': {'worldAreaM2': ZS['all']['areaM2'], 'texelsAtPortDensity': int(need), 'shareOf2K': round(need / 2048 ** 2, 3)},
       'note': 'island area only; padding (>= 8 px per island) comes on top. The frozen port page is 83 % filled and the frozen shoulder page holds no hullPaint role.'}
# ---------------------------------------------------------------- source / reuse index (paths + SHA of the current files)
def ent(path, what): p = os.path.join(G, path.replace('/', os.sep)); return {'path': path, 'sha256': sha(p) if os.path.isfile(p) else None, 'what': what}
SI = os.path.join(LAB, 'Automation', 'Evidence', 'Exterior406', 'source-index.json'); si = next(p for p in json.load(open(SI, encoding='utf-8'))['parts'] if p['id'] == 'part_02484')
INT = json.load(open(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-starboard-integration-main412.json'), encoding='utf-8'))
inst = 'Starship-Unreal-Lab/Content/Exterior408/Meshes/batch_013_part_02484.uasset'
SRCIDX = [ent('Starship-Unreal-Lab/SourceData/FBX/batch_013.fbx', 'source part_02484 (Hull_Main, Kestrel/ExteriorP2/Hull_Main), polygon order = the face indices below'),
          ent('Starship-Unreal-Lab/SourceData/import-manifest.json', 'origin %s, slots %s' % (si['originUeCm'], si['slotNames'])),
          ent(si['rawMesh']['path'], 'raw mesh of part_02484 (source-index)'),
          ent(rel(SI), 'MAIN412 source-index (ART-K01-01 parts, native assets)'),
          ent(inst, 'INSTALLED part_02484 since MAIN411 = candidate-port-section-p0 fbx/part_02484.fbx (MAIN412 integration list: %s)' % INT['existingResourcesVerified']['Content/Exterior408/Meshes/batch_013_part_02484.uasset']),
          ent(rel(os.path.join(P0, 'fbx', 'part_02484.fbx')), 'the installed mesh as FBX: slots mat_0237, mat_0239, mat_0241 (SRC) + mat_k01port (MI_K01Port, port faces only); every starboard face here is the source face (p0 checks.json: untouched faces identical)'),
          ent(rel(os.path.join(P0, 'data', 'replacement.json')), 'port package replacement / rollback list (part_02484 target uasset, slot bindings)'),
          ent(rel(os.path.join(P0, 'data', 'changed-faces.json')), 'the 2,100 port faces (source indices) - re-derived exactly by the port rule'),
          ent(rel(os.path.join(P0, 'data', 'checks.json')), 'p0 checks: faces outside the port region identical to the source'),
          ent(rel(os.path.join(ART, 'candidate-starboard-section-p0', 'data', 'replacement.json')), 'starboard package replacement list (part_02488 / part_02479 boundary parts)'),
          ent(rel(os.path.join(ART, 'candidate-starboard-section-p0', 'SHA256SUMS.txt')), 'frozen starboard package e70dc447 (images referenced below)')]
REUSE = [ent('Starship-Unreal-Lab/Content/Exterior408/Materials/M_K01_Surface.uasset', 'parent material (BaseColor / ORM parameters, no Normal input): reusable as is'),
         ent('Starship-Unreal-Lab/Content/Exterior408/Materials/MI_K01Port.uasset', 'port instance on the installed mat_k01port slot; its page has hullPaint + structure texels'),
         ent(rel(os.path.join(P0, 'textures', 'T_K01Port_BC.png')), 'port page BC (frozen, 83 % filled): mirror reuse only for faces that mirror a port face'),
         ent(rel(os.path.join(P0, 'textures', 'T_K01Port_ORM.png')), 'port page ORM (frozen; AO baked with port neighbours)'),
         ent(rel(os.path.join(ART, 'source-port', 'k2_look.json')), 'role values hullPaint #9AA49F / structure #4B5357 (byte-identical to the starboard k4_look.json)'),
         ent(rel(os.path.join(ART, 'source-port', 'k2_build.py')), 'build used for the port hull: region rule, 3 cm steps, 10 cm soft creases'),
         ent(rel(os.path.join(ART, 'source-starboard', 'k4_build.py')), 'starboard build: twists keep source normals, no face-normal fallback'),
         ent('Starship-Unreal-Lab/Content/Wayfarer/Materials/Instances/MI_mat_0237.uasset', 'installed shared HullGraphite (SRC on structure faces today)'),
         ent('Starship-Unreal-Lab/Content/Wayfarer/Materials/Instances/MI_mat_0239.uasset', 'installed shared HullPaint (SRC on paint faces today)')]
IMG = [ent(rel(os.path.join(ART, 'candidate-starboard-section-p0', 'renders', '1080', 'sb_oblique_before.png')), 'starboard whole ship, MAIN411 installed state (CPU, sbOblique): zone boxes below'),
       ent(rel(os.path.join(ART, 'candidate-starboard-section-p0', 'renders', '1080', 'sb_oblique_after.png')), 'the same camera with the starboard shoulder / cowl candidate'),
       ent(rel(os.path.join(ART, 'candidate-starboard-section-p0', 'renders', 'local', 'sb_joint_after_1280x720.png')), 'local: shoulder, cowl and aft hull joint (sbJoint, 1280x720)')]
def tally(lst, key):
    out = {}
    for e in lst:
        for n in key(e): out[n] = out.get(n, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))
BREAK = {'mustExcludeByPart': tally(excl, lambda e: e['contactsCm'].keys()),
         'pendingByReason': {'mountNoPortPrecedent': sum(1 for e in pend if e['why'].startswith('touches a mount')), 'doorSpanNotTouching': sum(1 for e in pend if e['why'].startswith('inside the door span'))},
         'pendingMountsByPart': tally([e for e in pend if e['why'].startswith('touches a mount')], lambda e: [n for n in e['contactsCm']]),
         'pendingByZone': tally(pend, lambda e: [e['zone']])}
fv = ZS['fore']['views']; av = ZS['aft']['views']
PROP = {'minimalSample': 'fore',
        'why': 'the fore zone is the starboard hull surface the normal views actually show (%.1f of %.1f m2 visible in the engineering oblique view, %.1f in the rear view); '
               'the aft zone is %.1f m2 but %.1f m2 visible (the power shoulder covers it); the door span keeps its installed material' % (fv['engOblique']['visibleAreaM2'], ZS['fore']['areaM2'],
               fv['engRear']['visibleAreaM2'], ZS['aft']['areaM2'], av['engOblique']['visibleAreaM2']),
        'region': {'part': 'part_02484', 'faces': 'faceLists.proposedFore (%d source faces)' % ZS['fore']['faces'], 'slotsNow': ZS['fore']['slots'],
                   'roles': {'mat_0239': 'hullPaint', 'mat_0237': 'structure'}, 'rolesWhy': 'the accepted port hull rule (k2_params part_02484: mat_0239 hullPaint, mat_0237 structure)'},
        'boundaries': {'aft': 'the door set: mustExclude + pendingEngineering faces keep the installed SRC material', 'fore': 'Hull_JointBacking / cockpit frames (contacts frozen, as the port)',
                       'top': 'roof and module mat_0241 (SRC, outside the rule)', 'bottom': 'underside (SRC, outside the rule)', 'inside': 'nothing: no interior / glass contact; interior parts 2-10 cm behind the shell only (no recess there)',
                       'installedPortSide': 'no shared vertex, %.0f cm apart' % J['portBoundary']['minVertexDistanceCm']},
        'materialOptions': [{'option': 'new private instance + one BC / ORM page for the starboard hull (parent M_K01_Surface, hullPaint / structure values of k2_look)', 'needs': 'an appended slot on part_02484 (5th) or an engineering binding decision; page share at the port density about %.1f %% of 2K for the fore zone' % (100 * ZS['fore']['areaM2'] * 1e4 * dens / 2048 ** 2)},
                            {'option': 'mirror the port page texels (MI_K01Port, the installed mat_k01port slot)', 'needs': 'only %.0f %% of the fore area mirrors a port face; the rest has no texels and the frozen port page (83 %%) cannot take more' % (100 * ZS['fore']['mirrorOfPortRegion']['areaShare'])}],
        'notDecidedHere': 'slot / page choice, whether the door surround or the mount faces join later, and the formal budget: engineering after the MAIN415 whole-ship captures'}
R = {'task': 'MAIN415 prep: starboard main-hull material continuation scope (read only; no mesh, texture, Unreal or save written)',
     'scanSources': J['sources'], 'rules': J['rules'], 'portRuleCheck': J['portRuleCheck'], 'views': J['views'],
     'zones': {'doorSpanXUeCm': DOOR_X, 'fore': 'centre x > %.0f (door set to the cockpit joint backing at x 655)' % DOOR_X[1], 'door': 'x %.0f..%.0f' % DOOR_X, 'aft': 'centre x < %.0f (door set to the stern)' % DOOR_X[0]},
     'summary': ZS, 'starboardHalfNotInRule': J['hull']['starboardHalfNotInRule'],
     'boundaries': {'installedPortRegion': dict(J['portBoundary'], note='no shared vertex: the roof / deck crown (SRC) lies between the two regions'),
                    'shoulder02488': {'facesTouching': sum(1 for r in F if 'part_02488' in r['contacts']), 'facesWithin10cm': sum(1 for r in F if 'part_02488' in r['near'] or 'part_02488' in r['contacts']),
                                      'facesHiddenByItEngOblique': sum(1 for r in F if r['firstOccluder']['engOblique'] == 'part_02488')},
                    'cowl02479': {'facesTouching': sum(1 for r in F if 'part_02479' in r['contacts'])},
                    'glass': J['glassParts'], 'twistCornersInRule': sum(r['twistCorners'] for r in F)},
     'partClasses': {P[k]['name'] + ' (' + k + ')': {'class': c, 'sourcePath': P[k]['sourcePath'], 'portRegionTouchedSameKind': P[k]['name'][:-1] + 'P' in port_names if P[k]['name'].endswith('_S') else None}
                     for k, c in sorted(CLS.items(), key=lambda kv: (kv[1], P[kv[0]]['name']))},
     'portRegionContacts': {P[k]['name']: n for k, n in sorted(J['portRegionContacts'].items(), key=lambda kv: -kv[1])},
     'faceLists': {'rule': sorted(r['face'] for r in F), 'proposedAll': sorted(r['face'] for r in keep), 'proposedFore': sorted(r['face'] for r in Z['fore']),
                   'proposedAft': sorted(r['face'] for r in Z['aft']), 'doorZoneNotTouching': sorted(r['face'] for r in Z['door']),
                   'indexRule': 'zero-based polygon indices of batch_013.fbx part_02484 (the installed p0 FBX holds the same faces unchanged on the SRC slots)'},
     'proposal': PROP, 'breakdown': BREAK, 'mustExclude': excl, 'pendingEngineering': pend, 'texelDensity': DEN, 'sourceIndex': SRCIDX, 'reuse': REUSE, 'images': IMG}
os.makedirs(OUT, exist_ok=True); json.dump(R, open(os.path.join(OUT, 'starboard-hull-scope.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for z in ('rule', 'all', 'fore', 'aft', 'door', 'excluded', 'pending'):
    s = ZS[z]; print('%-9s' % z, json.dumps({k: s[k] for k in s if k in ('faces', 'areaM2', 'slots', 'mirrorOfPortRegion', 'xRangeUeCm', 'zRangeUeCm', 'twistCorners')}, ensure_ascii=False))
    if 'views' in s: print('          ', json.dumps(s['views']), '| exterior contacts', json.dumps(s['exteriorContactsFrozen'], ensure_ascii=False)[:300])
print('excluded by class:', {c: sum(1 for e in excl if c in e['why']) for c in ('doorStairs', 'mechanism', 'interior')}, '| pending:', len(pend))
print('density', json.dumps(DEN))
print('K5_TABLE_OK')
