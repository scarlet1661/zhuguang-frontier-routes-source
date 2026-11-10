# ART-WORLD-05 candidate-service-p1 (Claude, MAIN432): the four pieces as data. Unreal centimetres; +Z up. Counter and bench are piece-local (pivot at the
# floor centre, customer side of the counter = local -Y); backboard is piece-local; the supply booth is written in outer_hub site coordinates with its pivot.
# Rule against coplanar faces: parts run a few millimetres into each other and no two overlapping faces share a plane.
# Envelope: each piece keeps the exact bounds of its staging-p0 version (the extreme faces are named below).
from w09_kit import Part, prof

WALL, DARK, ACC = 'MI_W05_GreyWall', 'MI_W05_GreyDark', 'MI_W05_GreyAccent'


def counter():
    """600 x 88 x 108 cm module. Dark plinth, carcass, end frames and posts carry a dark top with a thick wear nosing on both long edges; service-colour
    infill panels between the posts; an inset inspection plate in the middle bay of the customer side. Bounds: x +-310 and y -47 / 41 and z 105 = the
    nosings, z -3 = plinth and frames."""
    p = Part('SM_W05_Counter', [WALL, DARK], anchor={0: -300.0})
    p.box((-292, -29, -3), (292, 31, 13), DARK, label='plinth (toe space 6 cm behind the panels)')
    p.box((-296, -33, 12), (296, 33, 97), DARK, label='carcass')
    for s in (-1, 1):
        x0, x1 = sorted((s * 100.0, s * 297.0)); p.box((x0, -35, 14), (x1, -32.5, 95), WALL, label='front panel, outer bay'); p.box((x0, 32.5, 14), (x1, 35, 95), WALL, label='staff-side panel, outer bay')
        a, b = sorted((s * 45.0, s * 100.5)); p.box((a, -34.8, 14.2), (b, -32.6, 94.8), WALL, label='front panel, middle bay, beside the inspection plate')
        a, b = sorted((s * 30.0, s * 36.0)); p.box((a, -34.5, 72), (b, -33.2, 75), DARK, label='inspection plate latch')
        p.cbox(sorted((s * 296.3, s * 303.5))[0:1] + [-37, -3], sorted((s * 296.3, s * 303.5))[1:2] + [37, 99.6], 1.0, DARK, label='end frame')
        a, b = sorted((s * 97.0, s * 103.0)); p.ext(prof(a, b, -36.5, -28.5, 1.0, ('ll', 'hl')), 2, -2.6, 99.6, DARK, label='front post'); p.ext(prof(a, b, 29.5, 36.5, 1.0, ('hh', 'lh')), 2, -2.6, 99.6, DARK, label='staff-side post')
        for xc in (s * 100.0, s * 300.0): p.ext([(-36.3, 84.0), (-36.3, 99.8), (-45.5, 99.8)], 0, xc - 2, xc + 2, DARK, label='bracket under the customer-side overhang')
    p.box((-46, -34.6, 80), (46, -32.7, 94.6), WALL, label='front panel, middle bay, over the inspection plate'); p.box((-46, -34.6, 14.4), (46, -32.7, 30), WALL, label='front panel, middle bay, under the inspection plate')
    p.box((-44, -33.6, 31), (44, -32.8, 79), WALL, label='inspection plate, 1.4 cm behind the panel face, 1 cm shadow gap around')
    p.box((-300.5, -39, 95.5), (300.5, 38.5, 100.3), DARK, label='rail under the top')
    p.ext([(-47, 98), (-45.5, 96.5), (-40, 96.5), (-40, 105), (-45.5, 105), (-47, 103.5)], 0, -310, 310, DARK, label='customer-side wear nosing: front face y -47, top z 105')
    p.ext([(35, 96.5), (39.5, 96.5), (41, 98), (41, 103.5), (39.5, 105), (35, 105)], 0, -310, 310, DARK, label='staff-side nosing')
    p.box((-309.6, -40.4, 99.2), (309.6, 35.4, 104.4), DARK, label='top slab, 0.6 cm below the nosings')
    return p


def backboard():
    """1000 x 120 cm board, the wall face is local y 2. Dark backing and a proud dark frame; five service-colour panels set 2.5 cm behind the frame face with
    2 cm reveals; lugs to the wall on the top and bottom. Bounds: x +-500, y -9, z +-60 = top / bottom frame bars; y 6 = backing (inside the wall)."""
    p = Part('SM_W05_CounterBackboard', [DARK, ACC], anchor={0: -500.0})
    p.box((-496, -3.5, -56), (496, 6, 56), DARK, label='backing')
    p.ext([(-9, 50), (-3, 50), (-3, 60), (-7.5, 60), (-9, 58.5)], 0, -500, 500, DARK, label='top frame bar'); p.ext([(-9, -50), (-9, -58.5), (-7.5, -60), (-3, -60), (-3, -50)], 0, -500, 500, DARK, label='bottom frame bar')
    p.ext([(491.5, -8.6), (498.1, -8.6), (499.6, -7.1), (499.6, -3.2), (491.5, -3.2)], 2, -50.6, 50.6, DARK, label='side frame bar'); p.ext([(-491.5, -8.6), (-491.5, -3.2), (-499.6, -3.2), (-499.6, -7.1), (-498.1, -8.6)], 2, -50.6, 50.6, DARK, label='side frame bar')
    for k in range(5): x = -490 + k * 196.4; p.box((x, -6.5, -48.5), (x + 194.4, -3.0, 48.5), ACC, label='inset panel %d' % k)
    for x in (-400, -150, 150, 400):
        for z0, z1 in ((55.5, 59.4), (-59.4, -55.5)): p.box((x - 6, -3.3, z0), (x + 6, 5.5, z1), DARK, label='wall lug')
    return p


def bench():
    """240 x 50 x 48 cm. Two seat planks with eased edges on bearers and aprons; two leg frames on foot plates, tied by a low stretcher.
    Bounds: x +-120, y +-25, z 45 = planks; z -3 = foot plates."""
    p = Part('SM_W05_Bench', [DARK], anchor={0: -120.0})
    p.ext(prof(-25, -1.2, 39.5, 45, 1.2), 0, -120, 120, DARK, label='seat plank'); p.ext(prof(1.2, 25, 39.5, 45, 1.2), 0, -120, 120, DARK, label='seat plank')
    for s in (-1, 1):
        f = lambda a, b: sorted((s * a, s * b))
        p.box(f(97, 111)[0:1] + [-22, 35], f(97, 111)[1:2] + [22, 40], DARK, label='seat bearer'); p.box(f(96, 112)[0:1] + [-23, -3], f(96, 112)[1:2] + [23, 1.6], DARK, label='foot plate')
        p.box(f(101.6, 106.4)[0:1] + [-17.5, 11], f(101.6, 106.4)[1:2] + [17.5, 19], DARK, label='leg tie')
        for t in (-1, 1): y = sorted((t * 14.0, t * 20.0)); p.cbox(f(101, 107)[0:1] + [y[0], 1], f(101, 107)[1:2] + [y[1], 35.6], 0.8, DARK, label='leg')
        y = sorted((s * 13.5, s * 16.5)); p.box((-99, y[0], 33), (99, y[1], 39.8), DARK, label='seat apron')
    p.box((-104.5, -3, 12), (104.5, 3, 18), DARK, label='stretcher')
    return p


def booth(walls):
    """Supply hatch behind the hall window (opening site Y 10300..10700, Z -62..83 above the frozen sill trim). The three walls and the roof are the frozen
    boxes (same faces and UV0, they carry the collision proposal). New: a pass-through table from the sill to a storage wall of five bays, so there is no
    room to stand in; a shutter housing fixed under the roof over the opening. Bounds = the frozen walls and roof."""
    p = Part('SM_W05_SupplyBooth', [WALL, DARK], (1100, 10500, -165))                       # no seam anchor: a common one put a panel seam through the middle storage door
    for lo, hi in walls: p.box(lo, hi, WALL, 'legacy', 'frozen wall')
    p.box((1023.5, 10279, 120), (1181, 10721, 138), WALL, 'legacy', 'frozen roof')
    p.box((1114, 10297, -168), (1160.6, 10703, 104), DARK, label='storage wall carcass')
    for k in range(5):
        yc = 10298 + 80.8 * (k + 0.5)
        p.cbox((1110.5, yc - 38, -57), (1114.5, yc + 38, 40), 0.8, WALL, label='storage door %d' % k); p.cbox((1110.7, yc - 38, 46), (1114.5, yc + 38, 98), 0.8, WALL, label='upper storage door %d' % k)
        p.box((1108.6, yc + 29, -22), (1111.2, yc + 32, 22), DARK, label='door pull %d' % k)
    p.box((1038, 10296.5, -68.5), (1114.6, 10703.5, -63.4), DARK, label='pass-through table: 1.4 cm below the top of the frozen sill trim, which covers its hall-side edge')
    p.box((1046, 10440, -63.9), (1096, 10560, -62.9), WALL, label='handover plate, 0.5 cm proud of the table')
    for a, b in ((10305, 10365), (10470, 10530), (10635, 10695)): p.box((1050, a, -168), (1108, b, -68.2), DARK, label='table pedestal')
    p.ext([(1107.5, -63.6), (1114.3, -63.6), (1114.3, -58.2), (1109, -58.2), (1107.5, -59.7)], 1, 10296.8, 10703.2, DARK, label='rail where the table meets the storage wall')
    p.box((1108.5, 10297.5, 103), (1160.8, 10702.5, 109), DARK, label='cornice of the storage wall')
    for yc in (10360, 10500, 10640): p.box((1130, yc - 5, 108.6), (1140, yc + 5, 120.6), DARK, label='cornice hanger to the roof')
    p.cbox((1023.6, 10296.3, 91), (1047, 10703.7, 116), 2.0, DARK, label='shutter housing over the opening (static)')
    for yb in (10380, 10620): p.box((1030, yb - 4, 115.5), (1042, yb + 4, 120.4), DARK, label='housing bracket to the roof')
    return p
