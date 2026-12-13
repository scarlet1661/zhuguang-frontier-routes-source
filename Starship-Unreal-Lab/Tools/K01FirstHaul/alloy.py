"""Longitudinal pressure skins. Retain the 100 PV, bake and contact response."""
import sys
from kiln import HERE,digest,issue
import metallurgy

def inputs(base):
    return {**metallurgy.inputs(base),**{k:digest(HERE/k)for k in ('alloy.py','forge.inl','bead.inl')}}

def setup(host,base):
    script=metallurgy.setup(host,base)
    text=script.read_text('utf8')
    i=text.index('// Facings share')
    j=text.index('// Only the larger',i)
    assert i<j
    # Lose the brown, high-contrast cloudiness in the unbroken powder coat.
    a='.957 + .248*bath.r+.236*worn.r+.16*mill.r+millStain*.42'
    assert text.count(a)==1
    text=(text[:i]+(HERE/'forge.inl').read_text('utf8')+text[j:]).replace(a,
        '.989 + .082*bath.r+.149*worn.r+.14*mill.r+millStain*.36')
    (host/'hems.hlsl').write_bytes((HERE/'bead.inl').read_bytes())
    script.write_text(text,'utf8')
    return script

def run(base):
    issue('diffuse-'+base,988,'FirstHaulPlating','FIRST_HAUL_PLATING',lambda:inputs(base),lambda p:setup(p,base),
          ('T_Rolled','T_Peel','M_Structural','T_Shade'),
          dict(asset='/Game/FirstHaulPlating/M_Structural',sheetUV=3,chartBase=base))
if __name__=='__main__':run(sys.argv[1])
