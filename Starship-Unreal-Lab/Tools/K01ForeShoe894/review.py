from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01ForeShoe893.review import main

if __name__ == '__main__':
    main(HERE, 'K01ForeShoe893', (893, 894))
