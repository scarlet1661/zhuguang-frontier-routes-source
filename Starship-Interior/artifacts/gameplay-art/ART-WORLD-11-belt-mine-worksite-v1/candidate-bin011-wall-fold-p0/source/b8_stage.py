# 砾环 011 bin wall fold (Claude): stage the candidate package in <name>.building (frozen by rename after SHA256SUMS).
import sys, os, shutil, json
sys.dont_write_bytecode = True
G = os.path.dirname(os.path.abspath(__file__))
D = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-11-belt-mine-worksite-v1\candidate-bin011-wall-fold-p0.building'
assert not os.path.exists(D) and not os.path.exists(D[:-9])
for s in ('fbx', 'views', 'data', 'source'): os.makedirs(os.path.join(D, s))
cp = lambda a, b: shutil.copyfile(os.path.join(G, a), os.path.join(D, b))
cp(r'out\fbx\SM_W04_Mine_OreBin011Fold.fbx', 'fbx/SM_W04_Mine_OreBin011Fold.fbx')
for k in ('material_before', 'material_after', 'grey_before', 'grey_after'): cp(r'views\berth-wide_%s_720.png' % k, 'views/berth-wide_%s_720.png' % k)
cp(r'views\bin011-wall_before-after_2x.png', 'views/bin011-wall_before-after_2x.png'); cp(r'views\bin011-fold-elevation-section.png', 'views/bin011-fold-elevation-section.png')
cp(r'out\fbx-report.json', 'data/edit-range.json'); cp('params.json', 'data/fold-params.json'); cp(r'out\coplanar-check.json', 'data/coplanar-check.json')
cp('facet.json', 'data/facet-survey.json'); cp('measure.json', 'data/measure-720.json'); cp(r'views\render-report.json', 'data/render-report.json'); cp('lightfit3.json', 'data/light-fit.json')
for f in ('b1_survey.py', 'b2_light.py', 'b3_fit.py', 'b4_facet.py', 'b5_build.py', 'b6_render.py', 'b7_sheets.py', 'b8_stage.py'): cp(f, 'source/' + f)
rep = json.load(open(os.path.join(G, 'out', 'fbx-report.json'), encoding='utf-8'))
binding = {
    "row": "belt_mine/011",
    "newDisplay": {"fbx": "fbx/SM_W04_Mine_OreBin011Fold.fbx", "sha256": rep['sha256'], "triangles": 816,
                   "proposedAsset": "/Game/World428/OreBin714/Meshes/SM_W04_Mine_OreBin011Fold (private, 011 only)",
                   "slots": [{"index": 0, "fbxSlot": "MI_W04_GreyStructure", "material": "/Game/World428/Finish563/MI_W11_MineShell"},
                             {"index": 1, "fbxSlot": "MI_W04_GreyDark", "material": "/Game/World428/Finish563/MI_W11_MineFrame"}],
                   "note": "same two slots and installed materials as OreBin611 (Evidence/OreBin611/admission.json); no new texture; every new face is on slot 0 (shell paint) and uses the facet's own UV0 map"},
    "source": {"fbx": "candidate-ore-bin-roof-p0/fbx/SM_W04_Mine_OreBin.fbx", "sha256": rep['source']['sha256'],
               "installedAs": "/Game/World428/OreBin611/Meshes/SM_W04_Mine_OreBin (rows 010 / 011 / 012)"},
    "unchanged": ["rows belt_mine/010 and belt_mine/012 keep /Game/World428/OreBin611/Meshes/SM_W04_Mine_OreBin",
                  "query asset /Game/World428/Placed/SM_W04_Mine_OreBin and its bounds check (all three rows)",
                  "row transform and forcedLod 1", "eave / roof / hatch / bridge637 / ladder691 and its feet"],
    "engineering": "WayfarerOuterArt.cpp OreBin branch (:83) accepts only the OreBin611 visual path; extend it so this new path is accepted for belt_mine/011 only (010 / 012 unchanged), keeping the Placed query mesh and the original bounds check (ArtRequests MAIN714 engineering boundary). Text only; no source was edited by the author.",
    "rollback": "set belt_mine/011 visualAsset back to /Game/World428/OreBin611/Meshes/SM_W04_Mine_OreBin and drop the 011-only path from the OreBin branch; the shared OreBin611 asset is never touched"}
json.dump(binding, open(os.path.join(D, 'data', 'binding.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(rep['sha256'])
