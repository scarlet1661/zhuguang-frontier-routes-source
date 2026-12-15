"""166 print run. Same inks and profile. Replace the old imitation-Song
imprint at the press, while retaining the original 135–165 plate digest."""
from hashlib import sha256
from pathlib import Path
from types import FunctionType
from kiln import issue, HERE, digest
from atlas_cook import inputs as charts, COVER, PORTRAITS, setup as press
from foundry_type import face,SC,stock

def proof():
    from portplate import signature,PATH,load
    image=PATH/'morning.png'
    if not image.is_file():raise RuntimeError('Build the current opening plate with portplate.py')
    info=load(image.with_suffix('.json'))
    if info['key']!=signature() or info['sha256']!=digest(image):
        raise RuntimeError('Rebuild opening plate after a camera or station change')
    return image

def inputs():
    d=charts()
    d["type"]={p:digest(HERE/p) for p in ("foundry_type.py","issued_type.py")}
    d["type"][SC]=digest(Path(stock(SC)))
    d["title"] = digest(proof())
    return d

def label():
    from atlas_cook import label as base
    key=base()+digest(proof())+digest(HERE/'foundry_type.py')+digest(HERE/'issued_type.py')
    return 'charts-foundry-'+sha256(key.encode()).hexdigest()[:14]

def mural():
    import folio_ink as paper
    import enamel
    class SansInk(enamel.Ink):
        def text(self,at,size,s,c,font=None,anchor='mm'):
            f=face(round(size*self.scale),710)
            self.draw.text(self.pt(*at),s,fill=enamel.color(c),font=f,anchor=anchor)
    old=enamel.porcelain
    return FunctionType(old.__code__,dict(old.__globals__,Ink=SansInk,
        pull=lambda k:paper.np.asarray(paper.station(k).convert('RGB'))))(0,1936)

def setup(root):
    import folio_ink
    old=folio_ink.mural
    try:
        folio_ink.mural=mural
        import shutil
        exe=press(root)
        # The landing book retains its published orthographic index. Only
        # the near layer at startup gets the perspective photograph.
        shutil.copyfile(proof(),root/'T_Crown.png')
        return exe
    finally:folio_ink.mural=old

if __name__=='__main__':
    from portplate import paint
    paint()
    issue(label(),986,'FirstHaulPrint','FIRST_HAUL_PRINT',inputs,setup,COVER,
          dict(asset='/Game/FirstHaulPrint/M_Haven',atlas=PORTRAITS,plates=COVER))
