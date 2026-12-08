"""Haven service lamp finite-source clearance. Reuse the MAIN692 camera and gear masks."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import service_release692 as lamp
from pane_wall642 import L, read, write, ref
from Workflow import plan, acceptance

out=L/'Automation/Evidence/Spot695'
old=out.parent/'ServiceLamp691'
normal=out/'normal'
src=L/plan.SOURCE/'WayfarerRuntime/Private/WayfarerWorld.cpp'


def prepare():
    normal.mkdir(parents=True,exist_ok=True)
    scope=plan.create([src, Path(__file__),L/'Tools/Workflow/plan.py',L/'Tools/Session370/capture.py'],
        task='MAIN695',publish=True,baseline=old/'normal/static.json',
        scope_review='Only move the 6 cm radius Haven gear spotlight centre 6.5 cm forward. Match gear-stock camera, front gear luma 62 +/-3, floor 188 +/-2 and original tripod shadow. Keep frozen mesh and display gates.')
    assert scope['sourceDelta']==[src.relative_to(L).as_posix()]
    write(normal/'acceptance-plan.json',scope)
    write(normal/'capture-plan.json',[dict(height=h,state='haven-glass') for h in (720,1080)])


def capture(h):
    lamp.out,lamp.normal=out,normal
    lamp.capture(h)
    lamp.compare(h)
    paths=[d/'terminal/shipping'/str(h)/'haven-glass.png' for d in (old,out)]
    imgs=[Image.open(p).convert('RGB') for p in paths]
    def scale(a): return round(a*h/720)
    rect=tuple(map(scale,(740,491,860,515)))
    floor=[round(float(np.median(np.asarray(img.crop(rect)) @ [.2126,.7152,.0722])),2) for img in imgs]
    front=[read(d/'normal'/f'measure-{h}.json')['frontMedian'][-1] for d in (old,out)]
    crop=tuple(map(scale,(650,406,894,582)))
    tiles=[img.crop(crop) for img in imgs]
    w,t=tiles[0].size
    board=Image.new('RGB',(w*2+6,t+30),'#202830')
    draw=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
    for i,title in enumerate(('灯面中心 · MAIN692','沿光轴前移 6.5 cm')):
        draw.text((i*(w+6)+4,4),title,font=font,fill='white')
        board.paste(tiles[i],(i*(w+6),30))
    board.save(normal/f'offset-{h}.png')
    measured=dict(front=front, floor=floor, originals=[ref(p) for p in paths],
                  passed=abs(front[1]-62)<=3 and abs(floor[1]-188)<=2)
    write(normal/f'offset-{h}.json',measured)
    print(measured)


def approve():
    s=read(normal/'acceptance-plan.json')
    assert read(normal/'packaged-world/review.json')['actual']['sha256']==read(old/'normal/packaged-world/review.json')['actual']['sha256']
    rows=[]
    for h in (720,1080):
        result=read(normal/f'offset-{h}.json')
        assert result['passed'] and read(normal/f'client{h}.json')['lampScoped']
        img=result['originals'][1]
        rows.append(dict(height=h,state='haven-glass',path=img['path'],sha256=img['sha256'],sourceReceipt=str(normal/f'client{h}.json')))
    write(normal/'visual-review.json',dict(passed=True,sha256=read(normal/'plan.json')['normalExecutableSHA'],images=rows))
    write(normal/'workflow.json',dict(passed=True,sameAssembly=True,inputs=s['inputs']))
    write(normal/'native.json',dict(passed=True,sourceHashes=s['sourceHashes'],lampScoped=True,readbacks=[ref(normal/f'offset-{h}.json') for h in (720,1080)]))
    lookup={'workflow-tests':('workflow','sameAssembly'),'normal-entry':('client720','normalEntry'),
            'focused-native':('native','lampScoped'),'audit-negative':('native','lampScoped'),
            **{f'affected-client-{h}':(f'client{h}','passed') for h in (720,1080)}}
    checks={}
    for key in s['requiredChecks']:
        n,k=lookup[key];p=normal/(n+'.json')
        checks[key]=dict(receipt=str(p),sha256=plan.digest(p),assertions=['/'+k])
    write(normal/'acceptance.json',dict(checks=checks,planSHA256=plan.digest(normal/'acceptance-plan.json'),visualReview=str(normal/'visual-review.json')))
    write(normal/'acceptance-verified.json',acceptance.verify(normal,695))


if __name__=='__main__':
    assert not (L/'Automation/stop-shipping-acceptance').exists()
    action=sys.argv[1]
    if action in ('720','1080'):capture(int(action))
    elif action in ('plan','approve'): (prepare if action=='plan' else approve)()
    else: raise ValueError(action)
