# ART-WORLD-05 candidate-material-p1 (Claude, MAIN430): the plan as data, shared by the texture step, the Blender step and the finish step. No geometry.
GA = 'Starship-Interior/artifacts/gameplay-art/'
W05 = GA + 'ART-WORLD-05-station-interior-v1/staging-p0'
W04 = GA + 'ART-WORLD-04-outer-belt-v1/staging-p0'
WIN = GA + 'ART-WORLD-05-station-interior-v1/candidate-window-p1'
W04M = GA + 'ART-WORLD-04-outer-belt-v1/candidate-material-p1'                       # texture dependency: an author candidate, NOT accepted by engineering; replaceable
FONT = 'Starship-Interior/Assets/fonts/NotoSansSC.ttf'                               # the repository's own Chinese font (SIL Open Font License)
WALL, DARK, FLOOR, ACC = 'MI_W05_GreyWall', 'MI_W05_GreyDark', 'MI_W05_GreyFloor', 'MI_W05_GreyAccent'
FROZEN_PIECE = 'SM_W05_Pane_View'                                                     # glass: engineering-owned, untouched, keeps its slot binding
FLOOR_SET = {'bc': 'textures/T_W05_Floor_BC.png', 'n': 'textures/T_W05_Floor_N.png', 'orm': 'textures/T_W05_Floor_ORM.png', 'cmPerUvUnit': 2048,
             'uv0': 'u = 0.5 + siteX / 2048, v = siteY / 2048 (site UE cm): the worn lane in the middle of the sheet lies on the walking axis X = 0, from the pad edge to the counter; one texel is 2 cm'}
IND_SET = {'bc': W04M + '/textures/T_W04_Industrial_BC.png', 'n': W04M + '/textures/T_W04_Industrial_N.png', 'orm': W04M + '/textures/T_W04_Industrial_ORM.png', 'cmPerUvUnit': 400, 'uv0': 'the frozen 4 m box projection, unchanged'}
SIGN_ATLAS = {'png': 'textures/T_W05_SignAtlas.png', 'svg': 'signs/W05_signs.svg', 'rows': ['exit', 'services', 'supply'], 'rowHeightUv': 1.0 / 3,
              'uv0': 'the blade face (116 x 36 cm) is mapped to the TOP row; an instance shows row k by a V offset of k / 3 (image rows downwards)'}
INSTANCES = {                                                  # tint multiplies BaseColor (sRGB values, no unit); roughnessScale scales ORM.G; metallic replaces ORM.B (0..1); normal maps are DirectX
    'MI_W05P1_Floor':     {'set': 'floor', 'tintSrgb': [1.0, 1.0, 1.0], 'roughnessScale': 1.0, 'metallic': 0.0, 'normalStrength': 1.0, 'reads': 'dark non-slip deck tiles with a worn walking lane'},
    'MI_W05P1_WallPanel': {'set': 'industrial', 'tintSrgb': [0.84, 0.82, 0.76], 'roughnessScale': 1.20, 'metallic': 0.0, 'normalStrength': 0.6, 'reads': 'quiet warm-white painted panels: walls and ceilings'},
    'MI_W05P1_Structure': {'set': 'industrial', 'tintSrgb': [0.21, 0.23, 0.26], 'roughnessScale': 0.95, 'metallic': 0.5, 'normalStrength': 0.8, 'reads': 'dark structure: door frames, trims, sills, door leaves, counter tops, bench'},
    'MI_W05P1_Service':   {'set': 'industrial', 'tintSrgb': [0.24, 0.42, 0.46], 'roughnessScale': 0.85, 'metallic': 0.0, 'normalStrength': 0.6, 'reads': 'the one service colour: counter fronts, the board behind them, door leaf bands, floor dashes'}}
SIGN_INSTANCE = {'MI_W05P1_Sign': {'atlas': SIGN_ATLAS['png'], 'roughness': 0.6, 'metallic': 0.0, 'emissive': 0.0, 'perInstance': {'exit': {'vOffset': 0.0}, 'services': {'vOffset': 1.0 / 3}, 'supply': {'vOffset': 2.0 / 3}},
                                   'reads': 'three guidance blades; no light of its own (lighting is engineering-owned)'}}
UV_CHANGED = ['SM_W05_Floor_Connector', 'SM_W05_Floor_Interior', 'SM_W05_SignBlade']
LABELS = {'exit': '回船', 'services': '服务', 'supply': '补给'}


def bind(piece, slot):
    if slot == FLOOR: return 'MI_W05P1_Floor'
    if slot == DARK: return 'MI_W05P1_Structure'
    if slot == ACC: return 'MI_W05P1_Sign' if piece == 'SM_W05_SignBlade' else 'MI_W05P1_Service'
    return 'MI_W05P1_Service' if piece == 'SM_W05_Counter' else 'MI_W05P1_WallPanel'
