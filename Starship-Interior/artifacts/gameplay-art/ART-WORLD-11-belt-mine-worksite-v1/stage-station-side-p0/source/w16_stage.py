# 砾环 whole mother rock reshape (Claude): stage stage-station-side-p0 in <name>.building.
import sys, os, shutil, json, hashlib
sys.dont_write_bytecode = True
W = os.path.dirname(os.path.abspath(__file__)); L = os.path.join(os.path.dirname(W), 'ledge')
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-11-belt-mine-worksite-v1'
D = os.path.join(ART, 'stage-station-side-p0.building'); assert not os.path.exists(D) and not os.path.exists(D[:-9])
for s in ('fbx', 'views', 'data', 'source'): os.makedirs(os.path.join(D, s))
def cp(a, b, base=W): shutil.copyfile(os.path.join(base, a), os.path.join(D, b))
cp('fbx/SM_MineRock_Foreground721.fbx', 'fbx/SM_MineRock_Foreground721.fbx')
cp('f7_far_pair.png', 'views/approach-far_before-after_720.png'); cp('f7_berth_pair.png', 'views/berth-wide_before-after_720.png')
cp('f7_far_after.png', 'views/approach-far_model-preview_720.png'); cp('f7_berth_after.png', 'views/berth-wide_model-preview_720.png')
cp('p7.json', 'data/design-params.json'); cp('p7_checks.json', 'data/model-check.json'); cp('coplanar-check.json', 'data/coplanar-check.json'); cp('fbx/SM_MineRock_Foreground721-report.json', 'data/fbx-report.json')
cp('f7_far.json', 'data/render-approach-far.json'); cp('f7_berth.json', 'data/render-berth-wide.json')
for f in ('w1_scene.py', 'w8_params.py', 'w10_poly.py', 'w9_build_bl.py', 'w13_checks.py', 'w12_render.py', 'w14_conv.py', 'w16_stage.py', 'w17_box.py', 'w18_proxies.py', 'w19_addbox.py'): cp(f, 'source/' + f)
cp('p7_proxies.json', 'data/collision-proxies.json')
cp('m5_fbx.py', 'source/m5_fbx.py', L)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); fb = sha(os.path.join(D, 'fbx', 'SM_MineRock_Foreground721.fbx'))
bind = {
 "row": "belt_mine/foundation574/rock00 (Starship-Unreal-Lab/Content/World428/Data/assembly.json :3914)",
 "current": {"visualAsset": "/Game/Inspection660/SM_MineRock_Foreground", "fbx": "Starship-Unreal-Lab/Automation/Evidence/Foreground660/SM_MineRock_Foreground.fbx", "sha256": sha(r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\Foreground660\SM_MineRock_Foreground.fbx')},
 "supersedes": "candidate-right-wall-shoulder-p0 (b9daf642, SM_MineRock_Foreground719): this mesh already contains its N1-N3 carve; import only one of the two",
 "proposed": {"visualAsset": "/Game/Inspection721/SM_MineRock_Foreground721", "fbx": "fbx/SM_MineRock_Foreground721.fbx", "sha256": fb,
              "import": "one LOD, display only; two material slots in template order 0 MI_W13_RockMass -> MI_CavernNaturalPhoto, 1 MI_W11_CutFace -> MI_CavernCut"},
 "unchanged": ["row asset (query / collision) /Game/World428/RockStation613/LaunchChannel/SM_W14_MotherRock", "row origin, axes, scale, forcedLod 1, boundsUeCm", "all other rows"],
 "engineCheck": "WayfarerOuterArt.cpp :87-99: MineRim requires the whitelisted visual path, one LOD, display bounds == query bounds within 0.03 cm; this display keeps the template bounds (max delta 0.0015 cm)",
 "whitelistPatchText": "WayfarerOuterArt.cpp :89  VisualPath==TEXT(\"/Game/Inspection660/SM_MineRock_Foreground\");  ->  (VisualPath==TEXT(\"/Game/Inspection660/SM_MineRock_Foreground\")||VisualPath==TEXT(\"/Game/Inspection721/SM_MineRock_Foreground721\"));",
 "alternative": "re-import this FBX over /Game/Inspection660/SM_MineRock_Foreground (no code change; engineering's choice)",
 "rollback": "set the row's visualAsset back to /Game/Inspection660/SM_MineRock_Foreground",
 "collisionNote": "collision stays the query mother rock: the added roof chunks (above the mouth, underside z >= 109.5) and the pad-edge bench / step (x -96..-65, y 12..58, top +6 m) have no collision; removed volume keeps the old collision. A collision proxy for the bench / step can be added on request (per-element convex boxes)",
 "author": "Claude; text only, no engineering file edited"}
json.dump(bind, open(os.path.join(D, 'data', 'binding.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
CAP = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\BinFold715\normal\shipping\720'
json.dump({v: {"pair": "views/%s_before-after_720.png" % v, "after": "views/%s_model-preview_720.png" % v,
               "kind": "left = the real capture; right = CPU model preview (composite of the delivered FBX over the same capture: same lens, light fitted on the frame's own rock pixels, same exposure); unchanged pixels bit-identical",
               "baseFrame": "Starship-Unreal-Lab/Automation/Evidence/BinFold715/normal/shipping/720/%s.png" % v, "baseSha256": sha(os.path.join(CAP, v + '.png'))} for v in ('approach-far', 'berth-wide')},
          open(os.path.join(D, 'data', 'frame-sources.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('staged', fb[:8])
