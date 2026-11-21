# 砾环右壁 N1-N3 model (Claude): stage candidate-right-wall-shoulder-p0 in <name>.building.
import sys, os, shutil, json, hashlib
sys.dont_write_bytecode = True
G = os.path.dirname(os.path.abspath(__file__)); DR = os.path.join(os.path.dirname(G), 'drift')
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-11-belt-mine-worksite-v1'
D = os.path.join(ART, 'candidate-right-wall-shoulder-p0.building'); DES = os.path.join(ART, 'design-right-wall-shoulder-p0')
assert not os.path.exists(D) and not os.path.exists(D[:-9])
for s in ('fbx', 'views', 'data', 'source'): os.makedirs(os.path.join(D, s))
def cp(a, b, base=G): shutil.copyfile(os.path.join(base, a), os.path.join(D, b))
cp('fbx/SM_MineRock_Foreground719.fbx', 'fbx/SM_MineRock_Foreground719.fbx')
cp('m6_near.png', 'views/approach-near_model_720.png'); cp('m6_far.png', 'views/approach-far_model_720.png'); cp('m6_native.png', 'views/near-before-after_native-crop.png'); cp('m6_far_zoom.png', 'views/far-before-after_zoom5x.png')
cp('views/section-y-70_design-draft.png', 'views/section-y-70_selected-design.png', DES)
cp('fbx/SM_MineRock_Foreground719-report.json', 'data/fbx-report.json'); cp('m4_check.json', 'data/model-check.json'); cp('coplanar-check.json', 'data/coplanar-check.json')
cp('m6_near.json', 'data/render-near.json'); cp('m6_far_raw.json', 'data/render-far.json'); cp('m6_far_hull.json', 'data/far-hull-restore.json'); cp('data/design-params.json', 'data/design-params.json', DES)
for f in ('m2_prep.py', 'm3_carve_bl.py', 'm4_check.py', 'm5_fbx.py', 'm6_render.py', 'l12_shipmask.py', 'l7_native.py', 'l11_farzoom.py', 'm7_stage.py'): cp(f, 'source/' + f)
for f in ('g1_scene.py', 'g6_limit.py'): cp(f, 'source/' + f, DR)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); fb = sha(os.path.join(D, 'fbx', 'SM_MineRock_Foreground719.fbx'))
bind = {
 "row": "belt_mine/foundation574/rock00 (Starship-Unreal-Lab/Content/World428/Data/assembly.json :3914)",
 "current": {"visualAsset": "/Game/Inspection660/SM_MineRock_Foreground", "fbx": "Starship-Unreal-Lab/Automation/Evidence/Foreground660/SM_MineRock_Foreground.fbx", "sha256": sha(r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\Foreground660\SM_MineRock_Foreground.fbx')},
 "proposed": {"visualAsset": "/Game/Inspection719/SM_MineRock_Foreground719", "fbx": "fbx/SM_MineRock_Foreground719.fbx", "sha256": fb,
              "import": "same settings as the Foreground660 display import: one LOD, no generated collision needed (display only), two material slots in template order 0 MI_W13_RockMass -> MI_CavernNaturalPhoto, 1 MI_W11_CutFace -> MI_CavernCut"},
 "unchanged": ["row asset (query / collision) /Game/World428/RockStation613/LaunchChannel/SM_W14_MotherRock", "row origin, axes, scale, forcedLod 1, boundsUeCm", "all other rows"],
 "engineCheck": "WayfarerOuterArt.cpp :87-99: MineRim requires VisualPath == /Game/Inspection660/SM_MineRock_Foreground, one LOD, display bounds == query bounds within 0.03 cm. The new display keeps the template bounds (max delta 0.0015 cm), one LOD.",
 "whitelistPatchText": "WayfarerOuterArt.cpp :89  VisualPath==TEXT(\"/Game/Inspection660/SM_MineRock_Foreground\");  ->  (VisualPath==TEXT(\"/Game/Inspection660/SM_MineRock_Foreground\")||VisualPath==TEXT(\"/Game/Inspection719/SM_MineRock_Foreground719\"));",
 "alternative": "re-import this FBX over /Game/Inspection660/SM_MineRock_Foreground (no code change, replaces the installed display asset; engineering's choice)",
 "rollback": "set the row's visualAsset back to /Game/Inspection660/SM_MineRock_Foreground (and drop the whitelist alternative); the Foreground660 asset is untouched by option 1",
 "collisionNote": "collision stays the query mother rock, which still fills the carved notch / face region; the region lies off the approach route (734 m frame, right of the bow, x 262-300 m site); no proxy proposed",
 "author": "Claude; text only, no engineering file edited"}
json.dump(bind, open(os.path.join(D, 'data', 'binding.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
CAP = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\BinFold715\normal\shipping\720'
json.dump({v: {"composite": "views/%s_model_720.png" % v, "kind": "CPU composite of the delivered FBX over the real Shipping capture; unchanged pixels bit-identical; not an engine capture",
               "baseFrame": "Starship-Unreal-Lab/Automation/Evidence/BinFold715/normal/shipping/720/%s.png" % v, "baseSha256": sha(os.path.join(CAP, v + '.png'))} for v in ('approach-near', 'approach-far')},
          open(os.path.join(D, 'data', 'frame-sources.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('staged', fb[:8])
