"""Destination art. Hero portraits are projected by burnish from the installed
geometry selectors. Type and job state are Slate, not part of these textures.
"""
from pathlib import Path
from types import FunctionType
from PIL import Image
import numpy as np
from chart_art import PLATES,veil,dust,sphere,step,v,lerp,negative,profile_panel,eclipse
from burnish import PATH,SITES
import enamel

def station(name):
    assert name in SITES
    return Image.open(PATH/(name+'.png')).convert('RGBA')

def mural():
    # Bind the current mesh at the printmaker's artwork input. The original
    # release generator is part of a signed baseline and must stay untouched.
    old=enamel.porcelain
    def pull(name):return np.asarray(station(name).convert('RGB'))
    return FunctionType(old.__code__,dict(old.__globals__,pull=pull))(0,1936)

def plate(name,w=1536):
    if name not in SITES:return profile_panel(name,w)
    k=PLATES.index(name)
    h=w//3
    x=(np.arange(w,dtype='f')[None,:]+.5)/w
    y=(np.arange(h,dtype='f')[:,None]+.5)/h
    rng=np.random.default_rng(44082+k)
    a=veil(rng,w,h,.74)
    dust(rng,a,.81)
    if name=='haven':
        sphere(a,rng,1595,2203,2016,773,-12.,-.69,.566,.543,heat=.81)
    if name=='meadow':
        sphere(a,rng,1300,1840,1620,861,-7.,-.59,.803,.635,heat=.75)
    if name=='relay':
        sphere(a,rng,1699,894,767,1180,-24.,-.94,.762,.484,heat=.234)
    # Reserve the left third for the variable port name. No reticle, letters
    # or backlit constellations painted over solar panels.
    a*=np.array([(1.04,.963,.825),(.82,.988,1.),(.798,1.,.821)][k],'f')
    a=lerp(a,v(('0a1d28','081423','0c1d1e')[k]),.79*(1.-step(.06,.56,x))+.09*y)
    sheet=negative(a)
    p=station(name)
    p=p.crop(p.getbbox())
    scale=min(.57*w/p.width,.913*h/p.height)
    p=p.resize((round(p.width*scale),round(p.height*scale)),Image.Resampling.LANCZOS)
    sheet.paste(p,(round(w*(.681,.69,.681)[k]-p.width*.5),(h-p.height)//2),p)
    return sheet

def press(folder):
    folder=Path(folder)
    eclipse(2048,0).save(folder/'T_Eclipse.png',compress_level=2)
    station('haven').save(folder/'T_Crown.png',compress_level=2)
    mural().resize((2048,2048),Image.Resampling.LANCZOS).save(folder/'T_Mural.png',compress_level=2)
    for port in PLATES:
        plate(port).resize((1152,384),Image.Resampling.LANCZOS).save(folder/('T_'+port.title()+'.png'),compress_level=2)
if __name__=='__main__':
    for name in SITES:plate(name).save(PATH/('folio-'+name+'.png'))
