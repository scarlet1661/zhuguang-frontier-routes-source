# TL26 helm door B, formal (Claude): the change list (data/change-list.json), built from split.json, check.json, collision-diff.json and placements.json of the work dir.
# Usage: python -B dhf_changes.py <work dir>
import sys, os, json
import numpy as np
sys.dont_write_bytecode = True
W = sys.argv[1]; j = os.path.join; L = lambda f: json.load(open(j(W, 'data', f), encoding='utf-8'))
SP, CK, CD, PL = L('split.json'), L('check.json'), L('collision-diff.json'), L('placements.json')
IC, DH, DG = 'SM_TL26_Interior_Crew', 'SM_TL26_DoorHelm', 'SM_TL26_DoorHelmGlass'; FB = CK['fbx']
WHAT = {'dh_jamb_lip': '门框边：墙皮 1.0（x 876–877 / 883–884），在袋口 y −315、接收侧 y −225 和门头 z 200', 'dh_pocket': '墙袋内衬：两壁 x 877 / 883（槽宽 6.0）、袋底 y −412，高 0–203.5',
        'dh_head_channel': '门头槽：z 200–203.5 两壁 + 槽顶，从袋底通到接收框', 'dh_track_rail': '吊轨 x 879.3–880.7，z 202–203.5，y −411.5…−223.95', 'dh_receiver': '接收槽：两壁 + 槽底 y −223.45（铝）',
        'dh_receiver_fin': '接收槽两侧翅片密封（y −225…−224）', 'dh_mouth_wiper': '袋口两条刮条（y −316.4…−315.05，z 4.5–200）', 'dh_floor_guide': '袋口地面两根导向柱（z 0–4，石墨）',
        'dh_b_casing': '门套：两面各一圈，凸出 1.2、宽 5.0（liner_tech）',
        'dh_b_edge': '门扇芯边：门芯 3.2（x 878.4–881.6），前后缘 0.4 倒角，顶底面', 'dh_b_skin': '门扇两面门皮（开窗洞和拉手洞）', 'dh_b_pull': '两面凹拉手（深 1.0，y −236…−232，z 95–125）',
        'dh_b_edge_seal': '门前缘密封条 1.6 × 0.8（合门离槽底 0.05）', 'dh_b_win_frame': '观察窗压框（铝）：两面各一圈，凸出门芯 0.6、宽 2.0、压过洞口 0.8', 'dh_b_win_bead': '玻璃胶条：压框和玻璃之间 1.3',
        'dh_b_hanger': '门顶两组吊挂小车（每组两片侧板，骑在吊轨两侧，石墨）', 'dh_b_pane': '观察窗玻璃 0.6（y −278…−264，z 112–176）'}
D = np.load(j(W, 'data', 'pieces.npz')); NEW = D['isNew'].astype(bool); ZP = {}
for pc, z in zip(D['piece'].astype(str)[NEW], D['zone'].astype(str)[NEW]): ZP.setdefault(pc, {}); ZP[pc][z] = ZP[pc].get(z, 0) + 1
row = lambda part, pc, n: {'part': part, 'piece': pc, 'faces': n, 'what': WHAT[pc]}
CH = {'schema': 'tl26-change-list/1', 'base': 'candidate-helm-side-locker-a (SHA256SUMS f97c3c8f; Interior_Crew 12f4ad30); leaf base staging-p0/fbx/SM_TL26_DoorHelm.fbx (621efedd)',
      'study': 'preview-helm-door B (SHA256SUMS 00fc1e0f)',
      'removed': [{'part': IC, 'piece': 'bulkhead_helm', 'faces': SP['droppedFacesInteriorCrew'], 'triangles': SP['droppedTrianglesInteriorCrew'], 'what': '门洞三块平回边（y −315、z 200、y −225 的密封色面）；舱壁其他面不动'},
                  {'part': DH, 'piece': '(P0 leaf)', 'faces': 6, 'triangles': SP['droppedLeafTriangles'], 'what': 'P0 4 cm 平板门扇整件换掉（同名部件重出）'}],
      'addedFixed': [row(IC, pc, n) for pc, n in sorted(SP['fixedNewPieces'].items())],
      'parts': {DH: {'status': 'reissued (whole part replaced)', 'faces': SP['moving'][DH]['faces'], 'triangles': SP['moving'][DH]['triangles'], 'pieces': [row(DH, pc, n) for pc, n in sorted(SP['moving'][DH]['pieces'].items())],
                     'fbx': 'fbx/%s.fbx' % DH, 'sha256': FB[DH]['candidate']['sha256']},
                DG: {'status': 'new part (moving, glass material M_Glass_TwoSided)', 'faces': SP['moving'][DG]['faces'], 'triangles': SP['moving'][DG]['triangles'], 'pieces': [row(DG, pc, n) for pc, n in sorted(SP['moving'][DG]['pieces'].items())],
                     'fbx': 'fbx/%s.fbx' % DG, 'sha256': FB[DG]['candidate']['sha256']}},
      'reissued': {IC: {'base': FB[IC]['base'], 'candidate': FB[IC]['candidate'], 'polygonsEqualToBase': FB[IC]['polygonsEqualToBase'], 'polygonsRemoved': FB[IC]['polygonsRemoved'], 'polygonsAdded': FB[IC]['polygonsAdded']},
                   DH: {'base': FB[DH]['base'], 'candidate': FB[DH]['candidate'], 'polygonsRemoved': FB[DH]['polygonsRemoved'], 'polygonsAdded': FB[DH]['polygonsAdded']}},
      'mechanisms': [{'id': m['id'], 'type': m['type'], 'parts': sorted(m['parts']), 'rangeCm': m['rangeCm'], 'slideUECm': m['slideUECm'], 'note': m['unchangedFromStagingP0']} for m in PL['mechanisms']], 'states': sorted(PL['states']),
      'collision': {'removed': [], 'addedFixed': [b['name'] for b in CD['added']], 'addedMoving': [], 'noBox': sorted(k for k in CD['noBox'] if k != 'overDoorway'), 'countsBefore': CD['baseCounts'], 'countsAfter': CD['counts']},
      'unchanged': ['门洞 y −315…−225（净宽 90.0）、高 200，门扇外包络 y −316.5…−223.5、z 0.6…201.5，行程 −Y 93（door_helm）', 'bulkhead_helm 其他面、前室和驾驶舱的其他件',
                    'SM_TL26_Glass（只移出选稿里借放的窗玻璃；正式件的固定玻璃部件不变，这次不重出）', 'SM_TL26_Interior_Sample、HelmSeat、ArchiveCore、侧柜三件和其他部件', '材质槽 MI_TL26_Surface / M_Glass_TwoSided 和区色表，无新贴图'],
      'materials': {'slots': {IC: 'MI_TL26_Surface', DH: 'MI_TL26_Surface', DG: 'M_Glass_TwoSided'}, 'newTexture': False, 'zoneFacesPerPiece': ZP}}
json.dump(CH, open(j(W, 'data', 'change-list.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('CHANGES', len(CH['addedFixed']), {p: v['faces'] for p, v in CH['parts'].items()}, CH['collision']['countsAfter'])
