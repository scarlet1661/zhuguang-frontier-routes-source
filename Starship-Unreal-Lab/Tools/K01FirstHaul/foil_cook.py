"""Local lens, fixed deep sky. Redistort the light, not the planets or the ship."""
import numpy as np
from PIL import Image
from kiln import HERE,issue,digest
import sail_cook as base

def shader():
    text=base.shader()
    for name,top,bottom in (('refracted.inl','// Reproject','float3 dir ='),
                        ('rimlight.inl','float2 dustUV=','float3 gas='),
                        ('caustics.inl','// Amber fine','return colour*Gain;')):
        a,b=text.index(top),text.index(bottom)
        assert a<b and text.count(top)==text.count(bottom)==1
        text=text[:a]+(HERE/name).read_text('utf8').rstrip()+'\n'+text[b:]
    return text

def window(light):
    # Integrate across two actual windscreen reveals. Since spatial frequencies
    # need not be cycles per voyage, retain the exit endpoint separately.
    lut=np.asarray(Image.open(light),dtype=float)/255.
    def cell(u,v):
        h,w,_=lut.shape
        return lut[(h*v).astype(int).clip(0,h-1),(w*(u%1)).astype(int)%w]
    def ease(x):
        x=x.clip(0.,1.)
        return x*x*(3.-2.*x)
    db=[]
    for side in (-1.,1.):
        radius=808.95*(1.+.1*(1.-13.*.12/3.))
        x=2300.-3843.*.12-725.
        y=side*radius*np.cos(np.deg2rad(29.))+np.linspace(-150.5,150.5,65)[None,:]
        z=220.+.8*radius*np.sin(np.deg2rad(29.))-187.+np.linspace(-74.5,74.5,37)[:,None]
        rho=np.hypot(y,z)
        a,b=y/rho,z/rho
        phi=np.arctan2(b,a)/(2*np.pi)+.5
        h=x/rho*(1.+.055*b*a-.074*a*a)+.017*a
        off=.014*b-.013*a+.008*a*b
        samples=[]
        for t in np.linspace(0.,1.,129):
            near=cell(1.53*t+.153*h+off,phi)
            far=cell(.94*t+.257*h+.08*a,1.-phi)
            flux=.121*.38*near[:,:,0]+.147*far[:,:,0]
            caustic=2.21*near[:,:,1]**2+(.57*1.74)*far[:,:,1]**2
            amber=ease((.26*far[:,:,2]+.74*near[:,:,2]-.23)/.66)
            samples.append([.98*flux.mean()+caustic.mean(),(caustic*amber).mean()])
        m=np.array(samples)
        scale=m[:,0].mean()
        spread=(m[:,0]-scale)/scale
        energy=np.clip(1.+.42*spread,.57,1.55)
        warm=np.clip(m[:,1]/np.maximum(.01,m[:,0]),0.,.94)
        # Bake out the immediate high frequencies. A 1/128 span is about
        # 90 ms at maximum speed, so the window reflection never flickers.
        for v in (energy,warm):
            w=np.pad(v,1,mode='edge')
            v[:]=w[1:-1]*.5+.25*(w[:128+1]+w[2:])
            assert np.all(np.isfinite(v))
            db.append(v)
    return ('static constexpr float WindowRadiance[4][129]={\n'+',\n'.join(
        '    {'+','.join('%.5ff'%v for v in values)+'}'for values in db)+'};\n')

def inputs():
    return {**base.inputs(),**{k:digest(HERE/k) for k in (
        'foil_cook.py','refracted.inl','rimlight.inl','caustics.inl','skylight.inl')}}

def setup(host,stats):
    script=base.setup(host,stats)
    assert window(host/'T_W01_Arc.png')==(HERE/'skylight.inl').read_text('utf8')
    (host/'field.hlsl').write_text(shader(),encoding='utf8')
    return script

def run():
    stats={'motion':'local-refraction','origin':'K01'}
    issue('beam144',992,'FirstHaulSky','FIRST_HAUL_SKY',inputs,lambda p:setup(p,stats),
          ('T_W01_Angular','M_W01_Angular','T_W01_Veil','T_W01_Arc'),stats)

if __name__=='__main__':run()
