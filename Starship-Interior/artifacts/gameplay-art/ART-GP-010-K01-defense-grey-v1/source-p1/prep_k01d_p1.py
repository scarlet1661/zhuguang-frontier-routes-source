# ART-GP-010 formal-resource preparation (Claude, 2026-10-30, after the P0 freeze): organises the frozen P0 greybox into a part / material-role /
# interface / pending-items inventory for the formal turret. Read only on every input (frozen staging-p0 by SHA, K-01 import materials, the
# MAIN241 encounter contract, GP008 combat feedback, Codex engineering data). No geometry is changed or refined here; structures that depend on
# unresolved engineering (D5 heat, D7 load / service, cables, actuators, final firing arc) are listed as held, not redesigned.
# Usage: python prep_k01d_p1.py <游戏 root> <out dir>
import sys, os, json, hashlib, importlib.util
ROOT, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
GA = 'Starship-Interior/artifacts/gameplay-art/'
P0 = GA + 'ART-GP-010-K01-defense-grey-v1/staging-p0'
P0_SUMS = 'fa12e7e6da6d1b59d40d1e9bf28aa20a7b8ee94afe8b7f4a4acea02441ac9c96'
IMPORT = 'Starship-Unreal-Lab/SourceData/import-manifest.json'
ENC = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-04-encounter-guidance-main241.json'
K01C = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-010-K01-defense-grey-main244.json'
ENG = 'Starship-Unreal-Lab/Automation/Evidence/TransitR3-20261026/engineering-data.json'
GP008 = GA + 'ART-GP-008-combat-feedback-v1/staging-p1'


def sha(p):
    h = hashlib.sha256()
    with open(os.path.join(ROOT, p), 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def J(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


assert sha(P0 + '/SHA256SUMS.txt') == P0_SUMS, 'staging-p0 changed'
bad = [l[66:] for l in open(os.path.join(ROOT, P0, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines() if l.strip() and sha(P0 + '/' + l[66:]) != l[:64]]
assert not bad, ('staging-p0 file changed', bad[:3])
spec = importlib.util.spec_from_file_location('k01d_design_p0', os.path.join(ROOT, P0, 'source', 'k01d_design.py'))
D = importlib.util.module_from_spec(spec); sys.dont_write_bytecode = True; spec.loader.exec_module(D)
ASM, JNT, MKR, COL, SITES, MOT = (J(P0 + '/data/' + f) for f in ('assembly.json', 'joints.json', 'markers.json', 'collision-proposal.json', 'sites.json', 'motion.json'))
SRC = {k: {'path': v, 'sha256': sha(v)} for k, v in (('p0Sums', P0 + '/SHA256SUMS.txt'), ('importManifest', IMPORT), ('encounterContract', ENC), ('k01Contract', K01C),
                                                       ('engineering', ENG), ('gp008Sums', GP008 + '/SHA256SUMS.txt'))}
# ---------------------------------------------------------------- existing K-01 exterior materials (Wayfarer/Industrial Finish), by name
IMM = {m['name']: m for m in J(IMPORT)['materials']}
def kmat(name):
    m = IMM[name]; c = m['color']
    return {'name': name, 'importId': m['id'], 'shader': m['shader'], 'baseColor': [round(c['r'], 3), round(c['g'], 3), round(c['b'], 3)],
            'metallic': round(m['metallic'], 3), 'roughness': round(m['roughness'], 3)}
ROLES = {
    'armour': {'meaning': 'visible painted armour faces', 'k01Material': kmat('HullPaint')},
    'structure': {'meaning': 'adapter / brackets / structural dark finish, as the spine rail and roof trim it sits on', 'k01Material': kmat('HullGraphite')},
    'machined': {'meaning': 'bearing, trunnions, barrels: machined metal', 'k01Material': kmat('TrimSteel')},
    'recess': {'meaning': 'bores, seals, recesses, rubber pad; P0 keeps M_K01Def_Dark until Codex names an existing K-01 dark material', 'k01Material': None,
               'p0Material': 'M_K01Def_Dark'},
    'hazard': {'meaning': 'pinch-zone / muzzle-danger markings (decal or trim strip later, no geometry now)', 'k01Material': kmat('SafetyOrange')}}
# ---------------------------------------------------------------- parts and shells: material role and refinement status
HOLD = {'D7': 'load path / mounting structure / service access (engineering-data D7 = null)', 'D5': 'thermal / plume keep-out (D5 = null)',
        'cable': 'power + data path, cable wrap or slip ring through the yaw axis (undefined)', 'actuator': 'yaw / arm / pitch drives and their housings (undefined)',
        'feed': 'ammunition / energy feed path (undefined, needs combat design)', 'arc': 'final aiming limits / firing arc (not given; P0 limits are prototype)',
        'calibre': 'barrel length / calibre (follows combat numbers, not defined)'}
SHELL = {
    'plinth': ('structure', ['D7'], 'site adapter; underside follows the current roof +1 cm; plate thickness and fixings follow the load path'),
    'race': ('machined', ['D7', 'cable'], 'slewing-ring outer race; bolt circle and ring size follow the load path; inner wall (recess) is the cable opening'),
    'drum': ('armour', ['cable', 'actuator'], 'turntable; the yaw drive and cable wrap sit inside; seal band = recess'),
    'bracket_port': ('structure', ['actuator'], 'arm hinge bracket with the arm drive'), 'bracket_stbd': ('structure', ['actuator'], 'arm hinge bracket with the arm drive'),
    'barrel_rest': ('structure', [], 'stow rest; pad face = recess (rubber)'),
    'arm_port': ('armour', ['actuator', 'cable'], 'elevating arm; cable run to the carrier'), 'arm_stbd': ('armour', ['actuator', 'cable'], 'elevating arm'),
    'cradle': ('armour', ['actuator', 'feed', 'cable'], 'pitch cradle; pitch drive and feed entry'),
    'trunnion_port': ('machined', ['actuator'], 'trunnion stub; end cap = recess'), 'trunnion_stbd': ('machined', ['actuator'], 'trunnion stub; end cap = recess'),
    'barrel_port': ('machined', ['calibre', 'arc'], 'barrel with collar and brake; bore = recess'), 'barrel_stbd': ('machined', ['calibre', 'arc'], 'barrel with collar and brake; bore = recess')}
PARTS = D.parts()
rows = []
for p in ASM['parts']:
    pid = p['partId']; shells = PARTS[pid]
    for s in shells:
        role, hold, note = SHELL[s.name]
        tris = len(D.tris_of(s.F)); dark = sum(len(f) - 2 for f, m in zip(s.F, s.M) if m == 1)
        rows.append({'part': pid, 'shell': s.name, 'parent': p['parent'], 'p0Triangles': tris, 'p0DarkTriangles': dark, 'role': role,
                     'secondaryRoles': (['recess'] if dark else []) + (['hazard'] if s.name.startswith(('arm', 'bracket')) else []),
                     'refinement': 'held until engineering' if hold else 'material / bevel only after the interfaces are confirmed',
                     'heldBy': hold, 'note': note})
held = sorted({h for r in rows for h in r['heldBy']})
PM = {'schema': 'k01def-p1-prep-parts/1', 'status': 'preparation only: no geometry changed; formal art waits for the Codex P0 receipt and the engineering items',
      'sources': SRC, 'materialRoles': ROLES,
      'materialPlan': {'recommendation': 'reuse the K-01 exterior material instances (Wayfarer/Industrial Finish: HullPaint, HullGraphite, TrimSteel, SafetyOrange) so the turret '
                                         'matches the hull; one more dark slot for bores / seals; no new texture set unless Codex asks for one',
                       'alternative': 'one dedicated 2048 texture set (BaseColor / Normal DX / ORM) like the robot P1, if the formal contract wants baked wear',
                       'slotsIfReused': 4, 'hazardAs': 'decal or trim strip on SafetyOrange, so it does not add a geometry slot',
                       'decisionOwner': 'Codex (formal contract): slot limit, reuse vs. texture set'},
      'parts': rows, 'heldItems': {h: HOLD[h] for h in held},
      'triangles': {'p0PerSite': ASM['budgets']['trianglesPerSiteAssembly'], 'p0Limit': ASM['budgets']['limit'], 'formalLimit': None}}
# ---------------------------------------------------------------- existing interfaces
enc = {i['id']: i for i in J(ENC)['interfaces']}
gp8 = [l.split('\t')[0] for l in open(os.path.join(ROOT, GP008, 'FILELIST.txt'), encoding='utf-8').read().splitlines() if 'muzzle' in l or 'tracer' in l]
IF = {'schema': 'k01def-p1-prep-interfaces/1', 'sources': SRC,
      'artInterfacesP0': {
          'assembly': {'file': P0 + '/data/assembly.json', 'root': ASM['root'], 'parts': [(p['partId'], p['parent'], p['translationCm']) for p in ASM['parts']],
                       'coordinates': ASM['coordinates']['localVsShip'], 'keepStable': 'part ids, parents, pivots, ready pose = identity'},
          'joints': {'file': P0 + '/data/joints.json', 'joints': [(j['jointId'], j['type'], j.get('axis'), j.get('limitsDeg'), j.get('positiveSense')) for j in JNT['joints']],
                     'stow': JNT['stow']['variable'], 'keepStable': 'axes, senses, S meaning (0 deployed, 1 stowed); limits are prototype'},
          'markers': {'file': P0 + '/data/markers.json', 'names': sorted(MKR['markers']), 'muzzleLocal': {k: MKR['markers'][k]['localPositionCm'] for k in ('muzzle_l', 'muzzle_r')},
                      'keepStable': 'names and the barrel frame (+X along the barrel); positions move with barrel length (calibre item)'},
          'collision': {'file': P0 + '/data/collision-proposal.json', 'shapes': [(s['id'], s['owner'], s['shape']) for s in COL['shapes']],
                        'keepStable': 'one proposal per moving part, following its owner'},
          'sites': {k: {'originUeCm': v['originUeCm'], 'mountingPlaneZCm': v['mountingPlaneZCm']} for k, v in SITES.items()}},
      'runtimeInterfaces': {
          'IF-27 encounter.response': {'fields': enc['IF-27']['fields'], 'relevance': 'intent "defend" / command encounter:defend is the only existing self-defence input; '
                                       'it does not say when the turret deploys or where it aims', 'implemented': enc['IF-27']['implemented']},
          'IF-29 encounter.components.weapon': {'states': enc['IF-29']['fields']['weapon'], 'relevance': 'candidate driver for a damaged / isolated turret look; unknown = null, never normal',
                                                'implemented': enc['IF-29']['implemented']},
          'IF-35 encounter.fx': {'kinds': list(enc['IF-35']['fields']), 'payload': enc['IF-35']['eventPayload'],
                                 'relevance': 'covers enemy fire, own hits and target disabled; there is no own-turret fire kind', 'implemented': enc['IF-35']['implemented']},
          'GP008 combat feedback': {'files': gp8, 'relevance': 'existing muzzle / tracer flip-books; could be placed at muzzle_l / muzzle_r once an own-fire event exists; '
                                                                'GP008 stays Enabled=false until engineering enables it'}},
      'gaps': [{'id': 'G1', 'what': 'turret state for the runtime: S, yaw, pitch (or aim target) with hold / pause semantics like IF-32', 'owner': 'Codex contract'},
               {'id': 'G2', 'what': 'own-turret fire event (IF-35 has no kind for it) with sourceActorId + muzzle marker id', 'owner': 'Codex contract'},
               {'id': 'G3', 'what': 'which site (T1 / T2) and whether a stowed turret blocks anything in normal play (orbit camera, boarding)', 'owner': 'design decision'},
               {'id': 'G4', 'what': 'formal limits: triangles, material slots, LOD count, collision profile / channel', 'owner': 'Codex contract'},
               {'id': 'G5', 'what': 'door / stairs / freight-lift moving envelopes (P0 compared static geometry only)', 'owner': 'Codex engineering check'}]}
# ---------------------------------------------------------------- pending engineering items (do not refine affected structure before these)
PEND = {'schema': 'k01def-p1-prep-pending/1', 'rule': 'until each item has an engineering conclusion, the listed shells keep their P0 geometry; only names, material roles and '
                                                      'documentation may change',
        'items': [{'id': h, 'what': HOLD[h], 'affects': sorted({r['shell'] for r in rows if h in r['heldBy']}),
                   'p0Evidence': {'D7': 'plinth 1.0-5.4 cm (T1) / 1.2-6.6 cm (T2) over the roof; corridor ceiling 23.4 cm under the T1 plinth',
                                  'D5': 'no thermal data; sightline hint only (T1 -2.8 deg at az 174, T2 -6.7 deg at az 346), not a firing arc',
                                  'arc': 'prototype limits yaw +-175, elevation -5..75; T1 antenna 9.3 cm at yaw -67.5 / el -5',
                                  'cable': 'yaw +-175 assumes a cable wrap (no slip ring)', 'actuator': 'no drive volumes modelled',
                                  'feed': 'no feed path modelled', 'calibre': 'barrels 180 cm from the trunnion, P0 assumption from GP007'}.get(h)} for h in held]}
PEND['items'].append({'id': 'D5', 'what': HOLD['D5'], 'affects': ['site choice T1 / T2', 'all exterior shells (finish / heat shielding)'],
                      'p0Evidence': 'engineering-data D5 = null; T1 sits 10 m ahead of the aft radiators, T2 6 m; no plume cone assumed'})
for name, obj in (('parts-materials.json', PM), ('interfaces.json', IF), ('pending.json', PEND)):
    json.dump(obj, open(os.path.join(OUT, name), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('K01D_P1_PREP_OK shells', len(rows), 'held items', held, flush=True)
