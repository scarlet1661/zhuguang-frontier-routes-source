"""The dispatch atlas, loading scene and the service panel share the same drawings."""
import shutil
from kiln import issue,HERE,OUT,digest,load

PORTRAITS=('haven','relay','meadow','agri','mines','outer')
COVER=['M_Haven','T_Crown','T_Eclipse','T_Mural']+['T_'+s.title() for s in PORTRAITS]

def inputs():
    r=OUT/'profiles96'
    charts=[]
    for root,name in [(r,'print.json'),(r/'solar','edition.json')]:
        d=load(root/name)
        plate=d.get('files',d.get('art'))
        assert set(plate)==set(PORTRAITS[:3])
        for port,h in plate.items():assert digest(root/(port+'.png'))==h
        charts.append(digest(root/name))
    from marine import truth
    code=['transfer_editor.py','transfer_cook.py','chart_art.py','enamel.py','marine.py','marine.inl']
    return dict(charts=charts,spherical=truth,code={f:digest(HERE/f) for f in code})

def setup(root):
    from chart_art import issue_art,PLATES
    assert PLATES==PORTRAITS
    issue_art(root)
    (root/'IsolatedTransfer').write_text('986')
    dst=root/'transfer_editor.py'
    shutil.copyfile(HERE/dst.name,dst)
    return dst

def main():
    import bookplate,port_profiles
    port_profiles.master();bookplate.master()
    issue('transfer96',986,'FirstHaulPrint','FIRST_HAUL_PRINT',inputs,setup,COVER,
          dict(asset='/Game/FirstHaulPrint/M_Haven',atlas=PORTRAITS,plates=COVER))
if __name__=='__main__':main()
