"""Milled pallet banks. Share the steel and grey paint recipe with the
freight room but give the bearings and chocks a distinct wear field."""
import json,sys,shutil,subprocess,tempfile
from pathlib import Path
from kiln import HERE,OUT,digest,issue
from pallet_form import models,report

R=OUT/'tray105'
ASSETS=('T_Brake','T_BrakeORM','M_Bearer','SM_Bearer','SM_TopShelf','SM_Register8','SM_Register4')
def inputs():
    return {k:digest(HERE/k)for k in ('pallet_cook.py','pallet_form.py','dock_press.py','deck_fabrics.py','freight_finish.py','freight_editor.py')}
def textile():
    from deck_fabrics import atlas
    from PIL import Image
    import numpy as np
    with tempfile.TemporaryDirectory(prefix='bush-',dir=R)as t:
        atlas(Path(t))
        out,orm=[np.array(Image.open(Path(t)/n)).astype('f') for n in ('T_Dockwork.png','T_DockORM.png')]
    rng=np.random.default_rng(131113)
    yy,xx=np.indices((512,512),dtype='f')
    def noise(nx,ny):
        src=Image.fromarray(rng.standard_normal((ny,nx),dtype='f'))
        return np.array(src.resize((512,512),Image.Resampling.BICUBIC))
    x=np.abs((xx-256.)/238.6); y=np.abs((yy-256.)/238.6)
    edge=np.maximum(0.,1.-np.maximum(x,y))
    for j in range(16):
        data=np.s_[512*(j//4):512*(j//4+1),512*(j%4):512*(j%4+1)]
        body=out[data]
        v=orm[data]
        dirt=np.maximum(0.,noise(81,66)+noise(7,10)-.62)
        grease=np.exp(-edge*18.)*(.55+.28*noise(15,16))
        v[...,0]-=grease*50.+dirt*9.
        body-=(grease*34.+dirt*6.)[...,None]
        if j==2:
            run=np.exp(-((x-.44)/.21)**2)+.53*np.exp(-((x-.71)/.073)**2)
            stamp=(np.minimum((yy-18)%73,73-(yy-18)%73)<=1.45)*(x<.57)
            body+=(run*33.+noise(368,7)*9.5-65.*stamp)[...,None]
            v[...,1]+= -run*45.+stamp*51.
        elif j==8:
            track=np.exp(-((x-.615)/.156)**2)
            v[...,0]-=92.*track+58.*(y>.79)
            body+=(noise(129,21)*8.+noise(373,11)*3.-track*12.)[...,None]
            v[...,1]-=21.*track
        elif j in(4,6,14):
            rib=np.sin(2.*np.pi*yy/18.).clip(-1.,.32)
            body+=(rib*7.+noise(350,350)*3.)[...,None]
        elif j in(1,3,7,10,13):
            body+=(noise(13,310)*1.8+noise(10,8)*2.)[...,None]
        if j==10:body+=np.array([15.,10.,2.])
    Image.fromarray(np.uint8(out.clip(6.,248.))).save(R/'T_Brake.png')
    Image.fromarray(np.uint8(orm.clip(8.,248.))).save(R/'T_BrakeORM.png')

def form():
    R.mkdir(exist_ok=True)
    flag=R/'bends.json'
    if flag.exists():
        chk=json.loads(flag.read_text('utf8'))
        if chk['inputs']==inputs() and all(digest(R/n)==v for n,v in chk['exports'].items()):return chk
    assert not (R/'receipt.json').exists()
    names={n:report(d)for n,d in models().items()}
    exe=Path('C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe')
    subprocess.run([str(exe),'-B',str(HERE.parent/'blender_budget.py'),'--background','--factory-startup','--disable-autoexec',
              '--python-exit-code','1','--python',str(HERE/'pallet_form.py'),'--',str(R)],
              check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    textile()
    chk=dict(inputs=inputs(),models=names,exports={n+e:digest(R/(n+e))for n in ASSETS if not n.startswith('M_')
        for e in (['.fbx'] if n.startswith('SM_') else ['.png'])})
    flag.write_text(json.dumps(chk,indent=2),'utf8')
    return chk
def setup(host):
    data=form()
    for n in data['exports']:shutil.copyfile(R/n,host/n)
    (host/'IsolatedRails').write_text('980')
    text=(HERE/'freight_editor.py').read_text('utf8')
    bounds={k:v['bounds'] for k,v in data['models'].items()}
    head=text[:text.index('for suffix,half,top in')]
    tail=text[text.index('    opts=U.FbxImportUI()'):]
    text=head+'for name,limits in '+repr(bounds)+'.items():\n'+tail
    for old,new in [('FIRST_HAUL_PRESS','FIRST_HAUL_RAILS'),('IsolatedPressure','IsolatedRails'),('"983"','"980"'),
                    ('FirstHaulPress','FirstHaulRails'),('M_Freight','M_Bearer'),('T_Insulated','T_Brake'),('T_CrateResponse','T_BrakeORM'),
                    ('[-25.,-half,0.,25.,half,top]','limits')]:
        assert old in text,old
        text=text.replace(old,new)
    path=host/'pallets.py'
    compile(text,str(path),'exec')
    path.write_text(text,'utf8')
    return path
if __name__=='__main__':
    data=form()
    if '--form' not in sys.argv:
        issue('tray105',980,'FirstHaulRails','FIRST_HAUL_RAILS',inputs,setup,ASSETS,{k:v for k,v in data.items() if k!='inputs'})
