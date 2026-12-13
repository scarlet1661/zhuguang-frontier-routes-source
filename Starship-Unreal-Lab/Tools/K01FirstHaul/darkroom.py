"""Bake from the actual pre-atlas source set in memory. Does not create or launch a client."""
import sys
from pathlib import Path
import assemble, player_changes, irradiance, flux
class LightReady(Exception):
    pass

def source_set(version):
    sources,_=assemble.select()
    cache={}
    def read(leaf):
        if leaf not in cache:
            src,=(v for k,v in sources.items() if Path(k).name==leaf)
            cache[leaf]=src.read_text('utf-8-sig')
        return cache[leaf]
    def write(leaf,text):
        cache[leaf]=text
    def unit(n):
        return (assemble.HERE/n).read_text('utf-8-sig')
    def capture(*a):
        raise LightReady
    # This is an editor-only light bake. Any real build must validate the result
    # against a fresh unaltered source set before allowing a package to be cooked.
    original=irradiance.install
    try:
        irradiance.install=capture
        player_changes.apply(read,write,unit,assemble.patch,version)
    except LightReady:
        return cache['WayfarerHangarSigns.cpp']
    finally:
        irradiance.install=original
    raise ValueError('no station geometry selected')
if __name__=='__main__':
    v=sys.argv[1]
    assert irradiance.field(v)==v
    flux.build(v,'--light' not in sys.argv,source_set(v))
