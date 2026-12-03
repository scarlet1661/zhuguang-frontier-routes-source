# TL26 three-group refinement study (Claude): shots (1280 x 720, same camera and lights for every tag of a group).
#   w_full  material preview, R3_rest_to_watch start (-50, -305) standing eye 162 (staging-p0 eyeStanding) = the rest cabin entry side, lens of the existing r3_stand camera (hfov 83),
#           rest door open, glass hidden; wd_cams.py: no existing camera sees the wardrobe, this route eye sees it best (author camera on the route, not a client camera)
#   d_full  material preview, R1_analyst neck exit (250, 150) standing eye 162, looking aft-starboard at the record desk (no existing camera sees the desk)
#   s_full  material preview, same standing eye (250, 150, 162) looking at the stool in front of the analysis bench (LAB_bench_wide shows the stool only 83 px wide)
#   w_obl / d_obl / s_obl  grey, whole ship, oblique author cameras inside the room (recorded here), to read joints and use
# Tags: now (current ship); WA WAo WB WBo (wardrobe closed / open); DA DB; SAu SAp SBu SBp (stool in use / parked)
# Usage: python -B wd_shots.py <out json>
import sys, json
sys.dont_write_bytecode = True
H = ['SM_TL26_Glass']
SH = [{'name': 'w_full', 'kind': 'look', 'eye': [-50.0, -305.0, 162.0], 'target': [111.0, -125.0, 95.0], 'hfov': 83, 'tags': ['now', 'WA', 'WAo', 'WB', 'WBo'], 'state': {'door_rest': 't1'}, 'hide': H,
       'note': 'R3_rest_to_watch start (-50, -305), standing eye 162, r3_stand lens hfov 83; rest door open, glass hidden'},
      {'name': 'w_obl', 'kind': 'grey', 'eye': [160.0, -335.0, 115.0], 'target': [100.0, -145.0, 105.0], 'hfov': 90, 'tags': ['now', 'WA', 'WAo', 'WB', 'WBo'], 'state': {'door_rest': 't1'}, 'hide': H, 'exposure': -1.6,
       'note': 'grey, wide, low from the rest cabin floor next to the rest door (160, -335), eye 115, looking aft-starboard: fore end panel, hinge / pivot and track, crown to the liner, kick and deck cleat, leaf thickness; open: the A leaf in front of the doorway side, the B stack at the fore end'},
      {'name': 'd_full', 'kind': 'look', 'eye': [250.0, 150.0, 162.0], 'target': [26.8, 350.0, 55.7], 'hfov': 70, 'tags': ['now', 'DA', 'DB'], 'state': {}, 'hide': H,
       'note': 'R1_analyst neck exit (250, 150), standing eye 162, looking at the record desk'},
      {'name': 'd_obl', 'kind': 'grey', 'eye': [120.0, 235.0, 110.0], 'target': [25.0, 300.0, 55.0], 'hfov': 70, 'tags': ['now', 'DA', 'DB'], 'state': {}, 'hide': H, 'exposure': -1.0,
       'note': 'grey, low from the y 262 end on the user side: nosing section, knee space, support, board dock / pocket'},
      {'name': 's_full', 'kind': 'look', 'eye': [250.0, 150.0, 162.0], 'target': [305.0, 292.0, 45.0], 'hfov': 60, 'tags': ['now', 'SAu', 'SAp', 'SBu', 'SBp'], 'state': {}, 'hide': H,
       'note': 'R1_analyst neck exit (250, 150), standing eye 162, looking at the stool and the analysis bench face'},
      {'name': 's_obl', 'kind': 'grey', 'eye': [215.0, 360.0, 110.0], 'target': [300.0, 292.0, 35.0], 'hfov': 62, 'tags': ['now', 'SAu', 'SAp', 'SBu', 'SBp'], 'state': {}, 'hide': H, 'exposure': -1.0,
       'note': 'grey, low from the +y side between the stool and the desk: shell-to-support joint, foot ring / footrest, docking against the bench face'}]
json.dump({'placements': {}, 'details': {}, 'shots': SH}, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('WD_SHOTS ok')
