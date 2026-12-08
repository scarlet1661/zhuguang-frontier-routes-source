"""Generate two original UI layers, with the chart and moving stars drawn live by Slate."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np


def export(folder):
    folder.mkdir(parents=True, exist_ok=True)
    width,height=1280,720
    y,x=np.mgrid[0:height,0:width]
    rng=np.random.default_rng(1007)
    def noise(a,b):
        cells=Image.fromarray(rng.integers(0,256,(b,a),dtype=np.uint8))
        return np.asarray(cells.resize((width,height),Image.Resampling.BICUBIC))/255.
    grain=.52*noise(9,6)+.26*noise(27,19)+.15*noise(77,46)+.07*noise(230,140)
    glow=np.exp(-((x-917)/490)**2-((y-340)/425)**2)
    band=np.exp(-((y+.66*x-950+48*np.sin(x/187))/110)**2)
    rgb=np.array([6,15,21])+glow[:,:,None]*np.array([9,24,25])+((.15+grain**1.8)*band*glow)[:,:,None]*np.array([51,58,50])
    rgb+=(grain-.5)[:,:,None]*5
    Image.fromarray(np.uint8(np.clip(rgb,0,255))).save(folder/'entry.png')
    s=2
    im=Image.new('RGBA',(540*s,810*s));d=ImageDraw.Draw(im)
    def text(x,y,value,size,fill,font='Deng.ttf'):
        d.text((x*s,y*s),value,font=ImageFont.truetype('C:/Windows/Fonts/'+font,size*s),fill=fill,anchor='lt')
    for points in [[(0,28),(24,0),(31,0),(14,22),(38,8),(20,29),(10,33),(14,25),(0,32)],[(21,34),(36,19),(34,25),(25,34)]]:
        d.polygon([((100+1.13*u)*s,(216+1.13*v)*s) for u,v in points],fill='#d1b47b')
    text(96,283,'逐光',122,'#efedde','Dengb.ttf')
    for i,char in enumerate('边境航线'):text(104+i*53,439,char,35,'#c9d6d1')
    d.line((102*s,560*s,497*s,560*s),fill=(147,178,171,95),width=s)
    text(144,586,'正在载入航程',21,'#bed1ca')
    text(101,732,'0.1.0',17,'#9aada9','consola.ttf')
    text(183,730,'整装出港',16,'#9aada9')
    im.resize((810,1215),Image.Resampling.LANCZOS).save(folder/'lettering.png')

