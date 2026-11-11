# ART-UI-16 module manufacturing staging-p1 (Claude, MAIN446): data and build step of the preview-area increment.
# Rules, messages, fixture and anchors are those of the frozen staging-p0 (read by SHA, not rebuilt): engine.js and view.js are taken from it
# byte for byte. New here: the preview parameters of the MAIN446 contract and the mesh of the frozen candidate-preview-p0, for the author drawing.
# Usage: python mf_prep.py <游戏 root> <work dir>
import sys, os, json, hashlib, math
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rd = lambda p: open(p, encoding='utf-8').read(); jl = lambda p: json.load(open(p, encoding='utf-8')); UI16 = os.path.dirname(HERE)
def frozen(name, want):
    d = os.path.join(UI16, name); assert sha(os.path.join(d, 'SHA256SUMS.txt')) == want, name
    for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(d, f.replace('/', os.sep))) == h, (name, f)
    return d
P0SHA = '98cbed8dfcf0baef9a9bf157140960d7c4852767a14e8c99203bc2ab66f3b068'; MODSHA = '5d3690135912b773f611e836814703ce71d71faa04fd4252f56efa9f94f5c0b7'; P0 = frozen('staging-p0', P0SHA); MOD = frozen('candidate-preview-p0', MODSHA)
CONP = 'Docs/ArtContracts/ART-UI-16-preview-main446.json'; CON = jl(os.path.join(LAB, *CONP.split('/'))); R = CON['rendering']
assert (R['width'], R['height'], R['maxDirtyHz'], R['continuousCapture']) == (512, 384, 20, False) and CON['input'][0] == 'left drag orbit; pitch clamped -70..70' and CON['input'][1] == 'wheel zoom 0.7..2.5; no global input' and CON['gameplay'] == 'MAIN445 unchanged; preview never submits a transaction', 'the contract changed: read it again'
D = jl(os.path.join(P0, 'manufacturing.json')); MAN = jl(os.path.join(MOD, 'manifest.json')); MESH = jl(os.path.join(MOD, 'data', 'preview-mesh.json')); B = MAN['boundsCm']
D['task'] = 'ART-UI-16 module manufacturing staging-p1 (MAIN446 preview area)'; D['previous'] = {'package': 'ART-UI-16-module-manufacturing-v1/staging-p0', 'sha256': P0SHA, 'reused': 'rules stand-in engine.js, view.js, messages, fixture, anchors: unchanged'}
D['previewContract'] = {'path': 'Starship-Unreal-Lab/' + CONP, 'sha256': sha(os.path.join(LAB, *CONP.split('/')))}
D['model'] = {'package': 'ART-UI-16-module-manufacturing-v1/candidate-preview-p0', 'sha256': MODSHA, 'name': MAN['model']['name'], 'expectedAssetPath': MAN['model']['expectedAssetPath'], 'triangles': MAN['model']['triangles'], 'boundsCm': B, 'material': MAN['materials'][0]['nativePath']}
D['preview'] = {'size': [R['width'], R['height']], 'pitch': [-70, 70], 'zoom': [0.7, 2.5], 'maxHz': R['maxDirtyHz'], 'continuous': False, 'fromContract': ['size', 'pitch', 'zoom', 'maxHz', 'continuous'],
                'authorDrawing': {'zoomStep': 1.1, 'degPerUnit': 0.4, 'fit': 0.42, 'start': {'yaw': 35, 'pitch': 20}, 'note': 'only for the sample drawing; engineering chooses its own camera and sensitivity'}, 'missingText': '模型暂不可用', 'hint': '拖动旋转 · 滚轮缩放'}
for k, v in D['preview']['authorDrawing'].items():
    if k != 'note': D['preview'][k] = v
D['preview']['colour'] = [round(255 * c) for c in MAN['materials'][0]['colorSrgb']]
D['mesh'] = {'vertices': MESH['vertices'], 'triangles': MESH['triangles'], 'radius': round(math.sqrt(sum(max(abs(B['min'][i]), abs(B['max'][i])) ** 2 for i in range(3))), 3), 'facing': 1}
ENG = rd(os.path.join(P0, 'engine.js')); VIEW = rd(os.path.join(P0, 'view.js'))
os.makedirs(W, exist_ok=True); json.dump({k: v for k, v in D.items() if k != 'mesh'}, open(os.path.join(W, 'manufacturing.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
T = rd(os.path.join(HERE, 'manufacturing.template.html'))
for mk, v in (('/*@ENGINE@*/', ENG), ('/*@VIEW@*/', VIEW), ('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False, separators=(',', ':')))): assert T.count(mk) == 1, mk; T = T.replace(mk, v)
open(os.path.join(W, 'manufacturing-sample.html'), 'w', encoding='utf-8', newline='\n').write(T)
print('MF_PREP p1 | p0 and model packages verified | mesh', len(MESH['vertices']), 'vertices', len(MESH['triangles']), 'triangles | radius', D['mesh']['radius'], '| html', len(T))
