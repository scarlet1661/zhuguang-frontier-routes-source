# ART-SHIP-TL26 TL26-LAB-01 (Claude): write handoff-p1-lab-instruments.json beside the frozen package (run once, after lab_package.py).
import os, json, hashlib, sys
sys.dont_write_bytecode = True
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; PKG = os.path.join(ART, 'candidate-p1-lab-instruments'); OUT = os.path.join(ART, 'handoff-p1-lab-instruments.json'); assert not os.path.exists(OUT)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda n: json.load(open(os.path.join(PKG, 'data', n), encoding='utf-8'))
L = jl('lab.json'); CK = jl('check.json'); R = jl('replacement.json'); I = CK['info']; n = sum(1 for _ in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8')) + 1
H = {'schema': 'tl26-handoff/1', 'task': 'TL26-LAB-01: the stereo microscope and the enclosed sample analyser on the analysis bench of the starboard lab, models only', 'author': 'Claude',
     'request': {'userMessage': '2026-11-24', 'artRequests': 'Starship-Unreal-Lab/Docs/ArtRequests.md, section TL26-LAB-01', 'contract': 'none'}, 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
     'baseline': R['baseline'], 'deliver': {'package': 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/candidate-p1-lab-instruments', 'sha256sums': sha(os.path.join(PKG, 'SHA256SUMS.txt')), 'files': n,
                                            'source': 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/source-p1-lab-instruments'},
     'replace': R['replace'], 'notReissued': R['notReissued'], 'triangles': R['triangles'],
     'instruments': {'microscope': {k: L['microscope'][k] for k in ('opticalAxisUECm', 'stageTopZ', 'objectiveLensZ', 'clearHeightOverStageCm', 'eyepieceEndsUECm', 'support')}, 'analyser': {k: L['analyser'][k] for k in ('mouth', 'sampleSeat', 'hatch', 'support')},
                     'extents': {k: {'min': v['min'], 'max': v['max'], 'p0Envelope': v['p0Envelope'], 'triangles': v['triangles']} for k, v in L['extents'].items()}, 'colourRoles': L['colourRoles']},
     'clearance': {'trayTravelCm': {'microscope': I['clearance']['trayTravel']['microscopeCm'], 'analyser': I['clearance']['trayTravel']['analyserCm'], 'method': I['clearance']['trayTravel']['method']},
                   'labLidSwingCm': {'microscopeMin': I['clearance']['pass_lid_lab']['microscopeMinCm'], 'atDeg': I['clearance']['pass_lid_lab']['atDeg'], 'method': I['clearance']['pass_lid_lab']['method'], 'separationAlongYCm': I['clearance']['pass_lid_lab']['angleIndependentBound']['separationAlongYCm']},
                   'prepLidSwingCm': {'microscopeMin': I['clearance']['pass_lid_prep']['microscopeMinCm'], 'separationAlongXCm': I['clearance']['pass_lid_prep']['angleIndependentBound']['separationAlongXCm']}, 'static': I['clearance']['static'], 'betweenInstrumentsCm': I['clearance']['betweenInstrumentsCm']},
     'benchPanorama720p': {'candidatePixels': I['benchPanoramaCensus']['candidatePixels'], 'candidateScreenBoxes': I['benchPanoramaCensus']['candidateScreenBoxes'], 'p0Pixels': I['benchPanoramaCensus']['p0Pixels']},
     'checks': {'passed': CK['passed'], 'total': CK['total'], 'file': 'data/check.json'},
     'caveats': ['models only: flat swatch colours, no bevels except the base front edge, no wear, labels, cables or screen content; the look A / B is a separate decision',
                 'the analyser hatch is static geometry inside SM_TL26_Interior_Sample, drawn open at 95 degrees; the closed pose is not built (hinge axis, angle and the four piece names are in lab.json)',
                 'colour roles are my choice inside the existing swatches: accent (orange) on what the sample touches, rail (yellow) on what a hand grips',
                 'the microscope eyepieces end 118 cm above the deck (seated eye on the 55 cm stool); a standing operator has to bend',
                 'hatch lid clearances are exact per pose but sampled every 1 degree; the Y separation of 15.5 cm holds at every angle',
                 'all images are Blender CPU previews with the P0 package preview lights (brighter than the engineering P0 panorama); P0 and candidate frames share camera, lights and exposure'],
     'engineering': ['isolated re-import of fbx/SM_TL26_Interior_Sample.fbx over the P0 mesh of the same name (ship root, identity transform, slot MI_TL26_Surface)',
                     'normal-client captures at 720p and 1080p from the bench panorama camera (69, 459, 161) -> (360, 216, 108), hfov 83, and from the P0 pass-lab camera with both lids open and the tray at the bench',
                     'drive pass_tray, pass_lid_lab and pass_lid_prep through their full travel next to the new instruments']}
json.dump(H, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('HANDOFF_OK', H['deliver']['sha256sums'], n)
