"""The player's oblique crop and the matching original Shipping boarding camera."""
from pathlib import Path
import sys
import json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01JambShoe889 import review
from K01NoseCheek883.review import capture

if __name__=='__main__':
    base='K01RailTurn891'
    review.main(HERE,base)
    clay=[]
    photos=[]
    grey_steps={}
    for case,label in ((base,'MAIN891 · 改前'),(HERE.name,'MAIN892 · 改后')):
        image=review.plate.original(review.plate.EVIDENCE/case/'review/clay-after-oblique.png')
        # Fixed strip inside the supplied crop, from the jamb face across its return.
        strip=np.asarray(image.convert('L'),int)[320:390,298:391]
        grey_steps[case]=float(np.median(np.max(abs(strip[:,2:]-strip[:,:-2]),axis=1)))
        clay.append((label+'　斜侧灰模',image.crop((265,127,483,465))))
        frame=review.plate.original(capture(case)/'1080/haven-glass.png')
        photos.append((label+'　登船侧实拍',frame.crop((943,577,1034,652))))
    review.plate.board('vertical-grey.jpg',clay,(312,415),2)
    review.plate.board('vertical-client.jpg',photos,(328,270),2)
    (review.plate.OUT/'vertical-readback.json').write_text(json.dumps(dict(
        clayObliqueRect=[298,320,391,390],medianStrongestTwoPixelStep=grey_steps),indent=2))
