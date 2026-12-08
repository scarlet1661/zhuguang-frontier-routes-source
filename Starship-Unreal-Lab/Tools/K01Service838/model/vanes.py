"""Four formed louvres in the K-01 shoulder bay, in its local flange coordinates."""
import numpy as np


CAST = "K01_CastSlate"
WELL = "K01_Plenum"
STEEL = "K01_TrimSteel"
PITCH = 67.0
FIRST_FRONT = -748.0


def bed(form):
    # Each foot rolls over the front of the undertray. The lips have a narrow
    # joint while the common mounting pan continues behind them.
    form.box(-755, -467, 16, 38, 2, 2, -54, -11, WELL)
    # Pairs are height, depth; +depth faces out of the ship.
    section = [(18, -49), (17, -9), (22, 0), (40, 7.1), (43, 7.1),
               (46, 4), (51, -10), (59, -48)]
    boundaries = [-756., -689., -622., -555., -478.]
    for left, right in zip(boundaries, boundaries[1:]):
        rings = []
        for edge, inset in ((left, .65), (right, -.65)):
            row = []
            for height, depth in section:
                sweep = np.interp(depth, [-49, 4], [25., 0.])
                x = min(edge + sweep, -457.) + inset
                row.append(form.place(x, height, depth))
            rings.append(np.asarray(row))
        a, b = rings
        center = (a.mean(axis=0) + b.mean(axis=0)) * .5
        for k in range(len(section)):
            following = (k + 1) % len(section)
            quad = np.array([a[k], a[following], b[following], b[k]])
            # The upturned shelf gets the same grey alloy as the blade broadside.
            mat = CAST if 3 <= k < 7 else WELL
            form.facet(quad, mat, quad.mean(axis=0) - center)
        form.facet(a, CAST, [-1, 0, 0])
        form.facet(b, CAST, [1, 0, 0])


def retainer_height(x):
    return np.interp(x, [-720., -456.], [179., 162.])


def retainer(form):
    # The blade tips enter the roof channel. Its front return is set behind
    # the outer jamb so the top margin of each air passage stays dark.
    section = [(0., -51.), (0., 1.8), (2.2, 3.4),
               (7.8, 1.5), (12., -7.), (12., -51.)]
    rings = []
    for x in (-716., -455.):
        rings.append(np.array([form.place(x, retainer_height(x) + h, d)
                               for h, d in section]))
    a, b = rings
    center = .5 * (a.mean(axis=0) + b.mean(axis=0))
    for k in range(len(a)):
        j = (k + 1) % len(a)
        quad = np.array([a[k], a[j], b[j], b[k]])
        form.facet(quad, CAST if k == 1 else WELL, quad.mean(axis=0) - center)
    form.facet(a, WELL, [-1, 0, 0])
    form.facet(b, WELL, [1, 0, 0])


def blade(form, x_front):
    # An elliptic rolled nose, a cambered pressure face and a thin trailing
    # edge. Chord, lean and depth are geometric, so the rear web disappears
    # behind the leading edge as the observer moves around the engine.
    angles = np.arange(32) * (2 * np.pi / 32)
    chord = .5 * (1. - np.cos(angles))
    chord_x, chord_d = 31., -52.
    length = np.hypot(chord_x, chord_d)
    side_x, side_d = -chord_d / length, chord_x / length
    rings = []
    for span in (0., .045, .11, .27, .63, .92, 1.):
        # The leading edge flares naturally as the blade meets its lower foot.
        root = max(0., 1. - span / .27) ** 2
        camber = 5.2 * np.sin(np.pi * chord)
        thickness = (1.7 + 3.4 * (1. - chord) + 1.2 * root) * np.sin(angles)
        offset = camber + thickness
        x = x_front + 44. * span + 1.7 * root + chord_x * chord + side_x * offset
        depth = 3.4 + chord_d * chord + side_d * offset - 3.0 * span
        # Lower contour enters the inclined foot; tip enters the upper retainer.
        foot = np.interp(depth, [-51., -48., -10., 4., 7.1],
                          [59., 59., 51., 46., 43.]) - 1.4
        height = (1. - span) * foot + span * (np.array([retainer_height(p) for p in x]) + 2.)
        rings.append(np.array([form.place(a, v, d) for a, v, d in zip(x, height, depth)]))
    rings = np.asarray(rings)
    along = np.gradient(rings, axis=0)
    around = np.roll(rings, -1, axis=1) - np.roll(rings, 1, axis=1)
    normals = np.cross(along, around)
    noses = rings[:, 0, :] - rings.mean(axis=1)
    if np.sum(normals[:, 0, :] * noses) < 0:
        normals *= -1.
    normals /= np.linalg.norm(normals, axis=2, keepdims=True)
    for row in range(len(rings) - 1):
        for i in range(len(angles)):
            j = (i + 1) % len(angles)
            indices = ((row, i), (row, j), (row + 1, j), (row + 1, i))
            verts = [rings[r, c] for r, c in indices]
            ns = np.array([normals[r, c] for r, c in indices])
            # Bare metal is confined to the nose; the return face stays graphite.
            mat = STEEL if max(chord[i], chord[j]) <= .042 else (CAST if i < 16 else WELL)
            form.facet(verts, mat, ns.mean(axis=0), smooth=ns)
    for r, up in ((0, -1), (-1, 1)):
        # Cover the ends chordwise so a fan cannot bridge the concave pressure face.
        ring = rings[r]
        form.facet([ring[0], ring[1], ring[-1]], WELL, [0, 0, up])
        for i in range(1, 15):
            form.facet([ring[i], ring[i + 1], ring[-i - 1], ring[-i]], WELL, [0, 0, up])
        form.facet([ring[15], ring[16], ring[17]], WELL, [0, 0, up])


def build_vanes(form):
    """Append the cassette and its four blades to an existing shoulder Form."""
    form.tag = "06 folded landing shoes and upper clamping channel"
    bed(form)
    retainer(form)
    form.tag = "06 four cambered cooling vanes with rolled noses"
    for index in range(4):
        blade(form, FIRST_FRONT + PITCH * index)
