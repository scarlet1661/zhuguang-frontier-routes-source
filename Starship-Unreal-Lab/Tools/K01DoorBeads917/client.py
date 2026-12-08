"""Run the same illuminated Shipping cycle with only the two new door meshes."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01BellyDoors916 import client as prior

out = prior.art.EVIDENCE/HERE.name
base = prior.OUT
model = HERE/'model'

if __name__ == '__main__':
    prior.setup()
    phase = sys.argv[1]
    if phase == 'stage':
        mount = Path(prior.game.read(base/'selected-assets.json')['directory'])/'mounted'
        assert prior.game.digest(mount/'files.json') == prior.game.read(base/'result.json')['bundleSha256']
        with prior.art.background_scope(out,task='Import, reopen and cook pressed foregear door skins'):
            prior.client.stage_rows(prior.game.read(model/'manifest.json')['parts'],model,out,mount,
                                    'z'*84+'K01DoorBeads917_83_P')
    elif phase in ('720','1080'):
        prior.film(int(phase),output=out,model=model,baseline=base)
    elif phase == 'playable':
        prior.playable(output=out,baseline=base,prefix='K01-DoorBeads-917-')
    else:
        raise ValueError(phase)
