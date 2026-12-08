"""Use the same original, image crop and photography checks as the MAIN852 review."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Brow852.review import main,plate
if __name__=='__main__':
    baseline=plate.EVIDENCE/'K01Brow852'
    old=Path(plate.read(baseline/'selected-assets.json')['directory']).name
    main(plate.EVIDENCE/HERE.name,baseline,'after-'+old,('MAIN852 改前','MAIN853 齐平收口'))
