"""Material-only pack. All moving mechanisms keep their own identities/materials."""
import shutil
from kiln import issue,HERE,digest
ASSETS=('M_Carrier','T_Carrier','T_Stamp','T_Enamel')
def inputs():
    from hullpaint import package,PARTS
    return dict({name:digest(HERE/name) for name in ('carrier_cook.py','die.inl','shipscan.inl','shipwright.py','hullpaint.py','hullpaint_editor.py')},
                **{n:package(n)[1]['sha256'] for n in PARTS})

def setup(root):
    from hullpaint import print_run
    print_run(root)
    (root/'Isolation984').write_text('984')
    dst=root/'hullpaint_editor.py'
    shutil.copyfile(HERE/dst.name,dst)
    shutil.copyfile(HERE/'die.inl',root/'die.hlsl')
    return dst
if __name__=='__main__':
    issue('carrier99',984,'FirstHaulCarrier','K01_CARRIER',inputs,setup,ASSETS,
          dict(plates=ASSETS,asset='/Game/FirstHaulCarrier/M_Carrier',canvas=[4096,4096]))
