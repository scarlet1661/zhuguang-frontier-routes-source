"""Issue the new plates without overwriting a prior proof or mounted chunk."""
import hashlib,json,shutil
from kiln import issue,HERE,OUT,digest,load
from transfer_cook import PORTRAITS,COVER

def inputs():
    from burnish import ingredients,PATH,SITES
    from marine import truth
    bill=PATH/'print.json'
    item=load(bill)
    assert tuple(SITES)==PORTRAITS[:3] and set(item['art'])==set(SITES)
    assert item['inputs']==ingredients()
    for name,h in item['art'].items():assert digest(PATH/(name+'.png'))==h
    code=('transfer_editor.py','transfer_cook.py','folio_cook.py','folio_ink.py',
          'chart_art.py','enamel.py','marine.py','marine.inl')
    return dict(proofs=digest(bill),spherical=truth,code={f:digest(HERE/f) for f in code})

def label():
    bill=OUT/'folios/print.json'
    return 'folio-'+hashlib.sha256((digest(bill)+digest(HERE/'folio_ink.py')+digest(HERE/'folio_cook.py')).encode()).hexdigest()[:14]

def setup(root):
    from folio_ink import press,PLATES
    assert PLATES==PORTRAITS
    press(root)
    (root/'IsolatedTransfer').write_text('986')
    dst=root/'transfer_editor.py'
    shutil.copyfile(HERE/dst.name,dst)
    return dst

def main():
    import burnish
    burnish.master()
    print(label(),flush=True)
    issue(label(),986,'FirstHaulPrint','FIRST_HAUL_PRINT',inputs,setup,COVER,
          dict(asset='/Game/FirstHaulPrint/M_Haven',atlas=PORTRAITS,plates=COVER))
if __name__=='__main__':main()
