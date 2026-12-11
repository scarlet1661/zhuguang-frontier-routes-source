"""Check actual emitters and matched 1080p frames from the isolated cabin."""
import json
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from accept1038 import root, take


def photo(folder, key):
    with Image.open(folder / (key + '.png')) as im:
        assert im.size == (1920, 1080)
        return np.asarray(im.convert('RGB'), dtype=np.int16)


def meter(pixels):
    return dict(white=int((pixels.min(axis=2) >= 245).sum()),
                mean=round(float(pixels.mean()), 2),
                median=round(float(np.median(pixels.mean(axis=2))), 2))


def switched(folder, samples, camera):
    states = [camera + '-' + s for s in ('on', 'off', 'restore')]
    assert len({(tuple(samples[k]['eye']), str(samples[k]['rotation']), samples[k]['fov']) for k in states}) == 1
    on, off, restored = [photo(folder, k) for k in states]
    muted = [s for s in samples[states[1]]['opticsEmitters'] if s['muted']]
    assert muted and not any(s['muted'] for s in samples[states[2]]['opticsEmitters'])
    principal = [s for s in muted if s['class'] in ('PointLightComponent','SpotLightComponent')]
    assert len(principal)==1
    return dict(emitter=principal[0], mutedEmitters=muted, on=meter(on), off=meter(off), restored=meter(restored),
                offDelta20=int((abs(on - off).max(axis=2) > 20).sum()),
                restoreDelta20=int((abs(on - restored).max(axis=2) > 20).sum()))


def run(zone, tag='lamp60'):
    ref, keys, exe, old = take('lamp60control', zone)
    new, keys2, exe2, after = take(tag, zone)
    assert keys == keys2 and exe == exe2
    out = dict(client=exe, before=ref.parents[1].name, after=new.parents[1].name, cameras={})
    page = Image.new('RGB', (1336, 1270), '#172027')
    pen = ImageDraw.Draw(page)
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 22)
    for col, title in enumerate(('同机位改前 · 原点光源', '同机位改后 · 内嵌筒灯')):
        pen.text((12 + col * 662, 8), title, font=font, fill='white')
    for i, (k, box, desc) in enumerate((
        ('wide', (1320,286,1630,483), '通道站姿。框内是厨房上方筒灯与周边顶棚。'),
        ('down', (626,220,1280,848), '仰视近景。可比较灯口、遮光环和四周顶板的亮度。'),
        ('work', (370,616,1510,864), '厨房操作位。框内是备餐板、水槽与不锈钢台面。'))):
        a, b = [switched(f, s, k) for f, s in ((ref, old), (new, after))]
        assert a['emitter']['id'] == 'light_part_01384'
        assert b['emitter']['component'] == 'HabRecessedDownlight' and b['emitter']['class'] == 'SpotLightComponent'
        result = dict(before=a, after=b, region=box, roi=[])
        for j, f in enumerate((ref, new)):
            rgb = photo(f, k+'-on')
            x0,y0,x1,y1 = box
            result['roi'].append(meter(rgb[y0:y1,x0:x1]))
            im = Image.fromarray(rgb.astype('uint8')).resize((640,360),Image.Resampling.LANCZOS)
            ImageDraw.Draw(im).rectangle((x0/3,y0/3,x1/3,y1/3),outline='#efb962',width=2)
            page.paste(im,(12+j*662,52+i*405))
        pen.text((12,416+i*405),desc,font=font,fill='white')
        out['cameras'][k]=result
    dest=root/'review/H19-H22'/(tag+'.jpg')
    page.save(dest,quality=94,subsampling=0)
    (root/zone/(tag+'.json')).write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding='utf8')
    for k, row in out['cameras'].items():
        print(k,'zone',row['roi'],'whole whites',row['before']['on']['white'],row['after']['on']['white'])
    print(out['cameras']['down']['after']['emitter'])


if __name__=='__main__':
    run(*sys.argv[1:])
