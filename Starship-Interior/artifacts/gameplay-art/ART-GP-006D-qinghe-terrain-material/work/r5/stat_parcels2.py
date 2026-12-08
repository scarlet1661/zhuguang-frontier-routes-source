import sys, numpy as np
sys.path.insert(0, r"C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-GP-006D-qinghe-terrain-material\source-r5"); import field_r5_reference as R
L = R.load_luts(r"C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-GP-006D-qinghe-terrain-material\work\r5\lut2\T_QH_ParcelBands_LUT.png", r"C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-GP-006D-qinghe-terrain-material\work\r5\lut2\T_QH_ParcelRandom_LUT.png")
az = np.radians(np.linspace(90, 210, 4000)); seen = {}
for rr in np.arange(310, 1250, 2.0):
    c = R.contour(rr*np.cos(az), rr*np.sin(az), L)
    for b, s, rad, f in zip(c["band"], c["seg"], c["radial"], c["f"]): seen[(int(b), int(s))] = bool(rad)
rad = np.mean(list(seen.values())); print("parcels", len(seen), "radial share", round(rad, 3))
# parcel arc lengths along the mid radius of each band
lens = []
for b in sorted({k[0] for k in seen}):
    rr = None
    c0 = R.contour(np.array([0.0]), np.array([0.0]), L)
lut = L[0][0]
for b in sorted({k[0] for k in seen}):
    idx = np.where(lut[:, 2] == b)[0]; rmid = idx.mean() + .5
    c = R.contour(rmid*np.cos(az), rmid*np.sin(az), L); seg = c["seg"]; ch = np.where(np.diff(seg) != 0)[0]
    arc = np.diff(az[ch]) * rmid; lens += list(arc)
lens = np.array(lens); print("parcel length m p10/p50/p90", np.percentile(lens, [10, 50, 90]).round(1))

