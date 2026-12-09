import sys, io
p = sys.argv[1]; t = io.open(p, encoding='utf-8').read()
a = "                Mx[:3, 3] -= gr * float(np.clip(g - 0.03, -0.3, 0.3)) * 0.8\n"
assert t.count(a) == 1
t = t.replace(a, a + "            ax_ = Mx[:3, :3] @ rig.HA[k][0]                                                    # R2: where the walk above ends inside the part (two faces pulling against each other), the hand is drawn back along its own line until it is clear, then eased in again\n"
"            gap_ = lambda: float(sc.sd(hp(Mx, hs[k][0][tipm]), m, tb).min())\n"
"            if abs(gap_() - 0.03) > 0.006:\n"
"                n_ = 0\n"
"                while gap_() < 0.03 and n_ < 80: Mx[:3, 3] -= ax_ * 0.02; n_ += 1\n"
"                n_ = 0\n"
"                while gap_() > 0.034 and n_ < 80: Mx[:3, 3] += ax_ * 0.002; n_ += 1\n")
io.open(p, 'w', encoding='utf-8', newline='\n').write(t); print('patched')