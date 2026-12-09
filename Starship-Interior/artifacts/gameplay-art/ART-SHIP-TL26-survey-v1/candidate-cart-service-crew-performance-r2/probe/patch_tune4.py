import sys, io
p = sys.argv[1]; t = io.open(p, encoding='utf-8').read()
def rep(a, b, n=1):
    global t
    assert t.count(a) == n, (a[:70], t.count(a)); t = t.replace(a, b)
rep("'raise': dict(k='r', part=GRIP, ref=51, frames=(51, 54, 57, 60),", "'raise': dict(k='r', part=GRIP, ref=51, frames=(51, 52, 53, 54, 55, 56, 57, 58, 59, 60),")
rep("    def score(q, detail=False):\n", '''    if nm == 'raise':                                                                                 # R2: the left hand keeps the lid meanwhile: 2 cm between the mittens, 0.3 cm to anything that is not pushed
        fs_ = placement(rig, sc, 'steady', jl(os.path.join(out, 'work', 'tune_%s_steady.json' % var))['q(roll, pitch, yaw deg; hand anchor shift along, to palm, to thumb cm; world shift cm)'], HS)[1]; OTL = {m: hp(fs_(m), HS['l'][0][::6]) for m in c['frames']}
    def score(q, detail=False):
''')
rep("            worst = min(worst, pen)\n", '''            if nm == 'raise':
                ap_ = float(np.sqrt(((Pw[::6][:, None] - OTL[m][None]) ** 2).sum(-1)).min()); miss += 0.3 * max(0.0, 2.0 - ap_) + (0.5 * max(0.0, 0.3 - float(D[:, o].min())) if o else 0.0); rows.append((m, 'apart', r3(ap_), '')) if detail else None
            worst = min(worst, pen)
''')
io.open(p, 'w', encoding='utf-8', newline='\n').write(t); print('patched')