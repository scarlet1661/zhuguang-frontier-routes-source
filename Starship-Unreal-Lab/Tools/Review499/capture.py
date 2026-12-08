import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Review496 import capture as c
c.E=L/'Automation/Evidence/Review499';c.O=c.E/'normal'
if __name__=='__main__':
    if sys.argv[1]=='lift':print(c.lift(int(sys.argv[2])))
    else:print(c.run(int(sys.argv[1])))
