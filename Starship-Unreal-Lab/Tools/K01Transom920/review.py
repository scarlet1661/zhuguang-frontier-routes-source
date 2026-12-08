"""Compare untouched Shipping pixels on an identical fixed low aft view."""
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont

OUT=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01Transom920'
DEST=OUT/'review'
def board(panes,filename,w):
    text=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
    h=round(panes[0][0].height*w/panes[0][0].width)
    canvas=Image.new('RGB',(len(panes)*w+(len(panes)-1)*8,h+42),(23,30,32))
    for i,(im,tag) in enumerate(panes):
        x=i*(w+8)
        ImageDraw.Draw(canvas).text((x+10,5),tag,font=text,fill='#f2f2ec')
        canvas.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,42))
    canvas.save(DEST/filename,quality=96,subsampling=0)

def main():
    evidence={}
    for h in (720,1080):
        r=json.loads((OUT/f'result-{h}.json').read_bytes())
        ims=[Image.open(Path(r[k])/'aft-000.png').convert('RGB') for k in ('before','directory')]
        window=(384,366,720,714)
        box=tuple(round(v*h/1080) for v in window)
        crops=[im.crop(box) for im in ims]
        delta=np.abs(np.asarray(crops[0],dtype=int)-np.asarray(crops[1],dtype=int)).max(2)
        evidence[str(h)]={'crop':box,'pixelsOver12':int(np.count_nonzero(delta>12))}
        assert evidence[str(h)]['pixelsOver12']>500
        if h==1080:
            for pair,file,width in [(ims,'whole.jpg',768),(crops,'joint.jpg',480)]:
                board(list(zip(pair,('改前 · MAIN919','改后 · B'))),file,width)
            ref=Path.home()/'.codex/generated_images/01a147cd-16e2-7792-aa7f-c2d6f0243b2b/exec-91dcb6ab-4811-448f-ac3e-ff338ec16d32.png'
            if ref.is_file():
                design=Image.open(ref).convert('RGB').crop((1021,151,1569,718))
                board([(design,'B · 选定概念'),(crops[0],'改前 · 实拍'),(crops[1],'改后 · 实拍')],'selection-and-shipping.jpg',420)
    board([(Image.open(DEST/'clay-aft.png'),'尾部斜视 · 单灰'),(Image.open(DEST/'clay-underside.png'),'下沿仰视 · 单灰')],'clay.jpg',520)
    (DEST/'comparison.json').write_text(json.dumps(evidence,indent=2))

if __name__=='__main__':main()
