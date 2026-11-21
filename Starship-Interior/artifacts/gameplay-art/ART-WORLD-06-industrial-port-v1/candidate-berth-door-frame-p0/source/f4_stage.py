# MAIN716 berth-door frame (Claude): stage candidate-berth-door-frame-p0 in <name>.building.
import sys, os, shutil, json, hashlib
sys.dont_write_bytecode = True
G = os.path.dirname(os.path.abspath(__file__))
D = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-06-industrial-port-v1\candidate-berth-door-frame-p0.building'
assert not os.path.exists(D) and not os.path.exists(D[:-9])
for s in ('fbx', 'views', 'data', 'source'): os.makedirs(os.path.join(D, s))
cp = lambda a, b: shutil.copyfile(os.path.join(G, a), os.path.join(D, b))
cp(r'out\fbx\SM_W06I_SpineWallsFrame.fbx', 'fbx/SM_W06I_SpineWallsFrame.fbx')
cp(r'views\industrial-hall-berth_before_720.png', 'views/industrial-hall-berth_before_720.png'); cp(r'views\industrial-hall-berth_after_720.png', 'views/industrial-hall-berth_after_720.png')
cp(r'views\berth-door_before-after_crop_labelled.png', 'views/berth-door_before-after_crop_labelled.png')
cp(r'out\fbx-report.json', 'data/edit-range.json'); cp('params.json', 'data/frame-params.json'); cp(r'b\solids.json', 'data/solids.json')
cp(r'out\coplanar-check.json', 'data/coplanar-check.json'); cp(r'views\render-report.json', 'data/render-report.json')
for f in ('f_common.py', 'f0_prep.py', 'f1_build_bl.py', 'f2_fbx.py', 'f3_render.py', 'f4_stage.py'): cp(f, 'source/' + f)
IMG = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\Counter716\normal\shipping\720\industrial-hall-berth.png'
rep = json.load(open(os.path.join(G, 'out', 'fbx-report.json'), encoding='utf-8'))
json.dump({"before": {"file": "views/industrial-hall-berth_before_720.png", "kind": "real Shipping capture, copied unchanged",
                      "source": "Starship-Unreal-Lab/Automation/Evidence/Counter716/normal/shipping/720/industrial-hall-berth.png", "sourceSha256": hashlib.sha256(open(IMG, 'rb').read()).hexdigest()},
           "after": {"file": "views/industrial-hall-berth_after_720.png", "kind": "CPU composite = real frame x relight ratio (installed 4 interior work lights, local calibration at the door); unchanged pixels bit-identical",
                     "geometry": "fbx/SM_W06I_SpineWallsFrame.fbx", "script": "source/f3_render.py"},
           "camera": "fixed observer eye (-316, 10760, 4.5) -> (0, 9905, 79.5), FOV 76, original exposure"}, open(os.path.join(D, 'data', 'frame-sources.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
binding = {
    "row": "industrial_exchange/interior/004 (Content/Industrial495/Data/assembly.json); assembly stays 28 rows",
    "newDisplay": {"fbx": "fbx/SM_W06I_SpineWallsFrame.fbx", "sha256": rep['sha256'], "triangles": rep['triangles']['after'],
                   "proposedAsset": "/Game/Industrial495/Interior/SM_W06I_SpineWallsFrame (industrial-port private; replaces only the asset of row 004)",
                   "slots": [{"index": 0, "fbxSlot": "MI_W05_GreyWall", "material": "same material as slot 0 of the installed /Game/Station434/Meshes/SM_W05_Spine_Walls (MI_W05_GreyWall)"}],
                   "textures": "none new; new faces use the source's own world-aligned UV rule (0.0025 / cm)"},
    "source": {"fbx": "ART-WORLD-05-station-interior-v1/staging-p0/fbx/SM_W05_Spine_Walls.fbx", "sha256": rep['source']['sha256'], "installedAs": "/Game/Station434/Meshes/SM_W05_Spine_Walls (shared with outer_hub)"},
    "unchanged": ["row 004 transform (0, 9450, -165), identity axes", "rows 005 / 006 / 021 sign / far airlock / 018 counter", "contacts (collision boxes W05_010 / 011 / 017 ...) - display meshes carry no collision",
                  "outer_hub (北辰) keeps the shared SM_W05_Spine_Walls", "clear width x -200..200 and clear height to z 135.5 (300.5 cm): 0 intrusion samples"],
    "engineering": "assembly.json: change only the asset of industrial_exchange/interior/004 to the new /Game/Industrial495/ path; no client code change (paths under /Game/Industrial495/ are accepted)",
    "rollback": "set the asset of industrial_exchange/interior/004 back to /Game/Station434/Meshes/SM_W05_Spine_Walls; the shared asset is untouched"}
json.dump(binding, open(os.path.join(D, 'data', 'binding.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(rep['sha256'])
