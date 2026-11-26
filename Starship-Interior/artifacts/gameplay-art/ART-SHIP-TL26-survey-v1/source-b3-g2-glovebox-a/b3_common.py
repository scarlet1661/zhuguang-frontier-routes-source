# ART-SHIP-TL26 TL26-BATCH-03 (Claude): constants and frames shared by the layouts, the checks and the shot lists. UE cm, +X forward, +Y starboard,
# +Z up, deck Z 0, bench tops Z 90. Every movable part is authored in the ship frame at one physically valid pose (its node sits at the ship origin
# like every other part); the other poses are 4x4 ship-frame transforms relative to that authored pose (data/placements.json).
import math
import numpy as np
IS, P_HD = 'SM_TL26_Interior_Sample', 'SM_TL26_Probe_Head'
P_CART, P_CAR, P_SM, P_SC, P_ARM, P_LAT, P_KNB = 'SM_TL26_SampleCartridge', 'SM_TL26_CoreCarrier', 'SM_TL26_SampleMain', 'SM_TL26_SampleControl', 'SM_TL26_CradleArm', 'SM_TL26_CradleLatch', 'SM_TL26_CradleKnob'
P_GD, P_GL, P_GT, GLS = 'SM_TL26_GloveboxDoor', 'SM_TL26_GloveboxLatch', 'SM_TL26_GloveboxTray', 'SM_TL26_Glass'
GB_DOOR_UP, GB_LATCH_BACK, GB_TRAY_DRAW = 22.5, 2.0, 24.0      # glovebox: side door slides up, its latch tongue draws back first, the work tray draws out towards -Y
P_CAS, P_SLD, P_BM, P_BC, P_TS, P_CUP ='SM_TL26_ArchiveCassette', 'SM_TL26_ArchiveSlide', 'SM_TL26_CassetteBarMain', 'SM_TL26_CassetteBarControl', 'SM_TL26_ThinSection', 'SM_TL26_SampleCup'
# ---------------------------------------------------------------- probe head, stowed (as staging-p0 / batch 02 group 1)
SLEW = np.array([900.0, 280.0]); J1Z = 135.0; L1, L2, L3 = 200.0, 190.0, 45.0; AX = 17.3
def probe_frames(psi, a1, a2, a3):
    e = np.array([math.cos(math.radians(psi)), math.sin(math.radians(psi)), 0.0]); z = np.array([0, 0, 1.0]); n = np.cross(e, z); d = lambda a: e * math.cos(math.radians(a)) + z * math.sin(math.radians(a))
    def FR(o, x): M = np.eye(4); M[:3, 0] = x; M[:3, 1] = n; M[:3, 2] = np.cross(x, n); M[:3, 3] = o; return M
    J1 = np.array([SLEW[0], SLEW[1], J1Z]); J2 = J1 + L1 * d(a1); J3 = J2 + L2 * d(a2); return {'upper': FR(J1, d(a1)), 'fore': FR(J2, d(a2)), 'head': FR(J3, d(a3))}
HEAD0 = probe_frames(-90.0, 0.0, 180.0, 0.0)['head']
# cartridge = sampler rod + sample canister + carrying handle (head frame: a along the axis, tip at a = 45; the axis lies at b = AX, c = 0)
A_ROD0, A_ROD1, A_CAN0, A_FLOOR, A_TIP, R_ROD, R_CAN, R_BORE = 7.0, 33.0, 33.4, 34.6, 45.0, 6.5, 9.0, 8.0
A_NOTCH, A_SCAL = 43.4, 41.4                                   # the key notch and the two finger scallops cut back from the tip
R_CAR_O, R_CAR_I, R_RING_I, A_CAR0, A_PLATE1, A_RING0, A_CAR1 = 7.7, 7.2, 6.7, 35.0, 35.6, 43.8, 44.6      # core carrier inside the bore
R_CORE = 6.5                                                    # the drilled core (both samples keep this arc)
# ---------------------------------------------------------------- bench cradle on prep_bench_forward
BENCH = 90.0; CX, AXZ, Y0A = 621.0, 107.0, 198.0                # cartridge axis: X, height; Y of head-frame station a = Y0A + a (tip at Y 243, pointing +Y)
DRAW = 12.0                                                     # carrier drawn out on to the run-out rest
ARM_PIVOT = np.array([CX + 12.2, 0.0, 108.6]); ARM_OPEN = 100.0  # hinge pin axis along Y on the wall side
LAT_PIVOT = np.array([CX - 13.6, 0.0, 105.6]); LAT_OPEN = -70.0; KNOB_LIFT = 1.2  # swing bolt on the operator side; its knob is slackened by KNOB_LIFT along the bolt before the bolt swings out
def rot_y(pivot, deg):
    t = math.radians(deg); c, s = math.cos(t), math.sin(t); R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]); M = np.eye(4); M[:3, :3] = R; M[:3, 3] = np.asarray(pivot, float) - R @ np.asarray(pivot, float); return M
def rot_x(pivot, deg):
    t = math.radians(deg); c, s = math.cos(t), math.sin(t); R = np.array([[1, 0, 0], [0, c, -s], [0, s, c]]); M = np.eye(4); M[:3, :3] = R; M[:3, 3] = np.asarray(pivot, float) - R @ np.asarray(pivot, float); return M
def trans(v): M = np.eye(4); M[:3, 3] = v; return M
def m_cradle():
    """stowed head frame -> lying on the cradle: half a turn about Z (axis towards +Y, handle up), tip centre to (CX, Y0A + A_TIP, AXZ)"""
    R = np.diag([-1.0, -1.0, 1.0]); tip0 = HEAD0[:3, 3] + A_TIP * HEAD0[:3, 0] + AX * HEAD0[:3, 1]; M = np.eye(4); M[:3, :3] = R; M[:3, 3] = np.array([CX, Y0A + A_TIP, AXZ]) - R @ tip0; return M
M_CR = m_cradle()
# ---------------------------------------------------------------- archive cassette (master = column 1, row 1 of the batch 02 rack), authored half out
PULL = 16.0; NEST_Y0 = 514.8; NEST_Y, NEST_Z = NEST_Y0 - PULL, 100.3; MAIN_X0, CTRL_X0 = 249.2, 280.8      # NEST_Y0 = channel axis with the cassette pushed in
def frame4(o, s, u): M = np.eye(4); M[:3, 0] = s; M[:3, 1] = u; M[:3, 2] = np.cross(s, u); M[:3, 3] = o; return M
# sample frames: origin = centre of the flat end, s = core axis towards the fracture, u = the side the fracture faces
F_MAIN = frame4((MAIN_X0, NEST_Y, NEST_Z), (1.0, 0, 0), (0, -1.0, 0)); F_CTRL = frame4((CTRL_X0, NEST_Y, NEST_Z), (-1.0, 0, 0), (0, -1.0, 0))       # in the nests the fractures face the analyst (-Y) and each other
XBM, XBC = 251.4, 277.8                                         # hold-down bars of the two nests (X centres), over the full-length top of each core
CAS_TRAVEL, HINGE_Y0, HINGE_Z, BAR_OPEN = 28.0, 524.2, 107.3, -100.0     # cassette travel to the stops; bar hinge (cassette pushed in); opening angle about +X
def f_in_carrier(draw=0.0, on='cradle'):
    """sample lying in the carrier trough (flat end at the end plate, fracture towards the open front and upwards)"""
    F = frame4((CX, Y0A + A_PLATE1 + 0.4 + draw, AXZ - R_CAR_I + R_CORE + 0.02), (0, 1.0, 0), (0, 0, 1.0)); return F if on == 'cradle' else np.linalg.inv(M_CR) @ F
def place(F_target, F_auth): return F_target @ np.linalg.inv(F_auth)
ml = lambda M: [[round(float(v), 6) for v in r] for r in np.asarray(M)]
