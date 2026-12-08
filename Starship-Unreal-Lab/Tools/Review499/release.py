import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Review496 import release as r
t=(L/'Tools/Review496/release.py').read_text('utf8').replace('Review496/normal','Review499/normal').replace('Playable-497','Playable-499').replace('release.build(497)','release.build(499)')
exec(compile(t,str(L/'Tools/Review496/release.py'),'exec'),r.__dict__)
if __name__=='__main__':r.build()
