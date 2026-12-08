# ART-UI-01: shared loading of the spec, fonts and reused icons (read only, resolved by path + SHA-256).
import os, json, hashlib
import ui_dl as D

GA = 'Starship-Interior/artifacts/gameplay-art'
HUD = 'Starship-Interior/artifacts/freight-art-v132/staging/hud'
HUD_ICONS = ['route', 'speed', 'location', 'objective', 'pause', 'error', 'warning', 'ok', 'info', 'cargo', 'cold', 'power', 'repair', 'ship', 'seat', 'enter', 'map', 'journal']
GP007 = ['dmg_propulsion_normal', 'dmg_propulsion_degraded', 'dmg_propulsion_isolated', 'dmg_cooling_normal', 'dmg_cooling_degraded', 'dmg_cooling_failed']


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def load(src_dir, root):
    spec = json.load(open(os.path.join(src_dir, 'ui_spec.json'), encoding='utf-8'))
    D.set_fonts(os.path.join(root, spec['fonts']['dir']), {k: spec['fonts'][k] for k in ('regular', 'medium', 'bold')})
    icons, reused = {}, []
    for n in HUD_ICONS:
        rel = '%s/assets/icons/48/%s.png' % (HUD, n)
        p = os.path.join(root, rel)
        icons[n] = p
        reused.append({'key': n, 'kind': 'hud-icon', 'path': rel, 'sha256': sha(p), 'runtimeBrush': 'icon_' + n})
    idx_rel = '%s/ART-GP-007-interceptor-concept-r3/staging/data/icon-composite-r3.json' % GA
    idx = json.load(open(os.path.join(root, idx_rel), encoding='utf-8'))
    layers = {'r1': 'ART-GP-007-interceptor-concept/staging', 'r2': 'ART-GP-007-interceptor-concept-r2/staging', 'r3': 'ART-GP-007-interceptor-concept-r3/staging'}
    for n in GP007:
        key = 'icons/48/%s.png' % n
        ent = idx['files'][key]
        rel = '%s/%s/%s' % (GA, layers[ent['layer']], key)
        p = os.path.join(root, rel)
        h = sha(p)
        if h != ent['sha256']:
            raise SystemExit('GP007 icon hash mismatch: ' + rel)
        icons[n] = p
        reused.append({'key': n, 'kind': 'gp007-icon', 'layer': ent['layer'], 'path': rel, 'sha256': h, 'indexEntry': key})
    return spec, icons, reused, {'gp007Index': {'path': idx_rel, 'sha256': sha(os.path.join(root, idx_rel))}}
