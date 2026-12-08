"""Exact, photographed K-01 content and Snow Owl registration delta on MAIN820."""
try:
    from .builds import digest,load,safe
except ImportError:
    from builds import digest,load,safe

SELECTION = 'Automation/Evidence/K01Backlog821/selection.json'
SELECTION_SHA = '186cda28ef160b8164af50aaf2acaa05ad5b21f110d0282164822d06818cf280'
OWNER = 'WayfarerRuntime/Private/WayfarerVesselInterior.cpp'
OLD = '15183dc938c1bd1847d5417f99366a5d68aea427d91ead8edd4ed32fbea5391b'
NEW = 'c85a3c821a468fb8acda2f1fa96886e2b1b8a0d5eada1b321915fce212c7f587'
EXE = '5f3783279d4085a11b3c7c83591c95cecb35bac3642242a7a97b19516196af20'


def release_files(root):
    path = root/SELECTION
    if digest(path)!=SELECTION_SHA:
        raise ValueError('MAIN821 photographed cabin content selection changed')
    selection = load(path)
    out = {}
    for name,row in selection['files'].items():
        source = safe(root/row['path'],root)
        if digest(source)!=row['sha256']:
            raise ValueError('MAIN821 content changed: '+name)
        out[name] = source,row['sha256']
    return out
