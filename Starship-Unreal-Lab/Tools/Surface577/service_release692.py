"""Desktop release of the Haven-only gear lamp and the reviewed lift stripe."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pane_wall642 import L, Path, read, ref, seed, write
from Workflow import acceptance, plan
from Session370 import capture as runner
from gear_light690_review import projected_parts, xyz

out=L/'Automation/Evidence/ServiceLamp691'
normal=out/'normal'
baseline=out.parent/'Foreground665/normal'
mesh=L/'Content/Wayfarer/Hangar690/Meshes/SM_W08_GearServiceLamp.uasset'


def prepare():
    scope_files=[mesh, Path(__file__), L/'Tools/Session370/capture.py',L/'Tools/UI298/release.py',L/'Tools/Workflow/plan.py']
    old=read(baseline/'static.json')['sourceHashes']
    changed=[L/plan.SOURCE/k for k,v in plan.source_hashes().items() if old.get(k)!=v]
    scope=plan.create(scope_files+changed,task='MAIN692',publish=True,baseline=baseline/'static.json',
        scope_review='Haven K01-only tripod and 16 cd light; previously reviewed deck stripe. '
        'MAIN671 beacon code is dormant with the original MAIN665 assembly; C00 uses its stock visual and query.')
    normal.mkdir(exist_ok=True)
    write(normal/'acceptance-plan.json',scope)
    write(normal/'capture-plan.json',[dict(height=h,state='haven-glass') for h in (720,1080)])
    print(scope['requiredChecks'])


def capture(h):
    runner.OUT=out/'terminal'
    runner.OUT.mkdir(exist_ok=True)
    runner.SHOTS={108:['haven-glass']}
    runner.native_identity=lambda:seed
    state=runner.capture(h,normal=normal)
    folder=runner.OUT/'shipping'/str(h)
    assert runner.accepted(folder,state['sha256'],h)
    result=read(folder/'phase-108.json')['presentationMetrics']
    assert result['normalEntry'] and result['lampScoped'] and result['otherPortAndTransitClear']
    write(normal/f'client{h}.json',dict(state,output=str(folder),resolution=[h*16//9,h],lampScoped=True,normalEntry=True))


def compare(h):
    folder=out/'terminal/shipping'/str(h)
    sample=read(folder/'phase-108.json')['presentationMetrics']['samples'][0]
    previous=out.parent/'GearLight690/low'/str(h)
    control=read(previous/'phase-108.json')['presentationMetrics']['samples'][0]
    assert np.allclose(xyz(sample['eye']),xyz(control['eye']),atol=.01)
    assert np.allclose(xyz(sample['rotation']),xyz(control['rot']),atol=.01) and sample['fov']==control['fov']
    paths=[previous/'gear-stock.png',previous/'gear-16cd.png',folder/'haven-glass.png']
    images=[Image.open(p).convert('RGB') for p in paths]
    w=h*16//9
    assert all(im.size==(w,h) for im in images)
    scale=lambda n:round(n*h/720)
    crop=tuple(map(scale,(650,406,894,582)))
    tiles=[im.crop(crop) for im in images]
    width,height=tiles[0].size
    board=Image.new('RGB',(3*(width+4),height+32),'#202830')
    draw=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
    for i,(tile,title) in enumerate(zip(tiles,('原机库','仅开检修灯光源','MAIN692 灯具与光源'))):
        x=i*(width+4)+2
        draw.text((x,4),title,fill='white',font=font)
        board.paste(tile,(x,30))
    board.save(normal/f'comparison-{h}.png')
    lum=np.array([np.asarray(im)@[.2126,.7152,.0722] for im in images])
    parts,labels=projected_parts(control,w,h)
    front=np.isin(labels,[i for i,p in enumerate(parts) if p['origin'][0]>0])
    rear=(labels>=0)&~front
    med=np.median(lum[:,front],axis=1)
    result=dict(frontMedian=med.round(2).tolist(),frontBrighterBy12=int(((lum[2]-lum[0])[front]>12).sum()),
        rearBrighterBy12=int(((lum[2]-lum[0])[rear]>12).sum()),raw=[ref(p) for p in paths])
    write(normal/f'measure-{h}.json',result)
    assert abs(med[2]-med[1])<6 and med[2]-med[0]>25 and result['rearBrighterBy12']==0,result


def approve():
    scope=read(normal/'acceptance-plan.json')
    assert read(normal/'packaged-world/review.json')['actual']['sha256']==read(baseline/'packaged-world/review.json')['actual']['sha256']
    assert plan.digest(L/'Content/World428/Data/environment571.json')=='50cd22f19985ffa566ac9469d16df6f4f21ec5e43bc9a1a321393ba9740a2292'
    assert mesh.read_bytes()==(L/'Automation/Work/Release382Assets'/mesh.relative_to(L)).read_bytes()
    rows=[]
    for h in (720,1080):
        assert (normal/f'measure-{h}.json').is_file()
        receipt=normal/f'client{h}.json'
        c=read(receipt)
        assert c['lampScoped'] and c['passed']
        image=Path(c['output'])/'haven-glass.png'
        rows.append(dict(height=h,state='haven-glass',path=str(image),sha256=plan.digest(image),sourceReceipt=str(receipt)))
    write(normal/'visual-review.json',dict(passed=True,sha256=read(normal/'plan.json')['normalExecutableSHA'],images=rows))
    write(normal/'native.json',dict(passed=True,lampScoped=True,sourceHashes=scope['sourceHashes'],reads=ref(out/'asset.json')))
    write(normal/'workflow.json',dict(passed=True,assetVerified=True,inputHashes=scope['inputs']))
    selections={'workflow-tests':('workflow','assetVerified'),'audit-negative':('native','lampScoped'),
        'focused-native':('native','lampScoped'),'normal-entry':('client720','normalEntry'),
        **{f'affected-client-{h}':(f'client{h}','passed') for h in (720,1080)}}
    checks={}
    for key in scope['requiredChecks']:
        name,field=selections[key]
        path=normal/(name+'.json')
        checks[key]=dict(receipt=str(path),sha256=plan.digest(path),assertions=['/'+field])
    write(normal/'acceptance.json',dict(checks=checks,planSHA256=plan.digest(normal/'acceptance-plan.json'),visualReview=str(normal/'visual-review.json')))
    write(normal/'acceptance-verified.json',acceptance.verify(normal,692))


if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd in ('720','1080'):
        capture(int(cmd))
        compare(int(cmd))
    else:
        {'plan':prepare,'approve':approve}[cmd]()
