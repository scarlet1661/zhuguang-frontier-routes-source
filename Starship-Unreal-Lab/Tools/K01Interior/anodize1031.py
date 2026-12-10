"""Bake our UV0 metal finish from millimetre-scale rolling and contact fields."""
import numpy as np
import zlib,struct
def png(path,values):
    def block(tag,raw):
        return struct.pack('>I',len(raw))+tag+raw+struct.pack('>I',zlib.crc32(tag+raw))
    pix=np.ascontiguousarray(np.clip(values,0,255).astype('u1'))
    ny,nx,_=pix.shape
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+block(b'IHDR',struct.pack('>2I5B',nx,ny,8,2,0,0,0))+
        block(b'IDAT',zlib.compress(b''.join(b'\0'+line.tobytes() for line in pix),6))+block(b'IEND',b''))
def bake(folder):
    ny,nx=128,2048
    rng=np.random.default_rng(1031)
    v,u=np.mgrid[0:ny,0:nx]
    x=70.38*(u/(nx-1)-.5);z=4.28*(.5-v/(ny-1))
    brushed=rng.standard_normal((ny,1))*.48+rng.standard_normal((ny,nx))*.21
    for count,weight in ((14,.44),(78,.25)):
        brushed+=weight*np.array([np.interp(np.linspace(0,1,nx),np.linspace(0,1,count),rng.standard_normal(count)) for _ in range(ny)])
    contact=sum(np.exp(-((x-xc)/w)**2-((z-.12)/1.55)**2)for xc,w in ((-24.55,6.2),(15.5,3.1),(26.9,3.4)))
    # Worn edge, interrupted around low-use regions. Machine grain runs the length of the rail.
    edge=np.exp(-((abs(z)-1.91)/.13)**2)*np.clip(.42+.35*np.sin(.55*x)+brushed*.25,0,1)
    scuff=np.zeros_like(x)
    for xc in [-28,-24,-21,15.5,26.9]:
        for _ in range(36):
            dx=x-xc-rng.normal()*1.48
            dz=z-rng.uniform(-1.8,1.8)-dx*rng.uniform(-.32,.32)
            scuff+=np.exp(-(dx/rng.uniform(.10,.55))**2-(dz/.024)**2)
    wear=np.clip(contact*.38+.88*edge+scuff*.64,0,1)
    rgb=np.array([87.,98.,98.])+((brushed*5+wear*65)[:,:,None])
    rough=np.clip(132+brushed*11-40*contact-68*edge-30*scuff,52,174)
    orm=np.stack([255+u*0,rough,128+wear*113],-1)
    b,a=np.gradient(brushed*.027+scuff*.081)
    normal=np.stack([-a,b,1+u*0],-1)
    normal=127.5+127.5*normal/np.linalg.norm(normal,axis=-1,keepdims=True)
    for name,data in (('BaseColor',rgb),('ORM',orm),('Normal',normal)):
        png(folder/('T_Mess1031_'+name+'.png'),data)
