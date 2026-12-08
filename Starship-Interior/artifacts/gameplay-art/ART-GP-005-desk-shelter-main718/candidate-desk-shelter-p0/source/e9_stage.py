import sys, os, shutil, json, hashlib
sys.dont_write_bytecode = True
G = os.path.dirname(os.path.abspath(__file__))
D = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-GP-005-desk-shelter-main718\candidate-desk-shelter-p0.building'
assert not os.path.exists(D) and not os.path.exists(D[:-9])
for s in ('fbx', 'views', 'data', 'source'): os.makedirs(os.path.join(D, s))
IMG = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\Mechanisms718\normal-r1\shipping\720\c03-surface-arrival.png'
cp = lambda a, b: shutil.copyfile(a, os.path.join(D, b))
cp(os.path.join(G, 'out', 'fbx', 'SM_AGP005_ServiceDeskShelter.fbx'), 'fbx/SM_AGP005_ServiceDeskShelter.fbx')
cp(IMG, 'views/c03-surface-arrival_before_720.png'); cp(os.path.join(G, 'after_720.png'), 'views/c03-surface-arrival_after_720.png'); cp(os.path.join(G, 'zoom.png'), 'views/desk_before-after_3x.png'); cp(os.path.join(G, 'native.png'), 'views/desk_before-after_native-crop.png')
for a, b in (('out/fbx-report.json', 'fbx-report.json'), ('out/coplanar-check.json', 'coplanar-check.json'), ('out/coplanar-source.json', 'coplanar-source-reference.json'), ('out/sightline-check.json', 'sightline-check.json'), ('pose.json', 'camera-pose.json'), ('samples.json', 'shading-samples.json'), ('params.json', 'parts-params.json')): cp(os.path.join(G, a), 'data/' + b)
for f in ('d5_pose.py', 'd8_samples.py', 'e1_parts.py', 'e2_composite.py', 'e5_fbx.py', 'e6_coplanar.py', 'e8_sight.py', 'e9_stage.py'): cp(os.path.join(G, f), 'source/' + f)
rep = json.load(open(os.path.join(G, 'out', 'fbx-report.json'), encoding='utf-8'))
json.dump({"before": {"file": "views/c03-surface-arrival_before_720.png", "kind": "real Shipping capture, copied unchanged", "source": "Starship-Unreal-Lab/Automation/Evidence/Mechanisms718/normal-r1/shipping/720/c03-surface-arrival.png", "sha256": hashlib.sha256(open(IMG, 'rb').read()).hexdigest()},
           "after": {"file": "views/c03-surface-arrival_after_720.png", "kind": "CPU composite of the added parts over the real frame; unchanged pixels bit-identical", "script": "source/e2_composite.py"}},
          open(os.path.join(D, 'data', 'frame-sources.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
binding = {
    "scope": "agri_surface (青禾地表港) only; mine_surface (石脊矿港) keeps SM_AGP005B_ServiceDesk",
    "component": "agri_surface_art_ServiceDesk (WayfarerSurfaceArt.cpp :45-50, SurfaceVisuals[0*9+5]) - relative location (520,1200,-165.5), zero rotation, scale 1: unchanged",
    "newMesh": {"fbx": "fbx/SM_AGP005_ServiceDeskShelter.fbx", "sha256": rep['sha256'], "proposedAsset": "/Game/Wayfarer/Runtime/SurfacePorts162/AGP005/Meshes/SM_AGP005_ServiceDeskShelter (private to agri_surface)"},
    "slots": ["0 MI_AGP005_DeskBody", "1 MI_AGP005_DeskTrim", "2 MI_AGP005_DeskScreen", "3 MI_AGP005_Nameplate", "4 MI_AGP005_RailYellow", "5 MI_AGP005_LampTeal", "6 MI_AGP005_ServiceTeal"],
    "slotUse": {"canopy": "top / bottom / back DeskBody, edges DeskTrim", "riser": "DeskBody", "post": "RailYellow", "counter": "top ServiceTeal, edges / underside DeskTrim"},
    "sockets": {"Nameplate": [-35.2, 0, 185.5], "Screen": [-35.2, 0, 157.0], "ServiceSampleRef": [-37.0, 0, 175.5], "note": "SOCKET_ nodes byte-identical to the installed source; WayfarerSurfaceArt.cpp :44 socket check passes unchanged"},
    "engineering": "WayfarerSurfaceArt.cpp MeshPath(P,N): return the new path only for P == 0 (agri_surface) and N == 5 (ServiceDesk); AuditSurfaceArt (:129-132) compares against MeshPath and follows automatically. Text only - the author edited no source.",
    "unchanged": ["desk base position / facing / scale", "SurfaceService collision box (520,1200,-70) half (35,40,95) and the service point (483,1200,10) facing -X", "signs (WidgetComponents on the sockets)", "pad, berth, interaction, other 8 agri parts", "mine_surface desk"],
    "collision": "the display mesh has none (as installed); the added canopy / post / counter are display only",
    "rollback": "restore MeshPath for agri_surface ServiceDesk to /Game/Wayfarer/Runtime/SurfacePorts162/AGP005/Meshes/SM_AGP005_ServiceDesk; the shared installed asset is never modified"}
json.dump(binding, open(os.path.join(D, 'data', 'binding.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('staged', rep['sha256'][:8])
