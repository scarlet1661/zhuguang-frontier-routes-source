"""Verify camera parity and present native frames without retouching their pixels."""
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

here=Path(__file__).resolve().parent
ev=here.parents[1]/'Automation/Evidence'
out=ev/here.name
dest=out/'review'


def read(p):
    return json.loads(p.read_bytes())


def strip(items, width, filename):
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
    pics=[im.resize((width,round(im.height*width/im.width)),Image.Resampling.LANCZOS) for im,_ in items]
    sheet=Image.new('RGB',(8+(width+8)*len(pics),max(i.height for i in pics)+51),(25,31,32))
    draw=ImageDraw.Draw(sheet)
    for i,(im,(_,title)) in enumerate(zip(pics,items)):
        x=8+i*(width+8)
        draw.text((x+3,4),title,font=font,fill='#eeeae2')
        sheet.paste(im,(x,43))
    sheet.save(dest/filename,quality=95,subsampling=0)


def main():
    old=ev/'K01LouvreSeat990'
    base=Path(read(old/'selected-assets.json')['directory'])
    mount=Path(read(out/'selected-assets.json')['directory'])
    sources=[old/'shipping'/base.name,out/'shipping'/mount.name]
    logs=[read(s/'capture_summary.json') for s in sources]
    assert all(read(s/'phase-110.json')['actualPackagedClient'] and
               read(s/'phase-110.json')['passed'] for s in sources)
    assert read(mount/'create.json')==read(mount/'reopen.json')
    for field in ('seedSha256','binarySha256','localEye','localAim','fov','height'):
        assert logs[0][field]==logs[1][field]
    for field in ('camera','rotation','exposure','fov','extension','vpHeight','vpWidth'):
        assert logs[0]['samples'][0][field]==logs[1]['samples'][0][field]
    photos=[Image.open(s/'ground.png').convert('RGB') for s in sources]
    assert all(p.size==(1920,1080) for p in photos)
    labels=['改前 · MAIN990 登船侧实拍','改后 · E2-A 同机位实拍']
    strip(list(zip(photos,labels)),800,'boarding-full.jpg')
    crop=(365,358,1308,805)
    strip([(im.crop(crop),t) for im,t in zip(photos,labels)],855,'boarding-detail.jpg')
    concept=(Path.home()/'.codex/generated_images/01a147cd-16e2-7792-aa7f-c2d6f0243b2b'/
             'exec-e25c0ae0-485c-43e4-b534-669cff5f8a4c.png')
    if concept.is_file():
        strip([(Image.open(concept).crop((251,0,1335,443)),'选定方案 · E2-A 设计参考'),
               (photos[1].crop((378,394,1306,773)),'隔离实拍 · 同部位')],835,'concept-to-client.jpg')
    strip([(Image.open(dest/(file+'.png')),title) for file,title in
           [('grey-mounted','灰模 · 整体'),('grey-oblique','灰模 · 反向斜视'),
            ('grey-keeper','单独显示 · 压扣与支脚')]],430,'clay.jpg')
    (dest/'comparison.json').write_text(json.dumps(dict(sourceFiles=[str(s/'ground.png') for s in sources],
        imageHashes=[hashlib.sha256((s/'ground.png').read_bytes()).hexdigest() for s in sources],
        crop=crop,localEye=logs[1]['localEye'],exposure=logs[1]['samples'][0]['exposure'],
        nativeBundle=mount.name,selected='E2-A',installedOnDesktop=False),indent=2))


if __name__=='__main__':
    main()
