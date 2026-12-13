"""A cantilever over the outbound line. Keep the terminal sight line
open at seated height for the whole change of bearing."""
def recast(s,patch):
    for a,b in (
        ('auto heel=low+a-Z*24.;','auto heel=low+a-Z*(w?6.:24.);'),
        ('V3 q=V3(128.,side*62.,17.)+a;', 'V3 q=V3(128.,side*62.,w?34.:17.)+a;'),
        ('{heel+X*17.,6.,7.,Porcelain}', '{heel+X*17.,6.,7.,w?Edge:Porcelain}'),
        ('{q+X*51.+Z*5.,4.,6.,Primer}', '{q+X*51.+Z*(w?-3.:5.),4.,6.,Primer}'),
        ('hull(Edge,q+X*48.+Z*4.,ahead+a,', 'hull(Edge,q+X*48.+Z*(w?-2.8:4.),ahead+a,'),
    ):s=patch(s,a,b)
    return s

def mockup(body,patch):
    import sunward
    return recast(sunward.recast(body,patch),patch)
