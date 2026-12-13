"""Cook common projection field for the freight deck. No writes to the ship."""
import shutil
from kiln import issue,HERE,digest
ASSETS=('M_Apron','T_Cast','T_Scale','T_FlightDeck')

def inputs():
    return {k:digest(HERE/k) for k in ('apron_cook.py','drydock_map.py','apron_editor.py')}

def setup(root):
    from drydock_map import issue as draw
    draw(root)
    (root/'Isolation985').write_text('985')
    dst=root/'apron_editor.py'
    shutil.copyfile(HERE/dst.name,dst)
    return dst
if __name__=='__main__':
    issue('apron97',985,'FirstHaulApron','FIRST_HAUL_APRON',inputs,setup,ASSETS,
          dict(plates=ASSETS,asset='/Game/FirstHaulApron/M_Apron',metres=[96,48]))
