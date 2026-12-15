"""Additional alpha marks for live navigation. Version 134 remains reusable."""
import hashlib
from kiln import issue,HERE,OUT,digest,load
from transfer_cook import PORTRAITS,COVER as COVERS
from folio_cook import inputs as originals,setup as book,label as v134
from astrograph import STOCK,printset
COVER=COVERS+['T_'+k for k in STOCK]

def inputs():
    d=originals()
    d['code'].update({p:digest(HERE/p) for p in ('atlas_cook.py','astrograph.py')})
    return d

def label():
    return 'charts-'+hashlib.sha256((v134()+digest(HERE/'atlas_cook.py')+digest(HERE/'astrograph.py')).encode()).hexdigest()[:14]

def setup(root):
    dst=book(root)
    printset(root)
    data=dst.read_text('utf8')
    assert data.count("name!='T_Crown'")==1 and data.count(",'Outer']:")==1
    data=data.replace("name!='T_Crown'", "name!='T_Crown' and not name.startswith('T_Atlas')")
    data=data.replace(",'Outer']:", ",'Outer']+"+repr(STOCK)+":")
    dst.write_text(data,encoding='utf8')
    return dst

def main():
    import burnish
    burnish.master()
    print(label(),flush=True)
    issue(label(),986,'FirstHaulPrint','FIRST_HAUL_PRINT',inputs,setup,COVER,
          dict(asset='/Game/FirstHaulPrint/M_Haven',atlas=PORTRAITS,plates=COVER))
if __name__=='__main__':main()
