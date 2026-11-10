# ART-WORLD-04 outer belt P0 (Claude, MAIN425): the three sites as data. All numbers are site-local Unreal centimetres (+X ship forward, +Y right, +Z up,
# origin = docked ship origin); the engineering pad top is Z -165. Nothing here may enter the contract's keep-clear boxes (approach X +-50000, Y +-4500,
# Z -500..3500; pad X +-7000, Y +-6000, Z -185..3500): the facilities sit beyond Y = +-6000 and the apron decks stay under Z -185.
#   unique piece   built at its place, vertices relative to its pivot; one instance (identity turn)
#   shared piece   built at its own origin, placed several times (turn = numeric matrix on UE coordinates, uniform scale)
#   reuse          a frozen WORLD-02 P1 unit (LOD2 file), placed with location + turn; nothing of it is copied or re-exported
# Sink rule: parts that rest on another solid start 10-20 cm inside it, so no two faces share a plane.
import numpy as np
from w04_kit import Piece, turn, rot

STR, DRK = 'MI_W04_GreyStructure', 'MI_W04_GreyDark'
ACC = {'outer_hub': 'MI_W04_GreyGlass', 'belt_mine': 'MI_W04_GreyRock', 'silent_relay': 'MI_W04_GreyPanel'}
GREY = {'MI_W04_GreyStructure': [0.42, 0.44, 0.46], 'MI_W04_GreyDark': [0.13, 0.14, 0.16], 'MI_W04_GreyGlass': [0.62, 0.70, 0.74], 'MI_W04_GreyRock': [0.30, 0.27, 0.24], 'MI_W04_GreyPanel': [0.56, 0.57, 0.60]}
I3 = np.eye(3); X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
GATES = [-40000, -25000, -10000]; BEACON_Y, BEACON_Z = 4800, 1500
W02 = 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-02-near-stations-v1/staging-p1'


def inst(piece, at, M=I3, scale=1.0, what=''): return {'piece': piece, 'locationUeCm': [float(x) for x in at], 'M': np.asarray(M, float), 'scale': float(scale), 'what': what}
def reuse(unit, at, M=I3, what=''): return {'unit': unit, 'lod': 2, 'locationUeCm': [float(x) for x in at], 'M': np.asarray(M, float), 'what': what}
def anchored(unit, local, target, M, what=''): return reuse(unit, np.asarray(target, float) - np.asarray(M, float) @ np.asarray(local, float), M, what)


def shared():
    S = {}
    p = Piece('SM_W04_ApproachBuoy', [STR, DRK], what='approach beacon buoy, one per side of each gate (emissive colour is engineering-owned)')
    p.prism((0, 0, -130), Z, 35, 90, 130, 6, STR); p.prism((0, 0, -2), Z, 90, 0, 150, 6, STR); p.box((0, 0, -6), (200, 200, 14), DRK); S[p.name] = p
    p = Piece('SM_W04_Hub_CargoBay', [STR, DRK], what='cargo bay module on the logistics spine')
    p.span((-1000, -550, 0), (1000, 550, 1300), STR); p.box((0, -552, 560), (1500, 12, 1000), DRK); p.box((0, 0, 1310), (1700, 800, 60), DRK); S[p.name] = p
    p = Piece('SM_W04_Container', [STR, DRK], what='freight container')
    p.span((-300, -125, 0), (300, 125, 260), STR); p.box((0, 0, 130), (604, 254, 40), DRK); S[p.name] = p
    p = Piece('SM_W04_Mine_Boulder', [ACC['belt_mine']], what='loose boulder near the rock body')
    p.rock((0, 0, 0), (900, 700, 650), 5, 1, ACC['belt_mine']); S[p.name] = p
    p = Piece('SM_W04_Mine_OreBin', [STR, DRK], what='ore bin on legs (sealed ore waiting for transport)')
    for sx in (-1, 1):
        for sy in (-1, 1): p.span((sx * 760 - 60, sy * 760 - 60, 0), (sx * 760 + 60, sy * 760 + 60, 900), DRK)
    p.prism((0, 0, 520), Z, 1000, 1000, 2300, 12, STR); p.prism((0, 0, 540), (0, 0, -1), 990, 250, 420, 12, DRK); p.prism((0, 0, 2800), Z, 1010, 0, 360, 12, DRK); S[p.name] = p
    p = Piece('SM_W04_Relay_SpineSegment', [STR, DRK], what='90 m box-girder segment of the relay spine')
    for sy in (-1, 1):
        for sz in (-1, 1): p.beam((-4500, sy * 1000, sz * 1000), (4500, sy * 1000, sz * 1000), 160, 160, STR)
    for k in range(7):
        x = -4500 + k * 1500
        for q, (a, b) in enumerate((((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1)))): p.beam((x, a[0] * 1000, a[1] * 1000), (x, b[0] * 1000, b[1] * 1000), 100, 100 - 8 * (q % 2), DRK, up=X)
    for k in range(6):
        x = -4500 + k * 1500; s = 1 if k % 2 == 0 else -1
        p.beam((x, -1000, -s * 1000), (x + 1500, -1000, s * 1000), 80, 80 - 8 * (k % 2), DRK, up=Y); p.beam((x, 1000, s * 1000), (x + 1500, 1000, -s * 1000), 80, 80 - 8 * (k % 2), DRK, up=Y)
    S[p.name] = p
    p = Piece('SM_W04_Relay_TornPanel', [ACC['silent_relay'], DRK], what='torn array panel')
    p.span((-1550, -30, -3000), (1550, 30, 1200), ACC['silent_relay']); p.span((-1540, -26, 1190), (-300, 26, 3000), ACC['silent_relay']); p.box((0, 0, -3000), (3200, 90, 100), DRK); p.box((-1553, 0, 0), (100, 80, 6080), DRK); S[p.name] = p
    p = Piece('SM_W04_Relay_Debris', [DRK], what='drifting plate fragment')
    p.rock((0, 0, 0), (260, 180, 70), 31, 1, DRK, amp=0.35); S[p.name] = p
    return S


def buoys():
    out = []
    for g, x in enumerate(GATES):
        for side, sy in (('left', -1), ('right', 1)): out.append(inst('SM_W04_ApproachBuoy', (x, sy * BEACON_Y, BEACON_Z), what='gate %d %s beacon' % (g + 1, side)))
    return out


def outer_hub():
    G = ACC['outer_hub']; U, N, R = [], [], []
    p = Piece('SM_W04_Hub_DeckNorth', [STR], (0, 13500, -205), 'apron deck that carries the terminal side; its top is 40 cm under the pad top and under the keep-clear floor')
    p.span((-10400, 6003, -420), (11300, 21000, -205), STR); U.append(p)
    p = Piece('SM_W04_Hub_DeckSouth', [STR], (-6000, -9600, -205), 'apron deck of the supply depot')
    p.span((-13900, -13200, -420), (2000, -6000, -205), STR); U.append(p)
    p = Piece('SM_W04_Hub_Terminal', [STR, DRK, G], (0, 10100, -205), 'service terminal: its body encloses the MAIN426 interior candidate (X +-1200, Y 8500..11600, Z -205..350); windows face the berth')
    # a shell around the MAIN426 interior candidate: two side blocks, a back block, a roof block and a front wall with the door opening (X +-300, up to Z 250)
    p.span((-3200, 8300, -215), (-1210, 11900, 900), STR); p.span((1210, 8300, -215), (3200, 11900, 900), STR); p.span((-1217, 11610, -213), (1217, 11896, 896), STR); p.span((-1215, 8304, 360), (1215, 11615, 894), STR)
    p.span((-1214, 8302, -211), (-300, 8490, 365), STR); p.span((300, 8302, -211), (1214, 8490, 365), STR); p.span((-305, 8306, 250), (305, 8486, 367), STR); p.span((-2200, 9200, 880), (2200, 11500, 1500), STR)
    p.span((-1800, 9600, 1480), (-800, 10400, 1800), DRK); p.span((-600, 10300, 1480), (500, 11300, 1750), DRK)
    p.span((-3000, 8294, -20), (-424, 8306, 260), G); p.span((424, 8294, -20), (3000, 8306, 260), G); p.span((-2000, 9194, 1050), (2000, 9206, 1300), G)
    p.span((-420, 8200, -209), (-296, 8320, 300), DRK); p.span((296, 8200, -209), (420, 8320, 300), DRK); p.span((-430, 8190, 246), (430, 8330, 340), DRK)
    p.span((3180, 8700, 300), (3900, 11500, 360), DRK); p.span((-600, 11880, -211), (600, 12320, 700), STR); U.append(p)
    p = Piece('SM_W04_Hub_Connector', [STR, DRK], (0, 6000, -205), 'berth-side connector skin from the pad edge (Y 6000) to the terminal door; open at both ends, the walkable volume X +-240, Z -205..185 stays empty')
    p.span((-280, 6000, -217), (-250, 8310, 230), STR); p.span((250, 6000, -217), (280, 8310, 230), STR); p.span((-252, 6001, 195), (252, 8309, 228), STR)
    for y in (6500, 7150, 7800): p.span((-292, y - 40, -213), (-248, y + 40, 240), DRK); p.span((248, y - 40, -213), (292, y + 40, 240), DRK); p.span((-294, y - 38, 190), (294, y + 38, 242), DRK)
    U.append(p)
    p = Piece('SM_W04_Hub_Spine', [STR, DRK], (0, 12900, -205), 'logistics spine behind the terminal')
    p.span((-3600, 12300, -215), (3600, 13500, 1500), STR); p.beam((-3450, 12480, 1560), (3450, 12480, 1560), 120, 140, DRK); p.beam((-3450, 13320, 1560), (3450, 13320, 1560), 120, 140, DRK); U.append(p)
    p = Piece('SM_W04_Hub_Tower', [STR, DRK, G], (1500, 10900, 1480), 'control tower with beacon mast')
    p.prism((1500, 10900, 1480), Z, 420, 380, 2700, 8, STR); p.prism((1500, 10900, 4160), Z, 780, 900, 600, 8, G); p.prism((1500, 10900, 4740), Z, 960, 420, 240, 8, DRK)
    p.beam((1500, 10900, 4960), (1500, 10900, 6800), 60, 60, DRK, up=X); p.box((1500, 10900, 6850), (180, 180, 160), DRK); U.append(p)
    p = Piece('SM_W04_Hub_SupplyArm', [STR, DRK], (-2800, -6450, -205), 'supply boom along the pad edge of the depot side (outside the pad keep-clear)')
    p.beam((-7200, -6450, 520), (1500, -6450, 520), 300, 260, STR)
    for x in (-6600, -3800, -1000, 1200): p.span((x - 80, -6530, -215), (x + 80, -6370, 400), DRK)
    for x in (-2400, 300): p.span((x - 40, -6340, 60), (x + 40, -6260, 420), DRK); p.span((x - 30, -6460, 395), (x + 30, -6280, 430), DRK)
    U.append(p)
    p = Piece('SM_W04_Hub_EdgeLights', [DRK, G], (0, 0, -205), 'low light posts along both pad edges (just outside the pad keep-clear)')
    for y, xs in ((6150, (-6000, -3000, 3000, 6000)), (-6150, (-6000, -3000, 0, 3000, 6000))):
        for x in xs: p.span((x - 15, y - 15, -215), (x + 15, y + 15, 380), DRK); p.span((x - 45, y - 25, 370), (x + 45, y + 25, 402), G)
    U.append(p)
    p = Piece('SM_W04_Hub_SolarBoom', [DRK], (-1700, 20300, 2800), 'boom that carries the solar wing behind the habitation block')
    p.beam((-1700, 19800, 2800), (-1700, 20850, 2800), 200, 200, DRK); U.append(p)
    for x in (-2400, 0, 2400): N.append(inst('SM_W04_Hub_CargoBay', (x, 12900, 1480), what='cargo bay on the spine roof'))
    for r, y in enumerate((-7300, -7700)):
        for k in range(6): N.append(inst('SM_W04_Container', (-6400 + k * 700, y, -207), what='depot freight'))
    for k in range(4): N.append(inst('SM_W04_Container', (-6396 + k * 700, -7697, 51), what='depot freight, second tier'))
    R.append(reuse('SM_W02_Meadow_Tanks', (-6900, 9700, -215), what='supply tank farm beside the terminal'))
    R.append(reuse('SM_W02_Meadow_Tanks', (-10400, -9800, -215), rot(Z, 90), 'depot tank farm on the far side of the pad'))
    R.append(reuse('SM_W02_Meadow_StorageYard', (7700, 13700, -215), rot(Z, 90), 'freight yard'))
    R.append(reuse('SM_W02_Meadow_Habitation', (-1700, 17000, -215), what='habitation block: the tall back mass of the skyline'))
    R.append(reuse('SM_W02_Relay_DishB', (-4200, 17000, 5165), what='traffic dish on the habitation roof'))
    R.append(reuse('SM_W02_Meadow_SolarWing', (-1200, 22400, 2600), what='solar wing'))
    R.append(reuse('SM_W02_Relay_ServiceModule', (-4500, -10500, -215), rot(Z, 90), 'depot service module'))
    return {'id': 'outer_hub', 'name': '北辰补给站', 'slots': [STR, DRK, G], 'budget': 20000, 'unique': U, 'instances': N + buoys(), 'reuse': R,
            'read': 'broad low terminal with a window band and a connector to the pad, a tower, tank farms on both sides and a tall habitation block behind: a place to land and resupply'}


def belt_mine():
    K = ACC['belt_mine']; U, N, R = [], [], []
    p = Piece('SM_W04_Mine_DeckNorth', [STR], (1500, 9950, -205), 'apron deck under the rig'); p.span((-10200, 6000, -420), (13900, 13900, -205), STR); U.append(p)
    p = Piece('SM_W04_Mine_DeckSouth', [STR], (-1100, -9950, -205), 'apron deck of the ore yard'); p.span((-13700, -13900, -420), (11500, -6000, -205), STR); U.append(p)
    p = Piece('SM_W04_Mine_RockMain', [K], (1000, 21000, 800), 'the rock body the rig is clamped to'); p.rock((1000, 21000, 800), (11500, 7800, 6800), 4251, 3, K, turn((Z, 17))); U.append(p)
    p = Piece('SM_W04_Mine_RockB', [K], (-14500, 17500, -1500), 'flanking rock'); p.rock((-14500, 17500, -1500), (6000, 4600, 4200), 77, 2, K, turn((Z, -24), (X, 12))); U.append(p)
    p = Piece('SM_W04_Mine_RockC', [K], (15500, 20500, 2600), 'flanking rock'); p.rock((15500, 20500, 2600), (5200, 5600, 3900), 913, 2, K, turn((Y, 20))); U.append(p)
    p = Piece('SM_W04_Mine_CutFace', [DRK], (0, 13200, -205), 'benched cut at the foot of the rock')
    p.span((-5200, 12600, -219), (5200, 14200, 600), DRK); p.span((-4200, 13400, 580), (4200, 15200, 1500), DRK); p.span((-3000, 14200, 1480), (3000, 16200, 2500), DRK); U.append(p)
    p = Piece('SM_W04_Mine_Derrick', [STR, DRK], (-3500, 13000, 580), 'drill derrick on the first bench')
    c = np.array([-3500.0, 13000.0]); lv = lambda z: 600 - (600 - 250) * (z - 580) / (6600 - 580)
    for sx in (-1, 1):
        for sy in (-1, 1): p.beam((c[0] + sx * 600, c[1] + sy * 600, 580), (c[0] + sx * 250, c[1] + sy * 250, 6600), 90, 90, STR, up=X)
    for z in (2000, 3800, 5400):
        r = lv(z)
        for q, (a, b) in enumerate((((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1)))): p.beam((c[0] + a[0] * r, c[1] + a[1] * r, z + 9 * (q % 2)), (c[0] + b[0] * r, c[1] + b[1] * r, z + 9 * (q % 2)), 70, 70, DRK)
    p.box((c[0], c[1], 6700), (760, 760, 300), DRK); p.beam((c[0], c[1], 6560), (c[0], c[1], 620), 70, 70, DRK, up=X); p.span((c[0] - 690, c[1] - 690, 560), (c[0] + 690, c[1] + 690, 640), DRK); U.append(p)
    p = Piece('SM_W04_Mine_Crusher', [STR, DRK], (0, 11700, -205), 'crusher house on legs with two surge silos')
    for sx in (-1, 1):
        for sy in (-1, 1): p.span((sx * 1100 - 100, 11750 + sy * 800 - 100, -215), (sx * 1100 + 100, 11750 + sy * 800 + 100, 720), DRK)
    p.span((-1250, 10800, 700), (1250, 12700, 2900), STR); p.span((-700, 12300, 2880), (700, 13000, 3500), DRK)
    for sx in (-1, 1):
        p.prism((sx * 2100, 11200, 300), Z, 650, 650, 2400, 12, STR); p.prism((sx * 2100, 11200, 2690), Z, 660, 0, 500, 12, DRK); p.span((sx * 2100 - 400, 10800, -215), (sx * 2100 + 400, 11600, 320), DRK)
    U.append(p)
    p = Piece('SM_W04_Mine_Conveyor', [STR, DRK], (0, 9300, -205), 'inclined conveyor gallery from the crusher to the loading gantry')
    p.beam((0, 10850, 2500), (0, 8100, 3300), 500, 420, STR, up=Z)
    for y, z in ((10100, 2600), (9000, 2930)): p.beam((-520, y, -215), (-120, y, z), 90, 90, DRK, up=Y); p.beam((520, y, -215), (120, y, z), 90, 90, DRK, up=Y)
    U.append(p)
    p = Piece('SM_W04_Mine_LoaderGantry', [STR, DRK], (0, 7500, -205), 'loading gantry along the pad edge with a chute towards the berth (it ends outside the pad keep-clear)')
    p.span((-4400, 6800, -215), (-4100, 8200, 3400), STR); p.span((4100, 6800, -215), (4400, 8200, 3400), STR); p.span((-4500, 7000, 3380), (4500, 8000, 3900), STR)
    p.span((-700, 6500, 2600), (700, 8100, 3400), DRK); p.beam((0, 6720, 2660), (0, 6260, 1500), 500, 280, DRK, up=X)
    p.beam((-4300, 6900, -186), (4300, 6900, -186), 60, 50, DRK); p.beam((-4300, 8100, -186), (4300, 8100, -186), 60, 50, DRK); U.append(p)
    for j in range(3): N.append(inst('SM_W04_Mine_OreBin', (4000 + j * 3000, -9000, -215), what='ore bin'))
    for k, (at, d, s) in enumerate((((-6000, 14500, 3800), 20, 1.3), ((7500, 14000, 5200), 75, 1.0), ((11000, 12500, -1200), 140, 1.6), ((-9500, 13400, 4800), 200, 0.8), ((4000, 15000, 7600), 260, 1.1), ((-2000, 13500, 6800), 310, 0.7), ((16500, 13500, 300), 35, 1.4))):
        N.append(inst('SM_W04_Mine_Boulder', at, turn((Z, d), (X, d / 3)), s, 'boulder %d' % (k + 1)))
    R.append(reuse('SM_W02_Relay_ServiceModule', (-8200, 9800, -215), what='crew module of the rig'))
    R.append(reuse('SM_W02_Relay_ServiceTrusses', (8400, 11000, -215), what='pipe and service racks between the rig and the rock'))
    R.append(reuse('SM_W02_Meadow_StorageYard', (-6000, -10300, -215), what='equipment yard: where delivered mining equipment is set down'))
    R.append(reuse('SM_W02_Meadow_HangarLink', (-5800, 7600, 100), rot(Z, 90), 'crew tube from the module to the gantry'))
    for sx in (-1, 1): R.append(reuse('SM_W02_Relay_MastBeacons_C0', (sx * 4300, 7500, 4300), what='gantry top beacon'))
    return {'id': 'belt_mine', 'name': '砾环采掘点', 'slots': [STR, DRK, K], 'budget': 15000, 'unique': U, 'instances': N + buoys(), 'reuse': R,
            'read': 'rock bodies with a benched cut, a derrick, a crusher and a loading gantry at the pad edge: a production site, no terminal'}


def silent_relay():
    L = ACC['silent_relay']; U, N, R = [], [], []
    p = Piece('SM_W04_Relay_DeckWreck', [STR], (0, 7700, -205), 'what is left of the apron: one level slab and one that has dropped and tilted')
    p.span((-8200, 6000, -420), (-600, 9400, -205), STR); p.box((4200, 7900, -390), (7600, 3400, 215), STR, turn((X, 4))); U.append(p)
    p = Piece('SM_W04_Relay_RecoveryCradle', [STR, DRK, L], (-2500, 7200, -205), 'cradle that still holds the relay core: the equipment a recovery contract comes for')
    for sx in (-1, 1):
        for sy in (-1, 1): p.span((-2500 + sx * 380 - 30, 7200 + sy * 380 - 30, -215), (-2500 + sx * 380 + 30, 7200 + sy * 380 + 30, 520), DRK)
    for q, (a, b) in enumerate((((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1)))): p.beam((-2500 + a[0] * 380, 7200 + a[1] * 380, 500 - 7 * (q % 2)), (-2500 + b[0] * 380, 7200 + b[1] * 380, 500 - 7 * (q % 2)), 50, 50, DRK)
    p.prism((-2500, 7200, -100), Z, 260, 260, 620, 10, L); p.beam((-2500, 7200, 510), (-2500, 7200, 900), 30, 30, DRK, up=X); p.beam((-2400, 7300, 480), (-1500, 10300, 1500), 30, 30, DRK)
    for k, (dx, dy) in enumerate(((700, -300), (900, 250), (-800, 500))): p.span((-2500 + dx - 110, 7200 + dy - 80, -215), (-2500 + dx + 110, 7200 + dy + 80, -40 + k * 30), DRK)
    U.append(p)
    N.append(inst('SM_W04_Relay_SpineSegment', (-1500, 11000, 1800), turn((X, 12)), what='spine, the half that still holds its line'))
    N.append(inst('SM_W04_Relay_SpineSegment', (8800, 11900, 2600), turn((X, 12), (Z, 25), (Y, -8)), what='spine, the half that broke off and swung away'))
    for j in range(3): N.append(inst('SM_W04_Relay_TornPanel', (-4500 + j * 4500, 11000 + j * 900, 11000 + j * 700), turn((Z, j * 12), (X, j * 9)), what='torn array panel %d' % (j + 1)))
    for k, (at, d, s) in enumerate((((-5200, 9800, 4600), 15, 2.4), ((1800, 8900, 5200), 80, 1.6), ((6200, 7600, 4300), 130, 3.2), ((-9800, 12500, 2200), 210, 2.0), ((10500, 14500, 6100), 250, 2.8),
                                    ((-3000, 15500, 8200), 300, 3.5), ((3800, 16500, 3000), 40, 1.8), ((13800, 10500, 1500), 170, 2.2), ((-12500, 9200, 5200), 95, 1.4), ((700, 12800, 13800), 330, 2.6))):
        N.append(inst('SM_W04_Relay_Debris', at, turn((Z, d), (Y, d / 2)), s, 'fragment %d' % (k + 1)))
    Mm = rot(Y, 14); base = np.array([0.0, 11000.0, 2400.0]); mast = anchored('SM_W02_Relay_Mast_C1', (0, 0, 15850), base, Mm, 'mast segment still standing, leaning 14 degrees'); R.append(mast)
    on = lambda z: np.array(mast['locationUeCm']) + Mm @ np.array([0.0, 0.0, z])
    R.append(anchored('SM_W02_Relay_Mast_C2', (0, 0, 31654), (5200, 13800, 3200), turn((Y, 68), (Z, 30)), 'mast segment that fell across the wreck'))
    R.append(reuse('SM_W02_Relay_DishB', on(24000) + np.array([0.0, 700.0, 0.0]), turn((X, -35)), 'dish still on the mast, pointing nowhere'))
    R.append(reuse('SM_W02_Relay_DishA', (-6500, 17500, 5200), turn((X, 55), (Z, -20)), 'main dish hanging off its mount'))
    R.append(reuse('SM_W02_Relay_DishC', (12500, 9500, 9500), turn((Y, 140), (Z, 50)), 'small dish adrift'))
    R.append(reuse('SM_W02_Relay_RingAntenna', on(31700), turn((Y, 14), (X, 28)), 'ring antenna canted on the mast top'))
    R.append(reuse('SM_W02_Relay_RadiatorFan', (13500, 13500, 2500), turn((X, 40), (Z, 15)), 'radiator fan torn from the spine end'))
    R.append(reuse('SM_W02_Relay_ServiceModule', (-7000, 9700, -215), rot(Z, 6), 'dark service module'))
    R.append(reuse('SM_W02_Relay_MastPods_C0', (5600, 8900, 900), turn((X, 80)), 'fallen mast pod'))
    return {'id': 'silent_relay', 'name': '寂静中继站', 'slots': [STR, DRK, L], 'budget': 12000, 'unique': U, 'instances': N + buoys(), 'reuse': R,
            'read': 'a leaning mast, a broken spine, dishes off their mounts, torn panels and fragments: a relay nobody runs any more, with one cradle left to recover'}


SITES = [outer_hub, belt_mine, silent_relay]
