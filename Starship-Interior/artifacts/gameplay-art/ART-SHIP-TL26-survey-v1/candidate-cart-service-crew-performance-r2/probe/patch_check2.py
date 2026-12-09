import sys, io
p = sys.argv[1]; t = io.open(p, encoding='utf-8').read()
def rep(a, b, n=1):
    global t
    assert t.count(a) == n, (a[:70], t.count(a)); t = t.replace(a, b)
rep("            V = SK[p].astype(float); TR = V[fig_tri]; lo_, hi_ = None, None; per = {}; tot = [0, 0]\n", "            V = SK[p].astype(float); TR = V[fig_tri]; lo_, hi_ = None, None; per = {}; tot = [0, 0]; allT = []\n")
rep("s_ = seen_share(Es[p], Tw, near); per[pc_]", "s_ = seen_share(Es[p], Tw, near); allT.append(Tw); per[pc_]")
rep("            if share < v_['min']: v_['min'] = share; v_['at'] = p\n", "            if share < v_['min']: v_['min'] = share; v_['at'] = p; v_['T'] = np.concatenate(allT)\n")
rep("    json.dump([[r_['p'], r_.get('on_l')", '''    grp = {'right mitten': ['hand_r'], 'right forearm': ['lowerarm_r'], 'right upper arm': ['upperarm_r'], 'left mitten': ['hand_l'], 'left forearm': ['lowerarm_l'], 'left upper arm': ['upperarm_l']}; dom_t = rig.DOM[fig_tri]
    for v_ in vis.values():
        TRp = SK[v_['at']].astype(float)[fig_tri]; v_['by'] = {}
        for gn, bs_ in grp.items():
            mk = np.isin(dom_t, [bi(b) for b in bs_]).any(1); h_ = 1.0 - float(seen_share(Es[v_['at']], v_['T'], TRp[mk]).mean())
            if h_ > 0.004: v_['by'][gn] = r3(h_)
    json.dump([[r_['p'], r_.get('on_l')''')
rep("'minAtFrame': v_['at'], ", "'minAtFrame': v_['at'], 'hiddenAtThatFrameBy(share of the points, each limb alone)': v_['by'], ")
io.open(p, 'w', encoding='utf-8', newline='\n').write(t); print('patched')