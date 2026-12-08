"""Rebuild only after the actual MAIN497 runtime failure; original receipts remain."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Review496 import release as previous
text=(L/'Tools/Review496/release.py').read_text('utf8').replace('Review496/normal','Review497/normal').replace('Playable-497','Playable-498').replace('release.build(497)','release.build(498)')
exec(compile(text,str(L/'Tools/Review496/release.py'),'exec'),previous.__dict__)
if __name__=='__main__':previous.build()
