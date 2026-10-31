# ART-COMBAT-01-P0 (Claude): the one place where a shot becomes a UI-04 state - the frozen UI-04 fix2 reference model (enc_model.py) is fed
# the beat's UI-04 state id, the shot's view, the projected target (on / off / behind, centre, size, runtime distance text) and the beat's
# SYNTHETIC IF-35 payloads; the model alone decides what the HUD and the world cues show. Used by c01_prep.py and c01_hud.py.
import os, sys


def load_model(root, pkg):
    src = os.path.join(root, pkg['UI04-fix2'], 'source')
    if src not in sys.path:
        sys.path.insert(1, src)
    import enc_model as M
    return M, src


def build_state(M, b, view, proj, escape=None):
    """b: scenario beat; proj: {'screen', 'centrePx', 'bboxPx'} at 1920x1080 (= Slate units)"""
    over = {'view': view, 'enc': {'target': {'screen': proj['screen'], 'projectedCentre': {'x': float(proj['centrePx'][0]), 'y': float(proj['centrePx'][1])},
                                             'projectedSize': {'x': float(proj['bboxPx']['x']), 'y': float(proj['bboxPx']['y'])},
                                             'behind': proj['screen'] == 'behind', 'distanceText': b['distanceText']}, 'fx': b['if35'],
                                  'components': None}}                  # no component damage is synthesised here: unknown, not the R2 sample's isolated drive
    if b['uiState'] == 'A8':                                             # A8 has no events of its own: the beat's threat event
        over['events'] = [{'id': {'epoch': 'E1', 'sequence': 2}, 'kind': 'threat', 'args': {}, 'time': 12.0}]
    s = M.state(b['uiState'], **over)
    if escape:
        s['enc']['escape'].update(escape)
    return s
