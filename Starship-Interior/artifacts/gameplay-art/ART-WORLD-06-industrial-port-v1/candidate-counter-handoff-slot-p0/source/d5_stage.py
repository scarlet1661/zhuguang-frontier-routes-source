# Industrial port trade counter slot (Claude): stage candidate-counter-handoff-slot-p0 in <name>.building.
import sys, os, shutil, json
sys.dont_write_bytecode = True
G = os.path.dirname(os.path.abspath(__file__))
D = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-06-industrial-port-v1\candidate-counter-handoff-slot-p0.building'
assert not os.path.exists(D) and not os.path.exists(D[:-9])
for s in ('fbx', 'views', 'data', 'source'): os.makedirs(os.path.join(D, s))
cp = lambda a, b: shutil.copyfile(os.path.join(G, a), os.path.join(D, b))
cp(r'out\fbx\SM_W06I_CounterHandoff.fbx', 'fbx/SM_W06I_CounterHandoff.fbx')
for v in ('entry', 'counter'):
    for s in ('before', 'after'): cp(r'views\industrial-hall-%s_%s_720.png' % (v, s), 'views/industrial-hall-%s_%s_720.png' % (v, s))
cp(r'views\cmp.png', 'views/counter-and-entry_before-after_zoom.png')
cp(r'out\fbx-report.json', 'data/edit-range.json'); cp('params.json', 'data/slot-params.json'); cp(r'b\cutters.json', 'data/cutters.json'); cp(r'b\built_report.json', 'data/boolean-report.json')
cp(r'out\coplanar-check.json', 'data/coplanar-check.json'); cp(r'views\render-report.json', 'data/render-report.json')
for f in ('c1_cam.py', 'd0_prep.py', 'd1_build_bl.py', 'd2_fbx.py', 'd3_render.py', 'd4_sheet.py', 'd5_stage.py'): cp(f, 'source/' + f)
rep = json.load(open(os.path.join(G, 'out', 'fbx-report.json'), encoding='utf-8'))
binding = {
    "row": "industrial_exchange/interior/018 (Content/Industrial495/Data/assembly.json), the counter facing station_trade (-316, 10901, -65), right side seen from the entry",
    "newDisplay": {"fbx": "fbx/SM_W06I_CounterHandoff.fbx", "sha256": rep['sha256'], "triangles": rep['triangles']['after'],
                   "proposedAsset": "/Game/Industrial495/Interior/SM_W06I_CounterHandoff (private; replaces only the asset of row 018)",
                   "slots": [{"index": 0, "fbxSlot": "MI_W05_GreyWall", "material": "/Game/Industrial495/Materials/MI_W06_Industrial_Hull"},
                             {"index": 1, "fbxSlot": "MI_W05_GreyDark", "material": "/Game/Industrial495/Materials/MI_W06_Industrial_Frame"}],
                   "textures": "none new; support floor + rear fold on the ochre cabinet-panel patch (slot 0), folds / lip / side closures on the top-steel patch (slot 1), both flat T_W06_Industrial areas"},
    "source": {"fbx": "candidate-counter-material-p0/fbx/SM_W06I_Counter.fbx", "sha256": rep['source']['sha256'], "installedAs": "/Game/Industrial495/Interior/SM_W06I_Counter (rows 018 and 019)",
               "note": "assembly.json row 018/019 sourceSha256 reads 747faaf5 (= WORLD-05 staging-p0 placeholder box); the installed geometry in the frames is the 420-tri b8cc71d1 mesh"},
    "unchanged": ["row 019 and the backboard 010", "row 018 transform", "contacts boxes (collision) - display meshes carry no collision", "station_trade point, facing and reach", "piece count 28"],
    "engineering": "assembly.json: change only the asset of industrial_exchange/interior/018 to the new /Game/Industrial495/ path (no client code change, per ArtRequests MAIN715 engineering note)",
    "rollback": "set the asset of industrial_exchange/interior/018 back to /Game/Industrial495/Interior/SM_W06I_Counter; the shared counter asset is untouched"}
json.dump(binding, open(os.path.join(D, 'data', 'binding.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(rep['sha256'])
