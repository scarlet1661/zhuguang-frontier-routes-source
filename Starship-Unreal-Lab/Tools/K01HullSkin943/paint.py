"""Stamp the two handed shoulder covers and brush the return around their louvre openings."""
import numpy as np
from PIL import Image
from K01HullSkin942.paint import HATCH, MOUTH, field, ease
from K01HullSkin941.atlas import SIZE

MASK="T_K01_ShoulderSkin_Masks"
SLOPE="T_K01_PressedSkin_Slope"

def skin(x,v):
    inside=field(x,v,HATCH)
    width=np.clip(186-(x+764)*.31,65,190)
    across=(v-(363-(x+764)*.035))/width
    # Fade under the actual recessed handle to preserve the integral finger return.
    pull=field(x,v,[(-582,452),(-554,443),(-552,450),(-580,459)])
    gate=ease((inside-3.)/7.)*ease((-pull-1.5)/6.)
    station=x-.36*(v-425.)
    web_distance=np.minimum(abs(station+685),abs(station+554))
    # Two broad shallow draws with radiused shoulders meet the flat fixing flange.
    draw=ease((inside-11.)/13.)*ease((web_distance-4.)/14.)
    # Low, irregular die sweep in just one direction. A periodic pair of
    # groove fields crosses into a visible grille in the foreshortened view.
    sweep=across+.018*np.sin(x/49.)
    longitudinal=(np.exp(-((sweep-.28)/.13)**2)
                  -.72*np.exp(-((sweep-.56)/.17)**2)
                  +.46*np.exp(-((sweep-.81)/.10)**2))
    lay=.56*np.sin(v*.93+x*.031)+.29*np.sin(v*1.77+x*.063)+.15*np.sin(v*2.57+x*.089)
    settle=np.sin((station+689)/56)*(.42+.58*ease(inside/40))
    height=-3.55*draw+draw*(.84*settle+1.20*longitudinal)
    # Subtle contrast in the same paint picks out the transition in broad light.
    bend=ease((inside-9)/12)*ease((web_distance-3)/12)
    shade=.50+.096*(1.-bend)-.057*draw+.031*settle+.075*longitudinal+.023*lay
    rub=.04+.18*draw*(.54+.46*settle)
    return gate,height,shade,rub

def formed_edge(x,v):
    d=field(x,v,MOUTH)
    gate=ease((d+15)/2.)*ease((8.-d)/2.)
    # Distances across the true front lip. The outer seat is painted, the turned
    # crown is brushed alloy, and the inside turn drops back into the dark throat.
    seat=ease((d+13.8)/3.)*ease((-7.7-d)/2.2)
    crown=ease((d+10.)/3.8)*ease((6.2-d)/3.)
    roll=1.85*np.exp(-((d+1.6)/5.8)**2)-.46*seat
    brushing=.5+.5*np.sin(d*3.8+.35*np.sin(x/5)+.24*np.cos(v/6))
    shade=.50-.24*seat+.105*crown
    # A softer outer shoulder and a denser inner roll pick up different reflections.
    metal=crown*(.62+.34*ease((d+5.)/5.))
    polish=crown*(.13+.17*brushing)
    return gate,roll,shade,metal,polish

def make(src,out):
    originals=[np.array(Image.open(src/(n+".png")).convert("RGB")) for n in (MASK,SLOPE)]
    mask,slope=[a.copy() for a in originals]
    for top in (False,True):
        half=slice(SIZE//2,None) if top else slice(0,SIZE//2)
        dv=(525 if top else 440)/(SIZE//2)
        dx=1130/SIZE
        x,v=np.meshgrid(-1260.+(np.arange(SIZE,dtype='f')+.5)*dx,
                        (220. if top else -60.)+(np.arange(SIZE//2,dtype='f')+.5)*dv)
        before=originals[0][half].astype('f')/255.
        if top:
            gate,h,shade,rub=skin(x,v)
            # Retain the little losses of paint and the original grain under the new finish.
            tone=shade+.23*(before[:,:,0]-.5)
            target=np.stack((tone,before[:,:,1],np.maximum(before[:,:,2],rub)),axis=2)
        else:
            gate,h,shade,metal,rub=formed_edge(x,v)
            target=np.stack((shade,metal,rub),axis=2)
        gy,gx=np.gradient(h,dv,dx)
        out_slope=np.stack((.5-.5*gx,.5-.5*gy,np.full_like(x,.5)),axis=2)
        for arr,src_arr,goal in ((mask,originals[0],target),(slope,originals[1],out_slope)):
            inp=src_arr[half].astype('f')
            rgb=inp+(255*np.clip(goal,0,1)-inp)*gate[:,:,None]
            arr[half]=np.uint8(np.clip(rgb,0,255)+.5)
            assert np.array_equal(arr[half][gate==0],src_arr[half][gate==0])
    for name,value in zip((MASK,SLOPE),(mask,slope)):
        Image.fromarray(value).save(out/(name+".png"))
