"""Present the selected A concept alongside registered, independently captured client frames."""
from pathlib import Path
import sys
from PIL import Image
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Glazing856.review import plate,review
if __name__=='__main__':
    names=('MAIN856 · 改前','MAIN857 · 改后')
    frames=review(HERE.name,'K01Glazing856',names)
    box=(1250,445,1540,670)
    target=(536,416)
    pics=[plate.original(plate.OUT/'selected-A.png')]+[p.crop(box) for p in frames]
    plate.board('A-and-client.jpg',[(label,p.resize(target,Image.Resampling.LANCZOS))
                for label,p in zip(('A · 选定的一体折边',*names),pics)],target,3)

