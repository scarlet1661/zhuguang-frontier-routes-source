"""Joint and grip corrections against a single frozen H24 build."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from hab1072 import load,save
import chair1073,liner1073
src,meta,rows=load()
assert meta['modelSHA256']=='e1bd650b1f2f837ca452e53b2df80fccb7fdd3206f2d9549b9373080d36df6b4'
out=Path(sys.argv[-1])
assert out.name==src.parent.name+'73D'
liner1073.fit(rows)
meta['junction']['turnedEndsCm']=[109.28,111.993]
meta['lockEyes']=chair1073.retain(rows)
meta['napMap']='Linen1032 / hand face, fold and glazed border / UV Wet fit'
save(src,meta,rows,out,'K01-HAB-stops73D.blend')
