# TL26 helm side locker A, formal (Claude): the change list (data/change-list.json), built from split.json, check.json, collision-diff.json and placements.json of the work dir.
# Usage: python -B hlf_changes.py <work dir>
import sys, os, json
sys.dont_write_bytecode = True
W = sys.argv[1]; j = os.path.join; L = lambda f: json.load(open(j(W, 'data', f), encoding='utf-8'))
SP, CK, CD, PL = L('split.json'), L('check.json'), L('collision-diff.json'), L('placements.json')
IC, DP, SL, MP = 'SM_TL26_Interior_Crew', 'SM_TL26_HelmLockerDoor', 'SM_TL26_HelmLockerSled', 'SM_TL26_HelmLockerRailMid'
FB = CK['fbx']
WHAT = {'hl_cavity': '柜内舱：底、顶、背、两端内壁（x 982.8–1058.8，y −444.8…−413.2，z 6–56.8）', 'hl_front_frame': '正面框板（开口四周，y −412，接原柜体外包络）', 'hl_front_return': '开口四边回边（深 1.2）',
        'hl_a_hinge_knuckle_rnd': '框侧合页节 2 节（z 18.1–29、40.1–51）', 'hl_a_hinge_leaf': '框侧合页叶片（明装，x 1056.1–1058.4）', 'hl_a_rail_fixed': '两根三节导轨的固定节（x 992 / 1042）',
        'hl_a_sled_stop_block': '舱底止挡块（托架 25 cm 处挡住）', 'hl_a_sled_bumper': '背板橡胶缓冲块（托架收回时离 0.1）', 'hl_fix_foot': '两只地脚角码（x 1004 / 1032）', 'hl_fix_bolt_rnd': '地脚角码螺栓 8 颗',
        'hl_fix_wall_bracket': '两只背顶墙码（x 940 / 1040，接舷侧内衬）',
        'hl_a_door': '门板（2.0 深翻边盒，缝 0.3）', 'hl_a_door_back': '门背板', 'hl_a_door_pull': '门自由边指槽', 'hl_a_door_stop_tab': '门侧止挡片（95° 顶框立柱）',
        'hl_a_hinge_knuckle_door_rnd': '门侧合页节 2 节（z 7–18、29.1–40）', 'hl_a_hinge_leaf_door': '门侧合页叶片',
        'hl_a_sled_tray': '托盘', 'hl_a_sled_front': '托架前脸', 'hl_a_sled_pull': '前脸拉手横杆', 'hl_a_sled_stop_tab': '托盘下止挡片', 'hl_a_module': '设备模块', 'hl_a_module_vent': '模块散热格栅',
        'hl_a_rail_inner': '两根导轨的内节（随托架）', 'hl_a_rail_mid': '两根导轨的中节（半行程）'}
import numpy as np
D = np.load(j(W, 'data', 'pieces.npz')); NEW = D['isNew'].astype(bool); ZP = {}
for pc, z in zip(D['piece'].astype(str)[NEW], D['zone'].astype(str)[NEW]): ZP.setdefault(pc, {}); ZP[pc][z] = ZP[pc].get(z, 0) + 1
row = lambda part, pc, n: {'part': part, 'piece': pc, 'faces': n, 'what': WHAT[pc]}
CH = {'schema': 'tl26-change-list/1', 'base': 'candidate-duty-window-lining-b (SHA256SUMS dc9a1e65; Interior_Crew 79c8b3e2)', 'study': 'preview-helm-side-locker A (SHA256SUMS 97b36e7d)',
      'removed': [{'part': IC, 'piece': 'helm_side_locker', 'faces': SP['droppedFaces'], 'triangles': SP['droppedTriangles'], 'what': '原侧柜正面整块板（y −412）；柜顶、背板、两端面保留不动'}],
      'addedFixed': [row(IC, pc, n) for pc, n in sorted(SP['fixedNewPieces'].items())],
      'newParts': {p: {'faces': SP['moving'][p]['faces'], 'triangles': SP['moving'][p]['triangles'], 'pieces': [row(p, pc, n) for pc, n in sorted(SP['moving'][p]['pieces'].items())],
                       'fbx': 'fbx/%s.fbx' % p, 'sha256': FB[p]['candidate']['sha256']} for p in (DP, SL, MP)},
      'reissued': {IC: {'base': FB[IC]['base'], 'candidate': FB[IC]['candidate'], 'polygonsEqualToBase': FB[IC]['polygonsEqualToBase'], 'polygonsRemoved': FB[IC]['polygonsRemoved'], 'polygonsAdded': FB[IC]['polygonsAdded']}},
      'mechanisms': [{'id': m['id'], 'type': m['type'], 'range': m.get('rangeDeg', m.get('rangeCm')), 'requires': m.get('requires')} for m in PL['mechanisms']], 'states': sorted(PL['states']),
      'collision': {'removed': [b['name'] for b in CD['removed']], 'addedFixed': [b['name'] for b in CD['added']], 'addedMoving': [b['name'] for b in CD['addedMoving']], 'countsBefore': CD['baseCounts'], 'countsAfter': CD['counts']},
      'unchanged': ['侧柜外包络 x 900–1060、y −446…−412、z −0.6…58（新件只有合页节、止挡片和地脚角码凸出正面，最远到 y −409.4）', '副座壁座、罩板、铰座、座盘机构 helm_jump_seat',
                    '驾驶台、驾驶座、值班台后观察窗内衬', 'SM_TL26_Interior_Sample、HelmSeat、ArchiveCore 和其他部件', '材质槽 MI_TL26_Surface 和区色表，无新贴图'],
      'materials': {'slot': 'MI_TL26_Surface', 'newTexture': False, 'zoneFacesPerPiece': ZP}}
json.dump(CH, open(j(W, 'data', 'change-list.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('CHANGES', len(CH['addedFixed']), {p: v['faces'] for p, v in CH['newParts'].items()}, CH['collision']['countsAfter'])
