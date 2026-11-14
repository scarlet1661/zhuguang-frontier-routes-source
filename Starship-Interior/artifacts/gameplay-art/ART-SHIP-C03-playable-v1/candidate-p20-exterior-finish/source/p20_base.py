# ART-SHIP-C03 candidate-p20-exterior-finish (Claude, MAIN514): the frozen P7-r1 texture pipeline, run unchanged as the starting point.
# The contract's reusable tool candidate-p7-exterior-material-r1/source/p7r1_tex.py (SHA 5c2736d2...) is executed as it is, in its own namespace,
# with __file__ placed in this folder so that SHIP resolves to ART-SHIP-C03-playable-v1 and k6_fbxio is the same frozen copy.
# It re-creates the frozen P7 maps byte for byte (its own assert), writes the r1 maps to <work>/p7r1-repro, and those must equal the installed
# P7-r1 BC / ORM byte for byte (checked here). The namespace then gives the per-texel point / normal / class arrays and the wear() rule.
import os, sys, hashlib
import numpy as np
from PIL import Image
SRCDIR = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(SRCDIR)
TOOL = os.path.join(SHIP, 'candidate-p7-exterior-material-r1', 'source', 'p7r1_tex.py'); TOOL_SHA = '5c2736d20131513c3d03308823e0a09fc08acc885828c1e12bc5c09bffb879a9'
R1 = os.path.join(SHIP, 'candidate-p7-exterior-material-r1', 'textures')
R1_SHA = {'T_C03_Exterior_BC.png': '8ae07052891eb2794ccc840fa4386d234892ea84dd407f2fbc9a97b7e44478f3', 'T_C03_Exterior_ORM.png': '54646497762c271e82a9ae9e831b39ed0aabad5e9999b6fd90fa9798be3133ca'}
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def run(work):
    assert sha(TOOL) == TOOL_SHA, 'reusable tool SHA differs from the contract'
    for f, s in R1_SHA.items(): assert sha(os.path.join(R1, f)) == s, ('installed P7-r1 map SHA differs', f)
    out = os.path.join(work, 'p7r1-repro'); os.makedirs(out, exist_ok=True)
    G = {'__name__': 'p7r1_tex', '__file__': os.path.join(SRCDIR, 'p7r1_tex.py')}; argv = sys.argv; sys.argv = ['p7r1_tex.py', out, 'p20-base']
    try: exec(compile(open(TOOL, encoding='utf-8').read(), TOOL, 'exec'), G)
    finally: sys.argv = argv
    bc = np.asarray(Image.open(os.path.join(R1, 'T_C03_Exterior_BC.png')).convert('RGB')); orm = np.asarray(Image.open(os.path.join(R1, 'T_C03_Exterior_ORM.png')).convert('RGB'))
    assert (G['bcn'] == bc).all() and (G['ormn'] == orm).all(), 'the installed P7-r1 maps are not reproduced - stop'
    G['R1_BC'], G['R1_ORM'] = bc, orm
    return G
