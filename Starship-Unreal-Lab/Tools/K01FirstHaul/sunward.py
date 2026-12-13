"""Orbital terminals. Replace the core and its support system as one assembly."""
from pathlib import Path

def recast(s,patch):
    root=Path(__file__).parent
    def asset(path):
        return (root/(path+'.inl')).read_text('utf-8').rstrip()+'\n'
    def replace(first,last,repl):
        nonlocal s
        b=s.index(first)
        e=s.index(last,b+len(first))
        s=s[:b]+repl+s[e:]
    if 'struct Crown : Keel' in s:
        replace('// The railway crosses the civic decks','    void customs(){',
                asset('lantern')+asset('conductor')+asset('azimuth'))
        s=patch(s,'    void customs(){',asset('slingdeck')+asset('lockside')+'    void customs(){\n        bondedStores();')
        s=patch(s,'            if(!i)continue;\n            for(int j=-1;', '            if(!i)continue;\n            lockside(a,i);\n            for(int j=-1;')
    if 'struct ObserverCity:Keel' in s:
        replace('            loft(V,A,{{p(40.,-280.', '// An elliptical transit balcony', asset('sinkbank'))
        s=patch(s,'    void hubCity(){',asset('terminal')+asset('watchbridge')+'    void hubCity(){\n        fairlead();\n        services();')
    return s
