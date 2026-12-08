"""Compare the candidate background and the entrance fracture using actual route cameras."""
import sys
import numpy as np
from PIL import Image,ImageDraw

from candidate_review import game, family
from continuous_mouth import EV, DATA, mother, released, ue_basis, xyz, triangles
from launch_channel import unpack
from views import text


out = EV/'Rim621'
bench = EV/'Mouth620/bench'


def prepare():
    handoff = game.read(family/'handoff-main619-rim.json')
    delivery = handoff['deliver']
    package = family/'candidate-rim-p0'
    manifest = package/'SHA256SUMS.txt'
    assert game.digest(manifest)==delivery['sha256sums']=='d0bd1716ee35f6b8982906c46b4e6d373451c0250eba451fbc4fe0dc12b01ae9'
    contents = {}
    for line in manifest.read_text('utf-8-sig').splitlines():
        sha,name = line.split(maxsplit=1)
        file = (package/name.lstrip('*')).resolve()
        assert file.is_relative_to(package) and file not in contents and game.digest(file)==sha
        contents[file]=sha
    assert set(contents)|{manifest}=={p for p in package.rglob('*') if p.is_file()} and len(contents)+1==delivery['files']
    fbx = package/delivery['fbx']['path']
    change = game.read(package/'data/changed-faces.json')
    binding = game.read(package/'data/binding.json')
    assert contents[fbx]==delivery['fbx']['sha256']==change['candidate']['sha256']
    assert game.digest(mother)==change['base']['sha256']
    a,b = unpack(mother),unpack(fbx)
    n=len(a['indices'])
    assert len(b['indices'])==14336 and len(a['vertices'])==7139 and len(b['vertices'])==7171
    assert np.array_equal(a['vertices'],b['vertices'][:len(a['vertices'])])
    assert a['names']==b['names'] and np.array_equal(a['slots'],b['slots'][:n]) and (b['slots'][n:]==0).all()
    touched = {i for group in change['byKind'].values() for i in group['ordinals']}
    canonical = np.array([i for i in range(n) if i not in touched])
    assert np.array_equal(a['tris'][canonical],b['tris'][canonical])
    assert np.array_equal(a['uv'][canonical],b['uv'][canonical])
    normals_edited=set(change['neighbourTrianglesNormalsOnly']['ordinals'])
    untouched=[int(i) for i in canonical if i not in normals_edited]
    assert len(untouched)==change['untouchedTriangles'] and np.array_equal(a['normals'][untouched],b['normals'][untouched])
    game.write(out/'admission.json',dict(manifestSHA=game.digest(manifest),files=len(contents)+1,fbx=str(fbx),
        fbxSHA=contents[fbx],original=binding['row']['asset'],asset=binding['proposal']['visualAsset'],
        counts=np.bincount(b['slots']).tolist(),slots=b['names'],untouchedTriangles=len(untouched)))
    row, = [r for r in game.read(DATA)['pieces'] if r['id']==binding['row']['id']]
    assert row['asset']==binding['row']['asset'] and not row.get('visualAsset')
    tag='foundation574/rock00'
    with np.load(bench/'site.npz') as site:
        assert np.array_equal(site[tag],triangles(row,mother))
    np.save(out/'candidate-rim.npy',triangles(row,fbx))
    shots=game.read(released/'phase-108.json')['presentationMetrics']['samples']
    near, = [s for s in shots if s['file']=='approach-near.png']
    basis=ue_basis(xyz(near['rotation'])) @ ue_basis(xyz(near['siteRoot'].split('|')[1])).T
    for key,shape in [('rim-only',bench),('combined',out/'fracture')]:
        destination=out/key
        destination.mkdir(exist_ok=True)
        spec=game.read(shape/'blockout.json')
        spec['cameras']['approach-near']=dict(eye=(xyz(near['siteCameraCm'])/100).tolist(),basis=basis.tolist(),
            fov=near['fov'],photo=str((released/near['file']).relative_to(game.lab)))
        spec.update(siteFile=str(bench/'site.npz'),meshOverrides={tag:str(out/'candidate-rim.npy')},
            renderVariants=['after'],renderViews=['approach-far','approach-near','berth-wide'])
        game.write(destination/'blockout.json',spec)


def review():
    combined=out/'combined'
    rim_only=out/'rim-only'
    camera='approach-far-after.png'
    paths=[bench/camera,rim_only/camera,combined/camera]
    images=[Image.open(p).convert('RGB') for p in paths]
    assert all(im.size==(1280,720) for im in images)
    sheet=Image.new('RGB',(1500,660),'#171d20')
    d=ImageDraw.Draw(sheet)
    text(d,(18,12),'砾环矿口　｜　2.04 公里进港',30,bold=True)
    text(d,(18,62),'CPU 灰模　·　相同机位、材质与照明　·　下排放大同一段洞沿',19,'#b7c4c5')
    for i,(im,label) in enumerate(zip(images,['上一版北侧岩沿','母岩重接三角面','北侧岩沿再切出错层'])):
        x=18+i*495
        text(d,(x,105),label,22)
        sheet.paste(im.resize((470,264),Image.Resampling.LANCZOS),(x,145))
        patch=im.crop((510,117,705,207)).resize((470,217),Image.Resampling.LANCZOS)
        sheet.paste(patch,(x,425))
    sheet.save(out/'进港断口对照.jpg',quality=94)

    near=combined/'approach-near-after.png'
    dock=combined/'berth-wide-after.png'
    spec=game.read(combined/'blockout.json')
    report={'inputs':{str(p.relative_to(game.lab)):game.digest(p) for p in [*paths,near,dock]},
            'cameras':spec['cameras'],'visualStage':'CPU single-clay study','installed':False,
            'unrealVerified':False,'gpuVerified':False,'poseComparison':{}}
    visibility=game.read(combined/'visibility.json')
    for view in ('approach-far','approach-near','berth-wide'):
        old,new=[np.asarray(Image.open(s/(view+'-after.png')).convert('RGB'),dtype=np.int16) for s in (rim_only,combined)]
        delta=np.abs(new-old).max(axis=2)
        report['poseComparison'][view]=dict(deltaOver12=int(np.count_nonzero(delta>12)),
            visibleGeometrySamples=visibility['views'][view]['visibleSamples'])
    sheet=Image.new('RGB',(1450,506),'#171d20')
    d=ImageDraw.Draw(sheet)
    text(d,(18,12),'从近进港到装载区',28,bold=True)
    for x,path,label in [(18,near,'734 米进港　·　北壁沿画面左侧接向设备'),(740,dock,'泊位回望　·　采阶位于装载门架后方')]:
        text(d,(x,62),label,20)
        sheet.paste(Image.open(path).convert('RGB').resize((692,389),Image.Resampling.LANCZOS),(x,103))
    sheet.save(out/'岩壁与装载区-灰模.jpg',quality=94)
    report['geometry']=game.read(combined/'geometry.json')
    report['shipSweep']=game.read(out/'fracture/ship-clearance.json')
    report['nativeStop']=str((out/'fracture/authorization.json').relative_to(game.lab))
    game.write(out/'comparison.json',report)


if __name__=='__main__':
    review() if sys.argv[1:]==['review'] else prepare()
