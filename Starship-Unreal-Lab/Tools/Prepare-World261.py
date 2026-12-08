"""Fixed MAIN261 resource admission into the existing isolated CPU host."""
from pathlib import Path
import hashlib,json,shutil
import numpy as np
from PIL import Image

LAB=Path(__file__).resolve().parents[1];ROOT=LAB.parent
KIT=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-01-system-foundation-v1/staging-p1'
E=LAB/'Automation/Evidence/World260-20261031'
HASH='34114ce699291a1f9f52df243c1be757954ba08738efaf37b540935dc24b7d9c'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
def guard():
    assert sha(KIT/'SHA256SUMS.txt')==HASH
    assert {p.relative_to(KIT).as_posix():sha(p) for p in KIT.rglob('*') if p.is_file()}==read(E/'package-after.json')
    assert read(E/'independent-check.json')['passed'] and read(E/'integration-input-check.json')['passed']
def setup(host,ev):
    guard();maps=read(KIT/'data/materials-p1.json')['maps'];assert len(maps)==10
    assets=host/'SourceData/World261';assets.mkdir(exist_ok=True)
    # Each attempt has its own asset namespace; retain failed imports as evidence.
    plan={'task':'MAIN261','manifestSha256':HASH,'assetRoot':'/Game/World261/R'+ev.name.split('-')[-1]+'/Textures','textures':[]}
    for m in maps:
        src=KIT/m['path'] if m.get('new') else ROOT/m['path']
        assert sha(src)==m['sha256'];dest=assets/src.name
        if dest.exists():assert sha(dest)==m['sha256']
        else:shutil.copy2(src,dest)
        with Image.open(src) as im:
            scalar=m['channels'] in ('L','L8','L16');exact=m['channels'] in ('L8','L16')
            # Unreal TextureSource uses little-endian G16 / G8 / BGRA8.
            a=np.array(im,dtype='<u2' if m['channels']=='L16' else 'uint8') if scalar else np.array(im.convert('RGBA'))[:,:,[2,1,0,3]]
            plan['textures'].append(dict(name=src.stem,source=str(src),sha256=m['sha256'],sourceMd5=hashlib.md5(a.tobytes()).hexdigest(),width=im.width,height=im.height,
                bits=16 if m['channels']=='L16' else 8,scalar=scalar,exact=exact,ownership='ownership' in src.name,srgb=m['colourSpace'].startswith('sRGB'),wrapU=m['addressU']=='wrap'))
    contract=LAB/'Docs/ArtContracts/ART-WORLD-01-system-layers-main257.json'
    assert sha(contract)=='f37cbdeec55cacf5dda29d923480a02acf39d0e32caa342d0670a933bfce829e'
    c=read(contract);plan['star']=c['fixedEpoch']['primaryStar']['centerMetres']
    plan['sunPorts']=[dict(id=p['locationId'],toSunUE=p['toSunLocalUE']) for p in c['sun']['ports']]
    write(host/'SourceData/world261-plan.json',plan);write(ev/'world261-plan.json',plan)
    src=host/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
    for p in (LAB/'Tools/World261').glob('WayfarerWorld261AuditCommandlet.*'):
        d=src/'Private'/p.name
        if d.exists():shutil.copy2(d,ev/('previous-'+p.name))
        shutil.copy2(p,d)
    cs=src/'WayfarerRuntime.Build.cs';t=cs.read_text('utf-8-sig')
    old='if (Target.bBuildEditor) PrivateDependencyModuleNames.Add("UnrealEd");'
    assert t.count(old)==1
    cs.write_text(t.replace(old,'if (Target.bBuildEditor) PrivateDependencyModuleNames.AddRange(new[]{"UnrealEd","AssetTools","TargetPlatform"});'),encoding='utf-8')
    write(host/'world261-marker.json',dict(task='MAIN261',sourceManifest=HASH))
    write(ev/'world261-fixed-inputs.json',{p.name:sha(p) for p in assets.glob('*.png')})
    print('MAIN261 fixed 10 textures and native audit prepared; production assets untouched.',flush=True)
