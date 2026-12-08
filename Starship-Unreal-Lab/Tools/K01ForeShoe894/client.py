from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01FoldLines868.client import inspect, client

if __name__ == '__main__':
    prior = client.evidence/'K01ForeShoe893'
    symbols = Path(client.game.read(prior/'playable.json')['executable']).with_suffix('.pdb')
    inspect(client.evidence/HERE.name, prior, 'fore-saddle', 'K01-Fore-Shoe-894-', shipping_symbols=symbols)
