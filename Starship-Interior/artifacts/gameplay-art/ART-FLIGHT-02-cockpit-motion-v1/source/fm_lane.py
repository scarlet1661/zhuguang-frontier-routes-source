# ART-FLIGHT-02 (Claude, MAIN285 follow-up): proposal approach lane - gates of the existing FLIGHT-01 nav buoy along the arrival axis.
# The runtime arrival runs exactly on the port axis (origin - back x 50 km -> origin - back x 300 m, lateral 0 m; checked in track.json),
# so the lane is fixed port data, not route data: gate i sits at origin - back x (localGate + first + i x spacing), its members on a ring
# of radiusM around the axis at membersDeg (0 = port right, 90 = port up); members on the port-left half carry the port (amber) beacon,
# the others the starboard (teal) one, as the installed pairs. Pure numpy so Blender can import it.
import math
import numpy as np


def lane_points(cfg, frame):
    """cfg = fm_params proposal.approachLane, frame = track.json destinationFrame (numpy); returns [{gate, memberDeg, side, pos}]"""
    O, R, U, B = (np.asarray(frame[k], float) for k in ('origin', 'right', 'up', 'back')); out = []
    s = cfg['firstM']; g = 1
    while s <= cfg['lastM'] + 1e-6:
        c = O - B * (cfg['localGateM'] + s)
        for a in cfg['membersDeg']:
            ra = math.radians(a); out.append({'gate': g, 'memberDeg': a, 'side': 'right' if math.cos(ra) > 0 else 'left',
                                              'pos': c + (R * math.cos(ra) + U * math.sin(ra)) * cfg['radiusM']})
        s += cfg['spacingM']; g += 1
    return out
