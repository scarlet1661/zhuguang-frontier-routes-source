# probe: world layout around the box, r1 tracks in the closing half
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
np.set_printoptions(precision=2, suppress=True, linewidth=200)
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'source'))
from cp_core import *
from cp_grips import setup, HOLD, M1, LID, LATCH, PLUG, GRIP
art = os.path.abspath(sys.argv[1]); out, rig, sc, HS = setup(art, 'fix')
print('Mm', sc.Mm)
def wbox(piece, m, part=None):
    for i, b in enumerate(sc.boxes):
        if b['piece'] == piece and (part is None or b['part'] == part):
            Mw = sc.M(b['key'], m); c = np.array([[x, y, z] for x in (b['lo'][0], b['hi'][0]) for y in (b['lo'][1], b['hi'][1]) for z in (b['lo'][2], b['hi'][2])]); w = hp(Mw, c); print(' ', sc.name(i), 'm', m, 'world lo', w.min(0), 'hi', w.max(0), 'auth', b['lo'], b['hi'])
for pc in ('mr_a_pushbar', 'mq_m_front_bar', 'mq_m_rear_bar', 'mq_m_handle', 'mq_m_tbox_wall_left', 'mq_m_tbox_wall_right', 'mq_m_tbox_wall_near', 'mq_m_tbox_wall_far', 'mq_s_keeper_hood', 'mq_s_stop_post'): wbox(pc, 0)
for m in (0, 6, 12, 18, 32, 42): wbox('mq_r_wing', m); wbox('mq_r_tongue', m)
for m in (0, 18, 32, 42): wbox('mq_t_lid', m); wbox('mq_t_lid_lip', m)
for m in (42, 60, 78, 100): wbox('mq_g_plate', m); wbox('mq_p_body', m)
print('pieces', sorted(set(b['piece'] for b in sc.boxes)))
Z = np.load(os.path.join(out, 'work', 'perf_r1.npz')); DM = Z['DM']; MECH = Z['MECH']; HL, HR = Z['HL'], Z['HR']; MEAS = json.loads(str(Z['meas']))
bi = rig.bi; H = rig.H
for p in list(range(296, 400, 4)):
    wl = hp(DM[p][bi('hand_l')], H['hand_l']); wr = hp(DM[p][bi('hand_r')], H['hand_r']); tl = hp(DM[p][bi('hand_l')], rig.TL['hand_l']); tr = hp(DM[p][bi('hand_r')], rig.TL['hand_r'])
    print(p, 'mech', MECH[p], 'L wrist', wl, 'tip', tl, '| R wrist', wr, 'tip', tr, 'R', [round(MEAS[p]['arm_r'][x], 1) for x in ('ext', 'side', 'pron', 'elbow')], 'L', [round(MEAS[p]['arm_l'][x], 1) for x in ('ext', 'side', 'pron', 'elbow')])
for p in (150, 210):
    print(p, 'shoulders', MEAS[p]['arm_l']['shoulder'], MEAS[p]['arm_r']['shoulder'], 'pelvis', MEAS[p]['pelvis'], 'head', hp(DM[p][bi('head')], H['head']), 'elbowR', MEAS[p]['arm_r']['elbowPos'])
print('HA', rig.HA, 'LA', rig.LA, 'hand tail', rig.TL['hand_r'] - rig.H['hand_r'])
