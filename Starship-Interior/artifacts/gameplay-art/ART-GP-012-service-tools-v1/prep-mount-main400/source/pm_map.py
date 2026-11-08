# ART-GP-012 MAIN400 backup (Claude): Unreal integration map for the frozen GP-012 staging-p0, file by file, by path + SHA (nothing copied).
# Every SHA is recomputed from the work tree and compared with the package SHA256SUMS. Facts come from the package's own data / reports;
# the lid sign in FRotator terms was read from UE 5.8 RotationTranslationMatrix.h (row vectors: +Y -> (0, cos R, -sin R) for Roll R).
# Usage: python pm_map.py <GP-012 staging-p0 dir> <mount-check.json> <MAIN400 review json> <out dir>
import sys, os, json, hashlib
PKG, MC, REV, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(*p): return json.load(open(os.path.join(*p), encoding='utf-8'))
SUMS = {l.split('  ', 1)[1]: l.split('  ', 1)[0] for l in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines() if l.strip()}
def ref(rel):
    p = os.path.join(PKG, rel.replace('/', os.sep)); h = sha(p); return {'path': rel, 'sha256': h, 'matchesPackageSums': SUMS.get(rel) == h}
A, MB, DS, FC, DB, TJ = jl(PKG, 'data', 'assembly.json'), jl(PKG, 'data', 'material-bindings.json'), jl(PKG, 'data', 'display-surface.json'), \
    jl(PKG, 'reports', 'geometry-fbx-check.json'), jl(PKG, 'reports', 'dimensions-budgets.json'), jl(PKG, 'textures', 'textures.json')
MCJ = json.load(open(MC, encoding='utf-8')); rec = MCJ['candidates']['B_front']['poseUE']
ASSET = {'case_base': 'SM_ServiceTools_CaseBase', 'case_lid': 'SM_ServiceTools_CaseLid', 'diagnostic': 'SM_ServiceTools_Diagnostic', 'insulated_tool': 'SM_ServiceTools_InsulatedTool'}
SL = [s['name'] for s in MB['slots']]
meshes = []
for p, an in ASSET.items():
    lods = []
    for L in range(3):
        f = FC['files']['LOD%d/%s' % (L, p)]; st = f['slotTriangles']
        lods.append(dict(ref(f['fbx']), lod=L, triangles=f['triangles'], slotTriangles={SL[0]: st[0], SL[1]: st[1]}, materialsInFile=f['materials'],
                         boundsUE=f['boundsUE'], checkFail=f['fail']))
    used = [SL[i] for i in range(2) if any(l['slotTriangles'][SL[i]] for l in lods)]
    meshes.append({'part': p, 'ueStaticMesh': an, 'pivot': A['parts'][p]['pivot'], 'lods': lods, 'slotsUsed': used,
                   'slotNote': None if len(used) == 2 else 'FBX lists both slots; %s has 0 triangles in all three LODs - if the importer drops the empty slot, bind the remaining section by name' % SL[0]})
tex = []
UE_TEX = {'BaseColor': {'sRGB': True, 'compression': 'Default (BC1)', 'note': 'colour, no alpha'},
          'Normal': {'sRGB': False, 'compression': 'Normalmap (BC5)', 'flipGreenChannel': False, 'note': 'DirectX tangent normal = UE convention; flat 128/128/255 in this candidate'},
          'ORM': {'sRGB': False, 'compression': 'Masks', 'note': 'R = AO (constant 1, not baked), G = Roughness, B = Metallic'}}
for k, fn in TJ['files'].items(): tex.append(dict(ref('textures/' + fn), map=k, size=TJ['size'], ue=UE_TEX[k]))
H = A['parts']['case_lid']['hinge']
M = {'id': 'GP-012 Unreal integration map (MAIN400 backup)', 'package': {'dir': PKG, 'sha256sumsFile': ref('SHA256SUMS.txt'), 'commit': 'd5bca658', 'review': {'path': REV, 'sha256': sha(REV)}},
     'installed': False, 'unrealVerified': False, 'gpuVerified': False,
     'convention': {'fbxNodes': 'every model node Lcl Rotation (0,0,180), UnitScaleFactor 1 - the export convention of the installed GP-011 SM_RepairKit (/Game/Locker331)',
                    'toUnrealLocal': A['conversion']['toUnreal'], 'importUniformScale': 1.0, 'extraRotation': 'none',
                    'witness': {p: {k: {'fileRaw': v['raw'], 'ueLocal': v['ue']} for k, v in FC['witness'][p].items()} for p in ASSET},
                    'checkAfterImport': '+X: diagnostic lens tip x 17.925 / pliers tip x 16.4; +Y: case handle and latches y +11.92, hinge knuckles y -11.98; +Z: lid ribs z 3.27 (lid local)'},
     'meshes': meshes,
     'slots': [{'index': i, 'name': n, 'usedBy': [m['ueStaticMesh'] for m in meshes if n in m['slotsUsed']]} for i, n in enumerate(SL)],
     'materials': {'bothSlotsSampleTheSameTextures': True, 'blend': 'Opaque', 'twoSided': False, 'zones': MB['zones']},
     'textures': tex,
     'lid': {'parent': ASSET['case_base'], 'relativeLocationCm': H['axisPointBase'], 'axis': 'local +X', 'closedDeg': H['closedDeg'], 'safeOpenDeg': H['safeOpenDeg'],
             'ueRelativeRotation': 'FRotator(Pitch 0, Yaw 0, Roll -theta), theta in [0, 105]: Roll -105 = fully open',
             'signSource': 'UE_5.8 Engine/Source/Runtime/Core/Public/Math/RotationTranslationMatrix.h: M[1][2] = -SR*CP, row-vector transform -> +Y goes to (0, cos R, -sin R); the front (+Y) edge rises for negative Roll',
             'witnessFrontTopEdgeCaseLocal': H['witnessFrontTopEdge']},
     'tools': {k: {'parent': ASSET['case_base'], 'packedRelativeCm': A['parts'][k]['packed']['translation'], 'removedRelativeCm': A['parts'][k]['removed']['translation'],
                   'rotation': 'none'} for k in ('diagnostic', 'insulated_tool')},
     'display': {'mesh': ASSET['diagnostic'], 'slot': DS['slot'], 'uv0RectUE_vDown': DS['uv']['ueUV_vDown'], 'uv0RectFbx_vUp': DS['uv']['fbxUV_vUp'], 'tilePx': DS['uv']['tilePx'],
                 'surfaceLocal': DS['surfaceLocal'], 'screenAxes': DS['screenAxes'], 'fbxFaceRange': DS['faceRange'],
                 'note': 'UE regroups triangles by section on import, so FBX face indices are not UE triangle indices: find the display by its UV0 rect inside the Detail section and the local +Z normal. The texture there is plain dark glass - no digits, price or text.'},
     'collision': 'no collision in the FBX (0 new collision assets): import without auto-generated collision; any pawn blocker is an engineering choice (cf. GP-011 Locker331 Body box)',
     'placementCandidate': {'source': 'prep-mount-main400 (this package)', 'actorRoot': ASSET['case_base'], 'locationUE': [rec['x'], rec['y'], rec['z']], 'rotationUE': 'FRotator(Pitch 0, Yaw %g, Roll 0)' % rec['yawDeg'], 'scale': 1.0},
     'rollbackToNotInstalled': {'newAssetsOnly': [m['ueStaticMesh'] for m in meshes] + SL + ['T_ServiceTools_' + k for k in TJ['files']],
                                'overwritesExisting': [], 'steps': ['remove the placed actor / components', 'delete the new assets above', 'if the actor was saved into WayfarerPlay.umap, restore the pre-install map backup (as Inset333 kept original-map)'],
                                'packageFiles': 'unchanged (staging-p0 is frozen)'},
     'suggestedLodScreenSize': {'LOD1': 0.25, 'LOD2': 0.10, 'status': 'suggestion only; 3 m CPU preview showed LOD2 indistinguishable from LOD0'}}
bad = [l['path'] for m in meshes for l in m['lods'] if not l['matchesPackageSums'] or l['checkFail']] + [t['path'] for t in tex if not t['matchesPackageSums']]
M['allReferencedFilesMatchPackageSums'] = not bad; M['mismatches'] = bad
json.dump(M, open(os.path.join(OUT, 'gp012-unreal-mapping.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('PM_MAP', 'OK' if not bad else 'MISMATCH', len(meshes), 'meshes', sum(len(m['lods']) for m in meshes), 'fbx', len(tex), 'textures', bad[:5])
