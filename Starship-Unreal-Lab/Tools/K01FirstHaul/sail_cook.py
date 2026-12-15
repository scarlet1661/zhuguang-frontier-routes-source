"""One sky for the bridge and all exterior views. The bench imports shader() as well."""
from pathlib import Path
import math
import numpy as np
from PIL import Image
import catalogue, cirrus, cosmos_cook
from kiln import HERE,issue,digest,store
from inertial_veil import noise,field

def inputs():
    return {**cosmos_cook.inputs(),**{k:digest(HERE/k) for k in ('sail_cook.py','bending.inl','scatter.inl','sail_flux.inl')}}

def light_sheet(host,width=2048):
    # Periodic around the hull and along the direction of travel. No vanishing
    # point painted into the texture. Every fibre has a finite lifespan.
    h=width//2
    u=(np.arange(width,dtype='f')[None,:]+.5)/width
    v=(np.arange(h,dtype='f')[:,None])/(h-1)
    def cell(x,y,n,k):
        return noise(x,y,n,k)
    a=cell(u,v,8,92)
    b=cell(u,v,16,305)
    w=u+.024*cell(u,v,8,71)+.0028*b
    y=v+.034*a+.009*b+.0026*cell(u,v,44,219)
    m=cell(w,y,8,126)
    patch=cell(w,y,16,201)+.36*cell(w,y,36,128)
    crest=cell(w,y*2,14,134)+.52*cell(w,y*2,28,131)
    ripples=cell(w,y*2,64,280)+.46*cell(w,y*2,128,224)+.29*cell(w,y*2,240,215)
    wisps=cell(w,y*3,160,141)+.43*cell(w,y*2,356,140)
    ion=crest+.25*ripples+.102*wisps
    skin=np.clip(.54+.22*m+.24*patch,0.,1.)
    mask=np.clip(.67+.09*b+.17*ripples+.13*wisps,.06,1.)
    caustic=(np.exp(-4.2*ion*ion)*.32+np.exp(-34.*ion*ion)*.62)*mask
    diffuse=np.clip(.58+.23*crest+.08*wisps,.01,1.)*np.exp(-.32*ion*ion)
    warm=np.clip(.22-.3*a+.31*cell(w,y,12,311),0.,1.)
    rgb=np.stack([skin*diffuse, skin*caustic, warm],axis=-1)
    raw=np.rint(np.clip(rgb,0.,1.)*255).astype('uint8')
    assert np.max(abs(raw[0].astype('i')-raw[-1]))<3
    raw[-1]=raw[0]
    field.cache_clear()
    Image.fromarray(raw).save(host/'T_W01_Arc.png',compress_level=3)
    return {'arc':[width,h],'arcHash':digest(host/'T_W01_Arc.png')}

def flux_card(texture):
    # Diffuse return at the two sunshield shoulders, seen from the actual
    # normal eye. Integrate the same LUT over each light's projected area.
    colors=np.asarray(Image.open(texture),dtype='f')/255.
    h,w,_=colors.shape
    def strength(u,v):
        a=colors[np.floor(h*np.clip(v,.0001,.9999)).astype(int),np.floor(w*np.mod(u,1.)).astype(int)]
        return (.64*a[:,:,0]+2.11*a[:,:,1]**2)
    samples=[]
    for sign in (-1,1):
        r=808.95*(1.+.1*(1.-13.*.12/3.))
        angle=math.radians(29.)
        side=sign*r*math.cos(angle)+np.linspace(-150.,150.,97)[None,:]
        up=33.+.8*r*math.sin(angle)+np.linspace(-74.5,74.5,49)[:,None]
        rad=np.hypot(side,up)
        u=1113.84/rad
        a=side/rad;b=up/rad
        sweep=np.arctan2(b,a)/(2*math.pi)+.5
        stream=.131*u+.043*b+.017*a+.019*a*b
        light=np.array([np.mean(strength(i/64.+stream,sweep)) for i in range(64)])
        # Diffuse return and the smaller moving highlight, with a fixed floor.
        samples.append(np.clip(.73+.27*light/np.maximum(.01,light.mean()),.73,1.42))
    return ('static constexpr float SailFlux[2][64]={'+',\n'.join(
        '{'+','.join('%.6ff'%v for v in values)+'}'for values in samples)+'};\n')

def shader():
    def unit(k):return (HERE/k).read_text(encoding='utf8')
    s=unit('inertial_field.inl')
    a,b=s.index('float3 colour='),s.index('// Finite')
    s=s[:a]+unit('stardust.inl')+'\n'+s[b:]
    ray='float3 dir = normalize(float3(dot(ray,SystemX),dot(ray,SystemY),dot(ray,SystemZ)));'
    assert s.count(ray)==1 and s.count('return colour*Gain;')==1
    return s.replace(ray,unit('bending.inl')+'\n'+ray.replace('dot(ray,','dot(incident,')).replace(
        'return colour*Gain;',unit('scatter.inl')+'\nreturn colour*Gain;')

def setup(host,stats):
    stats.update(catalogue.prepare(host))
    assert stats['catalog']==catalogue.DIGEST and stats['stars']==9600
    store(host/'OnlyW01.catalogue',stats)
    stats.update(cirrus.prepare(host))
    stats.update(light_sheet(host))
    assert flux_card(host/'T_W01_Arc.png')==(HERE/'sail_flux.inl').read_text(encoding='utf8')
    (host/'field.hlsl').write_text(shader(),'utf8')
    source=(HERE/'sky_editor.py').read_text(encoding='utf8')
    assert source.count('pins=[]')==1 and source.count("k.startswith('System')")==1
    source=source.replace('pins=[]',"""args['Tide']=node(U.MaterialExpressionVectorParameter,parameter_name='Tide',
                  default_value=U.LinearColor(0.,0.,0.,1.))
args['WakeLut']=node(U.MaterialExpressionTextureObject,texture=texture('T_W01_Arc'),
                  sampler_type=U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
pins=[]""").replace("k.startswith('System')","(k=='Tide' or k.startswith('System'))")
    script=host/'sky_current.py'
    script.write_text(source,'utf8')
    return script

def run():
    stats={'motion':'comoving-sail','origin':'K01'}
    issue('sail143',992,'FirstHaulSky','FIRST_HAUL_SKY',inputs,lambda p:setup(p,stats),
          ('T_W01_Angular','M_W01_Angular','T_W01_Veil','T_W01_Arc'),stats)

if __name__=='__main__':run()
