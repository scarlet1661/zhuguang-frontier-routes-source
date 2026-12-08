"""Pinned, read-only review of the user-delivered NEED-06 study (not an installer)."""
import hashlib
import json
import math
import re
import stat
from pathlib import Path

import numpy as np
from PIL import Image

LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
ART = ROOT / 'Starship-Interior/artifacts/gameplay-art'
PACKAGE = ART / 'ART-NEED-06-cargo-recognition-v1/work'
GP = ART / 'ART-GP-002-cargo-labels/staging'
PROP = ART / 'cargo-label-proposal'
OUT = LAB / 'Automation/Evidence/Review377'
EXPECTED = '51b38bae01994a7848d51ea7b96ec3d7734573de3abe8eb5a93f9b2cafefc6cd'


def sha(p):
    with p.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def manifest(folder, expected):
    sums = folder / 'SHA256SUMS.txt'
    assert sha(sums) == expected
    entries = {}
    for line in sums.read_text('utf-8-sig').splitlines():
        match = re.fullmatch(r'([0-9a-f]{64})\s+\*?(.+)', line)
        assert match, line
        name = match[2].replace('\\', '/')
        rel = Path(name)
        assert not rel.is_absolute() and not rel.drive and '..' not in rel.parts and ':' not in name
        assert name.casefold() not in {x.casefold() for x in entries}
        entries[name] = match[1]
    actual = set()
    for p in folder.rglob('*'):
        assert not p.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT, str(p)
        if p.is_file():
            actual.add(p.relative_to(folder).as_posix())
    assert actual == set(entries) | {'SHA256SUMS.txt'}
    for name, digest in entries.items():
        assert sha(folder / name) == digest, name
    return entries


def projections(sim):
    """Rebuild frozen proposal placements; analytic perspective derivative vs author finite differences."""
    faces = read(PROP / 'data/crate-faces.json')
    old = read(PROP / 'data/readability.json')
    labels = {}
    vec = lambda v: np.array(v, dtype=np.float64)

    def bay(home, units, upper, tag):
        root = vec([home[0], -home[2], home[1]])
        index = 0
        for count in units:
            large = count == 4
            col = index % 2
            level = 0 if upper else (index // 2) % 2
            row = index // 2 if upper else index // 4
            centre = root + vec([0 if large else (col - .5) * .575, -(row - .5) * .525, .18 + level * .535])
            face = faces['faces']['equipment_L4_secured' if large else 'supplies_S1_secured']
            for sign in (-1, 1):
                panel = face['candidates']['P2_panel']
                point = centre + vec([sign * (face['bodyMax'][1] / 100 + .0005), sum(panel['u']) / 200, sum(panel['v']) / 200])
                labels[f'{tag}_J{index}_P2_x{sign:+d}'] = (point, vec([sign, 0, 0]))
                panel = face['candidates']['P3_end']
                point = centre + vec([0, sign * (face['bodyMax'][0] / 100 + .0005), sum(panel['v']) / 200])
                labels[f'{tag}_J{index}_P3_y{sign:+d}'] = (point, vec([0, sign, 0]))
            index += 4 if large else 1

    homes = [x['unity'] for x in faces['layout']['homes']]
    for home, units, upper, tag in [(homes[0], [1]*8, False, 'B0'), (homes[1], [4,4], False, 'B1'),
                                   (homes[2], [1]*4, True, 'B2'), (homes[3], [1]*8, False, 'B3'),
                                   ([6.44, -1.635, 0], [1]*8, False, 'LIFT')]:
        bay(home, units, upper, tag)
    targets = {'hold_near': [-1.70, -3.77, .85], 'hold_far': [-1.70, -5.77, .85],
               'port_near': [6.44, 0, -1.055], 'port_far': [6.44, 0, -1.055], 'port_lane': [6.44, 0, -1.055]}
    checks = []
    for item in sim['conditions']:
        camera = old['cameras'][item['camera']]
        eye = vec(camera['camera']['location'])
        if item['camera'] == 'hold_F12':
            pitch, yaw = map(math.radians, (-2.7261769, -176.0995062))
            forward = vec([math.sin(yaw)*math.cos(pitch), math.cos(yaw)*math.cos(pitch), math.sin(pitch)])
        else:
            forward = vec(targets[item['camera']]) - eye
        forward /= np.linalg.norm(forward)
        right = np.cross(forward, vec([0, 0, 1])); right /= np.linalg.norm(right)
        up = np.cross(right, forward)
        focal = 960 / math.tan(math.radians(camera['camera']['hfov_deg']/2))
        point, normal = labels[item['label']]
        horizontal = np.cross(-normal, vec([0,0,1]))
        relative = point - eye
        depth = relative @ forward
        # Exact Jacobian of pinhole perspective, in px per metre.
        def derivative(axis):
            dz = axis @ forward
            return focal * vec([((axis @ right)*depth - (relative @ right)*dz)/depth**2,
                                -((axis @ up)*depth - (relative @ up)*dz)/depth**2])
        scale = int(item['res']) / 1080
        computed = [np.linalg.norm(derivative(axis))/100*scale for axis in (horizontal, vec([0,0,-1]))]
        assert max(abs(a-b) for a,b in zip(computed,item['pxPerCm'])) < .0007, item
        icon_cm = sim['geometry'][item['kind']]['icon']
        assert max(abs(a*icon_cm-b) for a,b in zip(computed,item['iconPx'])) < .051, item
        old_item = next(x for x in camera['labels'] if x['label']==item['label'])
        assert old_item['visible'] and old_item['candidate']==item['kind']
        assert item['bboxIconPx'] == round(old_item['iconHeight_px1080']*scale, 1)
        def project(p):
            v = p-eye
            return vec([960+focal*(v @ right)/(v @ forward),540-focal*(v @ up)/(v @ forward)])
        width,height=sim['geometry'][item['kind']]['cm']
        corners=[project(point+horizontal*sx*width/200+vec([0,0,sy*height/200])) for sx in (-1,1) for sy in (-1,1)]
        box=(max(p[1] for p in corners)-min(p[1] for p in corners))*sim['geometry'][item['kind']]['frac']
        assert abs(box-old_item['iconHeight_px1080']) <= .5
        checks.append({'camera':item['camera'],'label':item['label'],'resolution':int(item['res']),
                       'kind':item['kind'],'angleDegrees':item['angle_deg'],
                       'maxDerivativeErrorPxPerCm':max(abs(a-b) for a,b in zip(computed,item['pxPerCm'])),
                       'boxToLocalHeightRatio':item['bboxIconPx']/(computed[1]*icon_cm)})
    assert len(checks)==102 and len({(x['camera'],x['label'],x['resolution']) for x in checks})==102
    return checks


def main():
    entries=manifest(PACKAGE,EXPECTED)
    assert len(entries)==30
    source=read(PACKAGE/'source-map.json')
    contract=read(LAB/'Docs/ArtContracts/ART-NEED-06-cargo-recognition-main374.json')
    for item in [source['contract'], *source['identities'], source['stillScene']]:
        assert sha(ROOT/item['path'])==item['sha256'], item['path']
    assert len(source['identities'])==8
    for item in contract['sourceIdentities']:
        assert sha(Path(item['path']))==item['sha256']
    gp_entries=manifest(GP,source['gp002']['SHA256SUMS']['sha256'])
    assert len(gp_entries)==30
    uv=read(GP/'data/uv-table.json'); mat=read(GP/'data/material.json'); assets=read(GP/'manifest.json')['assets']
    assert source['material']['slot']==mat['slot']=='MI_CargoLabel_Graphic'
    for key,value in source['material']['params'].items():assert mat[key]==value
    assert mat['depthTest'] and not mat['alwaysOnTop'] and not mat['twoSided'] and not mat['castShadow']
    assert source['material']['texture']['sha256']==sha(GP/'textures/T_CargoLabel_Atlas_BC.png')==uv['atlasSha256']
    with Image.open(GP/'textures/T_CargoLabel_Atlas_BC.png') as image:assert image.size==(2048,2048)
    keys={f'{kind}.{good}' for kind in ('P2','P3') for good in ('water','food','medicine','ore','parts','neutral')}
    assert set(source['cells'])==set(uv['cells'])==keys
    for key,cell in source['cells'].items():
        original=uv['cells'][key]
        for k in ('rect_px','uv'):assert cell[k]==original[k]
        assert cell['iconCell_px']==original['zones_px']['iconCell']
        assert cell['colourBand_px']==original['zones_px']['colourBand']
        assert max(abs(a/2048-b) for a,b in zip(cell['rect_px'],cell['uv']))<=.00000051
    assert source['iconSources']==uv['iconSources'] and source['colours_sRGB']==uv['colours_sRGB']
    for icon in source['iconSources'].values():
        path=ROOT/'Starship-Interior/artifacts/gameplay-art-b0/staging'/icon['from']/'source/svg'/icon['svg']
        assert sha(path)==icon['sha256'], str(path)
    for name,mesh in source['meshes'].items():
        assert mesh['slots']==['MI_CargoLabel_Graphic']
        for k in ('fbx','sha256','size_cm','slots','collision'):assert mesh[k]==assets[name][k]
        assert sha(GP/mesh['fbx'])==mesh['sha256']
    runtime=(ROOT/source['runtime']['file']).read_text('utf-8-sig')
    assert 'KnownGood' in runtime and '"water","food","medicine","ore","parts"' in runtime
    assert 'if(!Out.Good.IsEmpty())Out.IconKey=TEXT("good.")+Out.Good;' in runtime
    assert 'if(KnownGood(Case.Good))' in runtime and 'if(KnownGood(Case.ContentGood))' in runtime
    sim=read(PACKAGE/'data/sim.json'); projection=projections(sim)
    verdict=read(PACKAGE/'data/verdict.json')
    assert verdict['defectProven'] is False and 'uncalibrated' in verdict['note']
    assert len(verdict['edgeOnSkipped'])==7
    for normal_or_far,goods in verdict['cpu'].items():
        cameras=verdict['normalCameras'] if normal_or_far=='normal' else verdict['farCameras']
        for good,groups in goods.items():
            for group,resolutions in groups.items():
                for res,row in resolutions.items():
                    candidates=[c for c in sim['conditions'] if c['camera'] in cameras and c['res']==res and c['angle_deg']<80
                                and ('P3' if c['kind']=='P3' else ('P2-square' if c['angle_deg']<45 else 'P2-oblique'))==group]
                    value=min(v for c in candidates for pair,v in c['sep'].items() if good in pair.split('|'))
                    assert row['sepMin']==value and row['n']==len(candidates)
                    assert row['separability']==('高' if value>=1.5 else ('低分辨率风险' if value>=1 else '高风险'))
    for height in (720,1080):
        with Image.open(PACKAGE/f'stills/N06_hold_F12_{height}.png') as image:assert image.size==(height*16//9,height)
    # No generator runs, no Blender, no author writes. Compare delivered hashes again at completion.
    assert manifest(PACKAGE,EXPECTED)==entries
    report={'task':'MAIN377','package':str(PACKAGE),'packageSha256sums':EXPECTED,'passed':True,
            'scope':'资源与CPU数学核对通过；不是原生导入、GPU或安装验收。',
            'packageFiles':31,'gp002HashEntries':len(gp_entries),'sourceIdentities':8,'atlasCells':12,
            'runtimeMapping':'source reviewed: KnownGood gates five goods; blank maps to neutral in planned physical renderer',
            'projectionMethod':'独立重建冻结提案摆放，以解析透视导数交叉核对作者有限差分结果；不重跑全图集采样。',
            'projectionChecks':projection,'maxBoxToLocalHeightRatio':max(x['boxToLocalHeightRatio'] for x in projection),
            'maxObliqueAisleBoxToLocalHeightRatio':max(x['boxToLocalHeightRatio'] for x in projection if x['kind']=='P2' and 45<=x['angleDegrees']<80),
            'ratioScope':'README 约2.0倍限定斜看通道面；全102条件最大约2.249倍在hold_far、39.5度，不能将2.0当全场景上界。',
            'sourceSvgHashesVerified':5,
            'closed':['N376-01','N376-02'],'newAuthorBlockers':[],
            'sourceOnlyCaveat':'source-map installation state refers to frozen MAIN163 contract; rendering is not yet installed.',
            'packageUnchanged':True,'gpuVerified':False,'installed':False,'newGameScreenshots':0}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'resource-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='projectionChecks'},ensure_ascii=False))


if __name__=='__main__':main()
