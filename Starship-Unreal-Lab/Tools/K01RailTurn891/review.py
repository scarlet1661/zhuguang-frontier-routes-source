"""Present the stock camera and the same close crop the player reviewed in MAIN890."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01JambShoe889 import review

if __name__=='__main__':
    base='K01JambBlend890'
    review.main(HERE,base)
    frames=[]
    for case,label in ((base,'MAIN890 · 改前实拍'),(HERE.name,'MAIN891 · 改后实拍')):
        frame=review.plate.original(review.capture(case)/'1080/haven-glass.png')
        frames.append((label,frame.crop((956,592,1002,633))))
    review.plate.board('turn-close.jpg',frames,(251,224),2)
