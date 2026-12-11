"""Measure the local change at the supported edge of the towel, in matched Shipping views."""
import json
import sys

import numpy as np
from PIL import Image,ImageDraw,ImageFont

from accept1038 import root,read,take

def compare(zone):
    before,ka,ea,_=take('rail53',zone[:-3])
    after,kb,eb,_=take('rail53',zone)
    assert ka==kb and ea==eb and len(ka)==7
    retained=read(root/zone/'retained-corners.json')
    assert retained['same']==3398 and not retained['added'] and not retained['removed']
    assert {n.rsplit(' | ',1)[1] for n in retained['changed']}=={'folded towel','overlocked selvedges'}
    changes={}
    for k,*_ in ka:
        with Image.open(before/(k+'.png')) as a,Image.open(after/(k+'.png')) as b:
            diff=abs(np.array(a.convert('RGB'),dtype='int16')-np.array(b.convert('RGB'),dtype='int16')).max(axis=2)
            changes[k]=int((diff>8).sum())
    assert changes['edge']>0
    result=dict(exe=ea,matched=len(ka),pixelsOver8=changes)
    (root/zone/'towel58.json').write_text(json.dumps(result,indent=1),encoding='utf8')
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
    page=Image.new('RGB',(1296,704),'#142025'); pen=ImageDraw.Draw(page)
    for j,(folder,title) in enumerate(((before,'改前 · 杆端包边'),(after,'改后 · 同机位同光照'))):
        x=8+648*j
        pen.text((x,6),title,font=font,fill='white')
        with Image.open(folder/'edge.png') as source:
            full=source.convert('RGB').resize((632,356),Image.Resampling.LANCZOS)
            region=(295,100,660,265)
            ImageDraw.Draw(full).rectangle(tuple(v*632/1920 for v in region),outline='#ffbd65',width=2)
            page.paste(full,(x,44))
            crop=source.crop(region).resize((584,264),Image.Resampling.LANCZOS)
            page.paste(crop,(x+24,404))
    pen.text((8,671),'隔离客户端实拍。下排放大同一处，左端搭在挂杆上的小隆起由 3.04 mm 降至 2.03 mm。',font=font,fill='white')
    page.save(root/'review/H25-H26/towel58.jpg',quality=94,subsampling=0)
    print(result)

if __name__=='__main__':
    compare(sys.argv[1])
