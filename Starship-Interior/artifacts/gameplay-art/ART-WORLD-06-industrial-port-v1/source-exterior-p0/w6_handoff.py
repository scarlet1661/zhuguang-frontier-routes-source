# MAIN495 (Claude): the batch index ART-WORLD-06-industrial-port-v1/handoff-main495.json - source -> candidate, path / SHA, reuse, rollback source,
# open engineering items, cleanup record. Reads the frozen packages only. Usage: python w6_handoff.py <freed bytes> <commit0> <commit1> <commit2> <commit3> <commit4>
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); W6 = os.path.dirname(HERE); GA = os.path.dirname(W6); GAME = os.path.dirname(os.path.dirname(os.path.dirname(GA)))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8')); rel = lambda p: os.path.relpath(p, GAME).replace('\\', '/')
FREED = int(sys.argv[1]); C0, C1, C2, C3, C4 = sys.argv[2:7]
def pkg(p): return {'path': rel(p), 'sha256sums': sha(os.path.join(p, 'SHA256SUMS.txt')), 'files': sum(1 for _ in open(os.path.join(p, 'SHA256SUMS.txt'), encoding='utf-8')) + 1}
P0 = os.path.join(GA, 'ART-MODULE-02-jump-core-v1', 'candidate-preview-p0'); P1 = os.path.join(W6, 'candidate-exterior-p0'); P2 = os.path.join(W6, 'props-p0'); P3 = os.path.join(W6, 'interior-proposal-p0'); P4 = os.path.join(GA, 'ART-UI-14-quantum-chain-v1', 'work-interstellar-p0')
B1 = jl(os.path.join(P1, 'data', 'bindings.json')); PR = jl(os.path.join(P2, 'data', 'props.json')); IP = jl(os.path.join(P3, 'data', 'proposal.json')); FL = jl(os.path.join(P4, 'fields.json'))
CON = os.path.join(GAME, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-WORLD-06-claude-batch-main495.json')
H = {'schema': 'main495-handoff/1', 'task': 'MAIN495', 'author': 'Claude', 'contract': {'path': rel(CON), 'sha256': sha(CON)}, 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'items': [
 {'id': '0', 'title': 'MAIN493 jump core closed', 'package': pkg(P0), 'commit': C0, 'action': 'already frozen (13/13, two attempts used): registered only, nothing redone',
  'pending': ['engineering import and binding of SM_JumpCore', 'preview hookup in WayfarerManufacturing446.inl (jump product is text-only today)']},
 {'id': '1', 'title': 'industrial port exterior variants', 'package': pkg(P1), 'commit': C1,
  'sourceToCandidate': {k: {'source': v['source'], 'sourceSha256': v['sourceSha256'], 'candidate': v['fbx'], 'sha256': v['sha256'], 'replacesInIndustrialPortOnly': v['replacesInIndustrialPortOnly']} for k, v in B1['meshes'].items()},
  'reuse': ['installed parent /Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior (unchanged)', 'shared MI_W04_GreyGlass for glass slots (unchanged)', 'WORLD-04 staging-p0 assembly / camera / sun for the CPU views'],
  'rollback': 'data/rollback.json: point the 8 industrial_exchange rows back at /Game/World428/Placed (uasset SHAs listed), delete the private assets', 'pending': [B1['engineeringGap'], 'import 6 meshes + 3 textures + 2 MIs, capture approach / berth in engine']},
 {'id': '2', 'title': 'industrial props', 'package': pkg(P2), 'commit': C2, 'candidates': {n: {l: v['lods'][l]['sha256'] for l in '012'} for n, v in PR['props'].items()}, 'reuse': [s['material'] for s in PR['slots']],
  'reuseSearch': PR['reuseSearch'], 'rollback': 'new standalone assets: not placed anywhere, nothing to roll back', 'pending': ['import, collision decision and placement (not placed by the author)']},
 {'id': '3', 'title': 'industrial port trade-area greybox proposal', 'package': pkg(P3), 'commit': C3, 'reused': sum(1 for r in IP['pieces'] if r['status'] == 'reuse'), 'omitted': IP['omitted'], 'newPieces': {k: v['triangles'] for k, v in IP['newPieces'].items()},
  'rollback': 'proposal data only; the installed Station434 assembly is untouched (SHA in data/proposal.json)', 'pending': ['W06-I3-01 observation view blocked by the window-less shell at the industrial port', 'interior root for industrial_exchange (runtime loads outer_hub only)', 'door hookup confirmation']},
 {'id': '4', 'title': 'interstellar UI increment', 'package': pkg(P4), 'commit': C4, 'fields': len(FL['fields']), 'gaps': [g['id'] + ' ' + g['what'] for g in FL['gaps']],
  'rollback': 'work package only; nothing installed', 'pending': ['G1 / G2 snapshot flags or HUD guard access', 'P1 / P2 instrument label and distance (text-only changes in WayfarerInstrument225.h)']}],
 'cleanup': {'deleted': [{'path': 'scratchpad/' + d, 'why': w} for d, w in (('w6work', 'item 1 work: UV arrays, logs, .blend1, whole-site preview scene (regenerable by i6_render.py); FBX / textures / views copied into candidate-exterior-p0'),
                                                                                 ('w6props', 'item 2 work: FBX / views / blend copied into props-p0; .blend1 backup'), ('w6int', 'item 3 work: copied into interior-proposal-p0'), ('uiwork', 'item 4 work: copied into work-interstellar-p0'))],
             'freedBytes': FREED, 'kept': 'editable sources, final candidates, all frozen packages, Unity, saves and other people\'s uncommitted work; scratchpad folders of other tasks untouched'},
 'notCopied': 'no old package, native image, shared texture or full scene was copied as a backup'}
json.dump(H, open(os.path.join(W6, 'handoff-main495.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('HANDOFF_OK', sha(os.path.join(W6, 'handoff-main495.json')))
