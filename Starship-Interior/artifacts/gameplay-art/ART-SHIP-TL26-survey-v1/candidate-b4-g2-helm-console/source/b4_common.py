# ART-SHIP-TL26 TL26-BATCH-04 (Claude): frames and constants shared by the layouts, the checks and the shot lists. UE cm, +X forward, +Y starboard,
# +Z up, deck Z 0, ground Z -205.
import math
import numpy as np
P_RAMP, P_REXT, IC, P_SEAT = 'SM_TL26_BoardingRamp', 'SM_TL26_BoardingRampLower', 'SM_TL26_Interior_Crew', 'SM_TL26_HelmSeat'
# ---------------------------------------------------------------- boarding ramp (port side of the crew hull, X 740.5 .. 839.5): the frame of staging-p0
# s runs from the sill (the hinge line) to the head of the door, v is the normal of the tread (into the room when closed, up when deployed)
SILL = np.array([0.0, -459.22472063, -6.07142857]); TOPP = np.array([0.0, -436.04031967, 213.57142857]); RAMP_L = float(np.linalg.norm(TOPP - SILL)); CD = (TOPP - SILL) / RAMP_L; CIN = np.array([0.0, CD[2], -CD[1]])
RX0, RX1 = 740.5, 839.5; TREAD_V = 2.0; EXT_TRAVEL = 102.3; GROUND = -205.0
REVEAL = 0.618                                                 # the hull reveal at sill and head leans 0.618 cm of s per cm of v into the door outline (measured on reveal_boarding_door)
def rloc(P): P = np.asarray(P, float); return np.c_[P[:, 0], (P - SILL) @ CD, (P - SILL) @ CIN]
def rpt(x, s, v): return np.array([x, 0.0, 0.0]) + SILL + s * CD + v * CIN
def trans(v): M = np.eye(4); M[:3, 3] = v; return M
ml = lambda M: [[round(float(v), 6) for v in r] for r in np.asarray(M)]
# ---------------------------------------------------------------- helm (staging-p0 / batch 02)
EYE_SEAT = np.array([1012.0, -230.0, 120.0]); HELM_BOX = ((1078.0, -338.0, 0.0), (1128.0, -190.0, 74.0)); SCREEN_OLD = ((1116.0, -322.0, 74.0), (1124.0, -206.0, 102.0))
SIGHT_K = (120.0 - 102.0) / (1116.0 - 1012.0)                  # slope of the seated sight line over the old top edge of the screen
