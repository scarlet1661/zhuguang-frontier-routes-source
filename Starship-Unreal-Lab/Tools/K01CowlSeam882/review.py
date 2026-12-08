"""Retain the original screen crop and camera registration for the seam repair."""
from pathlib import Path
import sys,json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01EngineShell872.review import main,plate
OLD='K01CowlFair881'
def run():
    main(OLD,HERE.name)
    near=[];detail=[];grey=[];axial=[];records=[]
    for c,label in ((OLD,'MAIN881 · 改前'),(HERE.name,'MAIN882 · 改后')):
        root=plate.EVIDENCE/c
        key=Path(plate.read(root/'selected-assets.json')['directory']).name
        frame=plate.original(root/'shipping'/('after-'+key)/'1080/stern-whole.png')
        # The player's uploaded crop aligns with (697,588)-(752,617).
        near.append((label,frame.crop((694,585,755,620))))
        detail.append((label,frame.crop((659,535,839,675))))
        grey.append((label,plate.original(root/'review/after/clay-near.png').crop((191,95,500,261))))
        axial.append((label,plate.original(root/'review/after/clay-axial.png')))
        pixels=np.array(frame.convert('L'),dtype=float)
        # Dark seam relative to white paint directly on either side.
        tracks=[]
        for x in range(718,739):
            y=round(np.interp(x,[718,725,734,738],[606,605,604,602]))
            tracks.append(float((np.mean(pixels[y-5:y-3,x])+np.mean(pixels[y+4:y+6,x]))/2-np.min(pixels[y-2:y+3,x])))
        records.append(dict(case=c,seamDarkness90thPercentile=round(float(np.percentile(tracks,90)),2)))
    plate.board('seam.jpg',near,(427,245),2)
    plate.board('junction-close.jpg',detail,(468,364),2)
    plate.board('seam-grey.jpg',grey,(464,249),2)
    plate.board('axial-grey.jpg',axial,(560,335),2)
    (plate.OUT/'photo-seam.json').write_text(json.dumps(records,indent=2))
    print(records)
if __name__=='__main__':run()

