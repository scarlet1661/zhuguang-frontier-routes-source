# ART-WORLD-05 北辰 station interior P0 (Claude, MAIN426): the one-level walkable route as data. All numbers are the outer_hub site-local Unreal centimetres of
# MAIN425 (+X ship forward, +Y right, +Z up, origin = docked ship origin). Nominal floor top Z -165 (engineering adapts pad, connector and interior together).
# Route: pad edge (Y 6000) -> connector -> outer airlock door (Y 8500) -> airlock -> inner door (Y 9000) -> spine -> service hall (Y 9900..11200) -> back.
# Envelope (contract candidateBoundsCm): connector X +-240, Y 6000..8500, Z -205..185; interior X +-1200, Y 8500..11600, Z -205..350. The frozen WORLD-04 shell is
# not touched: every part here stays inside the envelope and clear of the shell.
# Joints: floor slabs stop 1 cm short of each other under a 1 cm door sill (threshold limit 2 cm); walls run a few centimetres into their neighbours with
# different tops, so no two faces share a plane.
import numpy as np
from w04_kit import Piece, rot

WALL, DARK, FLOOR, ACC = 'MI_W05_GreyWall', 'MI_W05_GreyDark', 'MI_W05_GreyFloor', 'MI_W05_GreyAccent'
GREY = {WALL: [0.55, 0.57, 0.58], DARK: [0.14, 0.15, 0.17], FLOOR: [0.33, 0.34, 0.35], ACC: [0.78, 0.62, 0.30]}
F = -165.0                                              # nominal floor top
DOOR = {'clearWidth': 192.0, 'clearHeight': 247.0}      # between the jamb trims / under the head trim; contract minimum 160 x 240
H_LOW, H_HALL = 135.0, 285.0                            # ceiling undersides: airlock / spine 300 cm clear, hall 450 cm clear
I3 = np.eye(3); Z = (0, 0, 1); COLL = []


def solid(p, lo, hi, slot, kind):
    lo = list(lo)
    if lo[2] == -168: lo[2] = -168 - 0.5 * (len(COLL) % 14)          # every wall foot ends at its own depth inside the floor slab
    p.span(lo, hi, slot); COLL.append({'piece': p.name, 'kind': kind, 'minUeCm': [float(x) for x in lo], 'maxUeCm': [float(x) for x in hi]})


def inst(piece, at, M=I3, what=''): return {'piece': piece, 'locationUeCm': [float(x) for x in at], 'M': np.asarray(M, float), 'scale': 1.0, 'what': what}


def shared():
    S = {}
    p = Piece('SM_W05_DoorLeaf', [DARK, ACC], what='sliding door leaf, 96 x 248 cm; pivot at the bottom centre; shown open, the closed place is 100 cm towards the door axis')
    p.span((-48, -3, 0), (48, 3, 248), DARK); p.box((0, 0, 130), (100, 8, 10), ACC); S[p.name] = p
    p = Piece('SM_W05_DoorSill', [DARK], what='door sill plate, 1 cm proud of the floor (threshold limit 2 cm); covers the joint between two floor slabs')
    p.span((-239, -6, -5.3), (239, 6, 1), DARK); S[p.name] = p
    p = Piece('SM_W05_Counter', [WALL, DARK], what='service counter module, 600 x 70 x 105 cm; pivot at the floor centre; customer side is local -Y')
    p.span((-300, -35, -3), (300, 35, 100), WALL); p.span((-310, -47, 99), (310, 41, 105), DARK); p.span((-296, -37, -2), (296, -34, 12), DARK); S[p.name] = p
    p = Piece('SM_W05_Bench', [DARK], what='bench, 240 x 50 x 45 cm; pivot at the floor centre')
    p.span((-120, -25, 38), (120, 25, 45), DARK); p.span((-110, -20, -3), (-98, 20, 39), DARK); p.span((98, -20, -3), (110, 20, 39), DARK); S[p.name] = p
    p = Piece('SM_W05_SignBlade', [DARK, ACC], what='guidance blade, 120 x 40 cm face; the face looks along local -Y; pictogram and wording are engineering / UI owned')
    p.span((-62, -3, -22), (62, 3, 22), DARK); p.span((-58, -5, -18), (58, -2, 18), ACC); S[p.name] = p
    return S


def build():
    U, N = [], []
    # ---------------------------------------------------------------- floors
    p = Piece('SM_W05_Floor_Connector', [FLOOR], (0, 7250, F), 'connector floor from the pad edge to the outer door'); solid(p, (-240, 6000, -203), (240, 8499, F), FLOOR, 'floor'); U.append(p)
    p = Piece('SM_W05_Floor_Interior', [FLOOR], (0, 9860, F), 'one slab under airlock, spine, hall, supply booth and the view shaft'); solid(p, (-1023, 8500.5, -203), (1183, 11223, F), FLOOR, 'floor'); U.append(p)
    N.append(inst('SM_W05_DoorSill', (0, 8500, F), what='outer door sill')); N.append(inst('SM_W05_DoorSill', (0, 9000, F), what='inner door sill'))
    # ---------------------------------------------------------------- airlock (X +-250, Y 8500..9000)
    p = Piece('SM_W05_Airlock_Walls', [WALL, DARK], (0, 8750, F), 'airlock walls with the outer and the inner door frame (opening 200 x 250 cm each)')
    for sx in (-1, 1):
        solid(p, sorted((sx * 250, sx * 270))[0:1] + [8515, -168], sorted((sx * 250, sx * 270))[1:2] + [8995, 140], WALL, 'wall')
        for y0, y1, top in ((8501, 8521, 142), (8989, 9011, 144)):
            solid(p, sorted((sx * 100, sx * 272))[0:1] + [y0, -168], sorted((sx * 100, sx * 272))[1:2] + [y1, top], WALL, 'wall')
            p.span(sorted((sx * 96, sx * 104))[0:1] + [y0 - 1.5, -167], sorted((sx * 96, sx * 104))[1:2] + [y1 + 1.5, 86], DARK)                 # jamb trim
    for y0, y1 in ((8503, 8519), (8991, 9009)): solid(p, (-101, y0, 85), (101, y1, 139), WALL, 'wall'); p.span((-105, y0 - 2.5, 82), (105, y1 + 2.5, 90), DARK)
    U.append(p)
    for y, s in ((8526, 1), (8526, -1), (8984, 1), (8984, -1)): N.append(inst('SM_W05_DoorLeaf', (s * 152, y, F + 1), what='door leaf, open'))
    p = Piece('SM_W05_Ceiling_Airlock', [WALL], (0, 8750, H_LOW), 'airlock ceiling (separate so that a section view or a loader can drop it)'); p.span((-274, 8500.5, H_LOW), (274, 9012, 150), WALL); U.append(p)
    # ---------------------------------------------------------------- spine (X +-200, Y 9000..9900)
    p = Piece('SM_W05_Spine_Walls', [WALL], (0, 9450, F), 'short corridor walls; 400 cm clear, straight sight line from the airlock to the hall')
    for sx in (-1, 1): solid(p, sorted((sx * 200, sx * 220))[0:1] + [9008, -168], sorted((sx * 200, sx * 220))[1:2] + [9903, 141], WALL, 'wall')
    U.append(p)
    p = Piece('SM_W05_Ceiling_Spine', [WALL], (0, 9450, H_LOW), 'spine ceiling'); p.span((-223, 9013, H_LOW + 0.5), (223, 9879.5, 149), WALL); U.append(p)
    # ---------------------------------------------------------------- service hall (X +-1000, Y 9900..11200)
    p = Piece('SM_W05_Hall_Walls', [WALL, DARK], (0, 10550, F), 'service hall walls: spine mouth, berth-side view window, supply window, counter wall')
    solid(p, (-1020, 9880, -168), (-218, 9900, 290), WALL, 'wall')                                                                                   # berth-side wall, -X half
    solid(p, (218, 9880, -168), (350, 9900, 290), WALL, 'wall'); solid(p, (950, 9880, -168), (1020, 9900, 290), WALL, 'wall')                          # +X half around the view window
    solid(p, (349, 9881, -168), (951, 9899, -75), WALL, 'wall'); solid(p, (349, 9881, 135), (951, 9899, 289), WALL, 'wall')
    for a, b in (((346, 9877, -79), (954, 9903, -73)), ((346, 9877, 133), (954, 9903, 139))): p.span(a, b, DARK)                                       # view window sill and head trim
    solid(p, (-219, 9882, 136), (219, 9898, 288), WALL, 'wall')                                                                                      # over the spine mouth
    solid(p, (-1022, 9881, -168), (-1000, 11219, 291), WALL, 'wall'); solid(p, (-1021, 11200, -168), (1021, 11220, 292), WALL, 'wall')                 # -X wall, counter wall
    solid(p, (1000, 9881, -168), (1022, 10300, 291), WALL, 'wall'); solid(p, (1000, 10700, -168), (1022, 11219, 291), WALL, 'wall')                    # +X wall around the supply window
    solid(p, (1001, 10299, -168), (1021, 10701, -65), WALL, 'wall'); solid(p, (1001, 10299, 85), (1021, 10701, 290), WALL, 'wall')
    p.span((985, 10296, -70), (1040, 10704, -62), DARK); p.span((996, 10296, 83), (1026, 10704, 89), DARK); U.append(p)
    p = Piece('SM_W05_Ceiling_Hall', [WALL], (0, 10550, H_HALL), 'hall ceiling'); p.span((-1024, 9879, H_HALL), (1024, 11222, 303), WALL); U.append(p)
    p = Piece('SM_W05_Pane_View', [ACC], (650, 9890, 30), 'view window pane (to be made translucent by engineering)'); p.span((350.5, 9889, -74.5), (949.5, 9891, 134.5), ACC); U.append(p)
    p = Piece('SM_W05_SupplyBooth', [WALL, DARK], (1100, 10500, F), 'staff booth behind the supply window (not walkable for the player)')
    solid(p, (1160, 10281, -168), (1180, 10719, 140), WALL, 'wall'); solid(p, (1023, 10280, -168), (1161, 10298, 139), WALL, 'wall'); solid(p, (1023, 10702, -168), (1161, 10720, 139), WALL, 'wall')
    p.span((1023.5, 10279, 120), (1181, 10721, 138), WALL); p.span((1080, 10330, -168), (1150, 10670, -80), DARK); U.append(p)
    p = Piece('SM_W05_CounterBackboard', [DARK, ACC], (0, 11198, 120), 'board on the counter wall: the place for the trade / orders heading (wording is UI owned)')
    p.span((-500, 11192, 60), (500, 11204, 180), DARK); p.span((-480, 11189, 76), (480, 11193, 164), ACC); U.append(p)
    for x in (-316, 316): N.append(inst('SM_W05_Counter', (x, 10950, F), what='trade / orders counter module'))
    N.append(inst('SM_W05_Bench', (650, 10060, F), what='bench at the view window'))
    N.append(inst('SM_W05_SignBlade', (0, 9905, 190), rot(Z, 180), 'exit sign over the spine mouth, facing the hall'))
    N.append(inst('SM_W05_SignBlade', (0, 10905, 215), what='services sign above the counter, facing the entrance'))
    N.append(inst('SM_W05_SignBlade', (994, 10500, 125), rot(Z, -90), 'supply sign over the supply window, facing the hall'))
    p = Piece('SM_W05_FloorGuides', [ACC], (0, 8000, F), 'floor dashes on the centre line from the pad edge to the hall (0.4 cm proud)')
    for y in (6400, 7000, 7600, 8200, 8750, 9300, 9700): p.span((-6, y - 60, F - 0.3), (6, y + 60, F + 0.4), ACC)
    U.append(p)
    ANCH = [{'id': 'outer_hub/interior/entry', 'positionUeCm': [0, 8500, F], 'forward': [0, -1, 0], 'status': 'contract value (MAIN426), kept'},
            {'id': 'outer_hub/interior/trade-orders', 'positionUeCm': [0, 10830, F], 'forward': [0, 1, 0], 'status': 'author proposal: standing place in front of the counter gap, facing the counter wall'},
            {'id': 'outer_hub/interior/supply', 'positionUeCm': [900, 10500, F], 'forward': [1, 0, 0], 'status': 'author proposal: standing place at the supply window'},
            {'id': 'outer_hub/interior/return', 'positionUeCm': [0, 9960, F], 'forward': [0, -1, 0], 'status': 'author proposal: hall side of the spine mouth, under the exit sign; the way back is the same walk, no teleport'},
            {'id': 'outer_hub/interior/view', 'positionUeCm': [650, 9960, F], 'forward': [0, -1, 0], 'status': 'author proposal: standing place at the view window (see conflicts: the frozen shell blocks the sight line)'}]
    PATH = {'main': [[0, 6000], [0, 8500], [0, 9000], [0, 9900], [0, 10830]], 'toSupply': [[0, 10500], [900, 10500]], 'toView': [[0, 9960], [650, 9960]]}
    GUIDE = [{'id': 'exit', 'instanceWhat': 'exit sign over the spine mouth, facing the hall', 'pictogram': 'arrow towards the berth + ship outline', 'suggestedLabel': '回船', 'backup': 'floor dashes on the centre line'},
             {'id': 'services', 'instanceWhat': 'services sign above the counter, facing the entrance', 'pictogram': 'counter', 'suggestedLabel': '服务', 'backup': 'board on the counter wall'},
             {'id': 'supply', 'instanceWhat': 'supply sign over the supply window, facing the hall', 'pictogram': 'crate', 'suggestedLabel': '补给', 'backup': 'the window itself is visible from the spine mouth'}]
    return {'unique': U, 'instances': N, 'anchors': ANCH, 'paths': PATH, 'guidance': GUIDE, 'collision': COLL}
