"""Compare matching client pixels, with a separate neutral multi-angle view."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont

root=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01Carrier912'
dest=root/'review'
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)

def strip(pics,labels,size):
    width,height=size
    result=Image.new('RGB',(len(pics)*width,height+42),'#20282a')
    pen=ImageDraw.Draw(result)
    for i,(im,title) in enumerate(zip(pics,labels,strict=True)):
        result.paste(im.resize(size,Image.Resampling.LANCZOS),(i*width,42))
        pen.text((i*width+12,6),title,font=font,fill='#f1f2f2')
    return result

def main():
    state=json.loads((root/'result.json').read_bytes())
    folders=[Path(state['before']),Path(state['directory'])]
    pair=[Image.open(d/'front-000.png').convert('RGB') for d in folders]
    labels=['MAIN911 · 中段加厚','MAIN912 · 两端连到销座']
    card=strip([im.crop((382,62,776,391)) for im in pair],labels,(394,329))
    card.save(dest/'front-pair.png')
    shadow=strip([Image.open(dest/f'clay-{key}.png') for key in ('front','three-quarter','carrier-alone')],
                ['装配 · 正面','装配 · 斜侧','同角度 · 两支臂和横销'],(330,264))
    shadow.save(dest/'clay-views.jpg',quality=93)
    frames=[]
    durations=[]
    for i in range(0,101,2):
        pics=[]
        for d in folders:
            with Image.open(d/f'front-{i:03}.png') as im:
                pics.append(im.crop((325,66,870,700)).convert('RGB'))
        frames.append(strip(pics,labels,(270,314)))
        durations.append(800 if i in (0,50,100) else 74)
    frames[0].save(dest/'front-cycle.gif',save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2)

if __name__=='__main__':
    main()

