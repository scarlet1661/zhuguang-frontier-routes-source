"""Bake W01 and its original 9600 stars once, with a hull-frame passing field."""
from kiln import HERE,issue,digest,store
import cosmos_cook, catalogue, cirrus

def inputs():
    return {**cosmos_cook.inputs(),**{k:digest(HERE/k) for k in ('tide_cook.py','drift_field.inl')}}

def setup(host,stats):
    stats.update(catalogue.prepare(host))
    assert stats['catalog']==catalogue.DIGEST and stats['stars']==9600
    store(host/'OnlyW01.catalogue',stats)
    stats.update(cirrus.prepare(host))
    def unit(k):return (HERE/k).read_text(encoding='utf8')
    shader=unit('inertial_field.inl')
    a,b=shader.index('float3 colour='),shader.index('// Finite')
    assert a<b
    shader=shader[:a]+unit('stardust.inl')+'\n'+shader[b:]
    tail='return colour*Gain;'
    assert shader.count(tail)==1
    (host/'field.hlsl').write_text(shader.replace(tail,unit('drift_field.inl')+'\n'+tail),'utf8')
    source=unit('sky_editor.py')
    assert source.count('pins=[]')==1 and source.count("k.startswith('System')")==1
    source=source.replace('pins=[]',"""args['Tide']=node(U.MaterialExpressionVectorParameter,parameter_name='Tide',
                  default_value=U.LinearColor(0.,0.,0.,1.))
pins=[]""").replace("k.startswith('System')","(k=='Tide' or k.startswith('System'))")
    script=host/'sky_current.py'
    script.write_text(source,'utf8')
    return script

def run():
    stats={'motion':'analytic-shear','origin':'K01'}
    issue('drift108',992,'FirstHaulSky','FIRST_HAUL_SKY',inputs,lambda p:setup(p,stats),
          ('T_W01_Angular','M_W01_Angular','T_W01_Veil'),stats)
if __name__=='__main__':run()
