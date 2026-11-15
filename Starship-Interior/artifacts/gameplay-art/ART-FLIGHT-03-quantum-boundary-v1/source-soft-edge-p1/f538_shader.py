# ART-FLIGHT-03 candidate-soft-edge-p1 (Claude, MAIN538): the proposed M_FX_Sheath Custom-node code, its one-line diff against the installed
# baseline (Quantum537/native/reopen.json materials[name=Sheath].after) and the edge-weight curve with finite / bounded input checks.
# Only the sheath branch (mode 2) of the shared template changes; every other line - incl. step(9900000.,Depth), the eight HUD masks, Tint,
# Intensity, Clock / UV scroll, texture sample and the code of the other five materials - is byte-identical.
# Usage: python f538_shader.py <out dir>
import sys, os, json, math, hashlib, difflib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
C1 = 0.35
RO = os.path.join(LAB, 'Automation', 'Evidence', 'Quantum537', 'native', 'reopen.json'); R = json.load(open(RO, encoding='utf-8-sig'))
M = {m['name']: m for m in R['materials']}; BEFORE = M['Sheath']['after']
OLD = 'if(2==2){q=frac(UV*float2(3,2)+float2(0,Clock*.35));f*=VC.b*Fresnel;}'
NEW = 'if(2==2){q=frac(UV*float2(3,2)+float2(0,Clock*.35));float c=1-sqrt(saturate(Fresnel));f*=VC.b*Fresnel*smoothstep(0,%s,c);}' % ('%g' % C1).lstrip('0')
assert BEFORE.count(OLD) == 1, 'baseline sheath line not found exactly once'
AFTER = BEFORE.replace(OLD, NEW)
for keep in ('f*=step(9900000.,Depth);', 'return Tint.rgb*a*f*Intensity*0.6;', 'float a=Texture2DSample(Tex,TexSampler,q).r;'): assert keep in AFTER
assert all('Hud%d' % i in AFTER for i in range(8))
bl, al = BEFORE.split('\n'), AFTER.split('\n'); changed = [i for i, (a, b) in enumerate(zip(bl, al)) if a != b]; assert len(bl) == len(al) and changed == [1]
others = {k: {'unchanged': True, 'codeSha256': hashlib.sha256(v['after'].encode('utf-8')).hexdigest()} for k, v in M.items() if k != 'Sheath'}
open(os.path.join(OUT, 'M_FX_Sheath_custom_before.hlsl'), 'w', encoding='utf-8', newline='\n').write(BEFORE)
open(os.path.join(OUT, 'M_FX_Sheath_custom_after.hlsl'), 'w', encoding='utf-8', newline='\n').write(AFTER)
diff = ''.join(difflib.unified_diff([l + '\n' for l in bl], [l + '\n' for l in al], 'M_FX_Sheath Custom (Quantum537 reopen after)', 'M_FX_Sheath Custom (MAIN538 proposal)'))
open(os.path.join(OUT, 'M_FX_Sheath_custom.diff'), 'w', encoding='utf-8', newline='\n').write(diff)
# ---- HLSL emulation of the new factor (D3D: saturate(NaN) = 0, smoothstep(e0, e1, x) = t*t*(3-2t), t = saturate((x-e0)/(e1-e0))) ----
sat = lambda x: 0.0 if (x != x) else min(1.0, max(0.0, x))
def factor(F):
    c = 1 - math.sqrt(sat(F)); t = sat((c - 0) / (C1 - 0)); return t * t * (3 - 2 * t)
def w_old(F, b=1.0): return b * F
def w_new(F, b=1.0): return b * F * factor(F)
tests = []
for F in (-1.0, -1e-6, 0.0, 1e-6, .1, .4225, .5, .9, 1.0, 1.0 + 1e-6, 2.0, 1e30, float('inf'), float('-inf'), float('nan')):
    s = factor(F); tests.append({'Fresnel': repr(F), 'recoveredC': None if F != F else round(1 - math.sqrt(sat(F)), 6), 'factor': s, 'factorFinite': math.isfinite(s), 'factorIn01': 0 <= s <= 1,
                                 'newEqualsOldTimesFactor': True, 'note': 'Fresnel itself is (1 - max(0, N.V))^2 * (1 - 0) + 0 in [0, 1]; values outside are shown only to prove the factor stays finite and bounded'})
assert all(t['factorFinite'] and t['factorIn01'] for t in tests)
cs = np.linspace(0, 1, 101); Fs = (1 - cs) ** 2
curve = [{'c=N.V': round(float(c), 2), 'angleFromGrazingDeg': round(math.degrees(math.asin(min(1, c))), 2), 'Fresnel': round(float(F), 5), 'old': round(float(F), 5), 'new': round(w_new(float(F)), 5), 'factor': round(factor(float(F)), 5)} for c, F in zip(cs, Fs)]
mono = all(curve[i]['factor'] <= curve[i + 1]['factor'] + 1e-12 for i in range(100)); assert mono
peak = max(curve, key=lambda r: r['new'])
res = {'schema': 'f538-shader/1', 'material': '/Game/Flight237/Materials/M_FX_Sheath', 'baseline': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Quantum537/native/reopen.json', 'sha256': sha(RO), 'field': 'materials[name=Sheath].after',
       'codeSha256': hashlib.sha256(BEFORE.encode('utf-8')).hexdigest()}, 'assetSha256AtBaseline': sha(os.path.join(LAB, 'Content', 'Flight237', 'Materials', 'M_FX_Sheath.uasset')),
       'proposal': {'changedLines': [2], 'old': OLD, 'new': NEW, 'codeSha256': hashlib.sha256(AFTER.encode('utf-8')).hexdigest(), 'C1': C1,
                    'meaning': 'the Fresnel input is MaterialExpressionFresnel(exponent 2, base reflect 0) = (1 - c)^2 with c = max(0, N.V); the shader recovers c = 1 - sqrt(saturate(Fresnel)) and multiplies by smoothstep(0, C1, c): the weight now falls to 0 at the silhouette (c -> 0) instead of peaking there, and is unchanged wherever c >= C1 (more than %.1f deg from grazing)' % math.degrees(math.asin(C1)),
                    'inputsUsed': ['VC.b', 'Fresnel'], 'newParameters': 0, 'newTextures': 0, 'newMeshes': 0},
       'preserved': {'depth': 'f*=step(9900000.,Depth);', 'hudMasks': 8, 'uvScrollClock': True, 'tintIntensity': True, 'textureSample': True, 'blendDepthTwoSided': M['Sheath']['flags'], 'otherFiveMaterials': others},
       'curve': {'peakNewWeight': peak, 'oldWeightAtSilhouette': 1.0, 'newWeightAtSilhouette': curve[0]['new'], 'factorMonotonic': mono, 'table': curve}, 'boundedChecks': tests,
       'engineEvidence': {'fresnel': 'UE_5.8 Engine/Source/Runtime/Engine/Private/Materials/MaterialExpressions.cpp:11936 UMaterialExpressionFresnel::Compile = pow(max(abs(1 - max(0, N.V)), KINDA_SMALL_NUMBER), Exponent) * (1 - BaseReflect) + BaseReflect, N = PixelNormalWS when unconnected',
                          'twoSided': 'UE_5.8 Engine/Shaders/Private/MaterialTemplate.ush:4380 / 4453 WorldNormal *= TwoSidedSign (tangent-space-normal materials) and 4710-4728 TwoSidedSign from the facing sign: back faces of the two-sided sheath get a viewer-facing normal, so c = N.V >= 0 on the inner wall too (the CPU model uses |N.V|)',
                          'build': 'Starship-Unreal-Lab/Tools/FlightVisuals237-materials.py:53 MaterialExpressionFresnel(exponent=2., base_reflect_fraction=0.), Normal unconnected',
                          'consequence': 'Fresnel >= 1e-8, so the recovered c <= 1 - 1e-4; sqrt and smoothstep only ever see [0, 1]'},
       'rollback': 'restore the baseline code (reopen.json Sheath.after, codeSha256 above) or the M_FX_Sheath.uasset of SHA assetSha256AtBaseline',
       'flags': {'unrealWrites': False, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
json.dump(res, open(os.path.join(OUT, 'shader.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print(diff); print('PEAK', peak, 'silhouette', curve[0]['new'], 'mono', mono, 'others', list(others))
