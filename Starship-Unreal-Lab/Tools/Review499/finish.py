import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Review497 import finish as f
t=(L/'Tools/Review497/finish.py').read_text('utf8').replace('Automation/Evidence/Review497','Automation/Evidence/Review499').replace('MAIN498','MAIN499').replace('acceptance.verify(O,498)','acceptance.verify(O,499)').replace('version=498','version=499')
exec(compile(t,str(L/'Tools/Review497/finish.py'),'exec'),f.__dict__)
if __name__=='__main__':{'review':f.review,'desktop':f.desktop_record}[sys.argv[1]]()
