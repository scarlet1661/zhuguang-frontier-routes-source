from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene import assembly,OUT
from K01HullJoints866 import clay
out=OUT/'review';out.mkdir(exist_ok=True,parents=True)
clay.main(assembly(True),out,solid=True,views=[
    ('near',(-9.0,-5.4,1.5),(-1.,-.79,.59),8.4),
    ('far',(-9.0,5.4,1.5),(-.92,.83,.48),8.4)])
