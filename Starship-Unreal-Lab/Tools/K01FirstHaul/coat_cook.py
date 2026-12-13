"""Reproducible stitched textile and UE import for the existing H02 rail."""
from pathlib import Path
import json,sys,subprocess,shutil
from kiln import HERE,OUT,digest,issue
from watchcoat import stitch,summary
R=OUT/'wardrobe104'
ASSETS=('M_Mariner','SM_Watchcoat','T_Shell','T_Ripstop')
def inputs():
    return {p:digest(HERE/p) for p in ('coat_cook.py','watchcoat.py','freight_editor.py')}

def dyes():
    from PIL import Image,ImageDraw
    import numpy as np
    rgb=[[188,69,26],[45,53,56],[230,215,175],[24,32,33],[49,48,47],[188,177,155],[180,75,29],[48,53,56],[158,56,26],[242,219,178],[194,137,82],[99,47,26],[168,67,29],[145,139,117],[86,56,33],[16,18,20]]
    gloss=[185,163,75,180,196,91,191,208,159,204,168,164,197,113,144,216]
    size=512
    Y,X=np.mgrid[0:size,0:size]
    A=np.zeros((size*4,size*4,3),np.uint8)
    M=np.zeros_like(A)
    g=np.random.default_rng(104)
    for n,base in enumerate(rgb):
        skin=A[n//4*size:n//4*size+size,n%4*size:n%4*size+size]
        orm=M[n//4*size:n//4*size+size,n%4*size:n%4*size+size]
        # Per-yarn variance with a bias weave and subtle grease towards cuffs.
        noise=g.standard_normal((size,size))
        lint=np.asarray(Image.fromarray(g.standard_normal((27,27)).astype('f')).resize((size,size),3))
        tweed=6.2*np.cos((X+Y)*2*np.pi/5)+4.*np.sin(Y*1.44)-5*np.sin(X*1.8)
        tweed+=(X%27==0)*6+(Y%27==0)*6
        field=4.5*noise+2.87*lint+tweed
        ao=235+2.*noise+lint
        if n in (0,1,8,12):
            field-=(Y/512.)**4*(8+lint*2.1)
            ao-=31*np.exp(-((X-10.)/24.)**2)+31*np.exp(-((X-502.)/24.)**2)
            field+=6*np.sin(X*.072+np.sin(.055*Y)+.042*Y)
        if n==7:
            field+=12*np.cos(X*.65)+5*np.cos(X*.325)
        if n==13:
            field=2.1*noise-78*((Y+(X>256)*2)%9<4)-72*(abs(X-256)<32)
        skin[:]=np.clip(np.array(base)+field[...,None]*np.array([1.,.84,.76]),0,255)
        if n in (9,11):
            patch=Image.fromarray(skin);d=ImageDraw.Draw(patch)
            d.rounded_rectangle((34,34,478,478),radius=39,outline=(54,47,41),width=24)
            for i in range(86,451,27):
                for x in (76,436):
                    d.line([(i,x),(i+15,x)],(198,129,83),5);d.line([(x,i),(x,i+15)],(198,129,83),5)
            if n==9:
                # A kestrel wing in relief, on a sun field. No lettering.
                d.ellipse((115,86,385,386),fill=(190,74,32))
                d.polygon([(56,152),(242,219),(383,163),(455,211),(343,225),(180,401),(222,278)],fill=(27,41,52))
                d.polygon([(112,94),(244,178),(165,161)],fill=(27,41,52))
            skin[:]=np.clip(np.asarray(patch)+.46*field[...,None],0,255)
        orm[:,:,0]=np.clip(ao,40,255)
        orm[:,:,1]=np.clip(gloss[n]+noise*7+lint*4.+field*.27,49,251)
        orm[:,:,2]=207 if n in(5,13) else 0
    Image.fromarray(A).save(R/'T_Shell.png')
    Image.fromarray(M).save(R/'T_Ripstop.png')

def build():
    R.mkdir(exist_ok=True)
    flag=R/'hanger.json'
    if flag.exists():
        cache=json.loads(flag.read_text('utf8'))
        if cache['inputs']==inputs() and all(digest(R/k)==v for k,v in cache['exports'].items()):return cache
    assert not (R/'receipt.json').exists()
    stat=summary(stitch())
    assert 40_000<stat['triangles']<65_000
    exe=Path('C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe')
    cmd=[str(exe),'-B',str(HERE.parent/'blender_budget.py'),'--background','--factory-startup','--disable-autoexec',
        '--python-exit-code','1','--python',str(HERE/'watchcoat.py'),'--',str(R)]
    subprocess.run(cmd,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    dyes()
    p=dict(inputs=inputs(),exports={k:digest(R/k) for k in ('SM_Watchcoat.fbx','T_Shell.png','T_Ripstop.png')},**stat)
    flag.write_text(json.dumps(p,indent=2),'utf8')
    return p

def setup(host):
    data=build()
    (host/'IsolatedCoat').write_text('982')
    for f in data['exports']:shutil.copyfile(R/f,host/f)
    out=host/'wardrobe.py'
    src=(HERE/'freight_editor.py').read_text('utf8')
    # Use exactly the FBX axis/unit and two-sample ORM recipe of the cargo press.
    box=[x-data['anchor'][k%3] for k,x in enumerate(data['lo']+data['hi'])]
    for s,t in [('FIRST_HAUL_PRESS','FIRST_HAUL_COAT'),('IsolatedPressure','IsolatedCoat'),('"983"','"982"'),
                ('FirstHaulPress','FirstHaulCoat'),('M_Freight','M_Mariner'),('T_Insulated','T_Shell'),
                ('T_CrateResponse','T_Ripstop'),("mat.set_editor_property('two_sided',False)","mat.set_editor_property('two_sided',True)"),
                ("for suffix,half,top in (('1',27.,50.),('4',55.75,103.5)):","for _ in range(1):"),
                ("name='SM_Insulated'+suffix","name='SM_Watchcoat'"),("[-25.,-half,0.,25.,half,top]",repr(box))]:
        assert src.count(s)==1,s
        src=src.replace(s,t)
    out.write_text(src,'utf8')
    return out

if __name__=='__main__':
    d=build()
    if '--form' not in sys.argv:
        issue('wardrobe104',982,'FirstHaulCoat','FIRST_HAUL_COAT',inputs,setup,ASSETS,
              {k:v for k,v in d.items() if k!='inputs'})
