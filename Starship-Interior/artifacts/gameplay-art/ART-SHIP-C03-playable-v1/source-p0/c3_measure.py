# ART-SHIP-C03 playable greybox staging-p0 (Claude): contract-independent measurements of the confirmed Snowy Owl C-03 v2.1 hull.
# Reads the concept hull definition (artifacts/ship-concepts/snowowl-c03-v2/c03_hull.py, read only, checked by SHA) and reports the room the
# reefer section really has: deck level, clear widths at several heights, ceiling under the roof, the port hatch opening with its sill lowered
# to the deck, the height of the deck above the landed ground. Concept frame: metres, Y fore-aft (nose +Y), X starboard, Z up.
# No checker body, cargo unit or bay size is assumed here; those come from the engineering contract.
# Usage: python c3_measure.py <游戏 root> <out json>
import sys, os, json, hashlib
ROOT, OUT = sys.argv[1:3]; CON = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'ship-concepts', 'snowowl-c03-v2'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
HULL = os.path.join(CON, 'c03_hull.py'); HULLSHA = sha(HULL); sys.dont_write_bytecode = True; sys.path.insert(0, CON); import c03_hull as H
WALL = H.WALL; DECK = H.DECK_Z; GROUND = H.GEAR['padZ']
def outline(y):
    s = H.section(y); return s[:10]                                        # keel .. ridge on the starboard side (x >= 0)
def side_x(y, z):
    """starboard hull surface x at height z (None above the roof or below the keel line)"""
    s = outline(y); best = None
    for (x0, z0), (x1, z1) in zip(s, s[1:]):
        if min(z0, z1) - 1e-9 <= z <= max(z0, z1) + 1e-9 and abs(z1 - z0) > 1e-9: x = x0 + (x1 - x0) * (z - z0) / (z1 - z0); best = x if best is None else max(best, x)
    return best
def roof_z(y, x):
    """hull roof height above |x| (upper fold -> shoulder -> roof edge -> ridge)"""
    s = outline(y)[5:]; ax = abs(x)
    for (x0, z0), (x1, z1) in zip(s, s[1:]):
        if min(x0, x1) - 1e-9 <= ax <= max(x0, x1) + 1e-9 and abs(x1 - x0) > 1e-9: return z0 + (z1 - z0) * (ax - x0) / (x1 - x0)
    return None
REEFER = (H.ZONES['aft'], H.ZONES['fore']); YS = [round(REEFER[0] + i * 0.5, 2) for i in range(int((REEFER[1] - REEFER[0]) / 0.5) + 1)]
rows = []
for y in YS:
    p = H.params(y); r = {'y': y, 'deckHalfWidth': round(side_x(y, DECK + 0.01) - WALL - H.hip(y) * 0, 3)}
    r['innerHalfWidthAt'] = {'%.1f' % h: (round(min(side_x(y, DECK + h), side_x(y, DECK + 0.01)) - WALL, 3) if side_x(y, DECK + h) is not None else None) for h in (0.0 + 0.01, 1.0, 1.8, 2.0, 2.4)}
    r['ceilingAboveDeckAtX'] = {'%.1f' % x: (round(roof_z(y, x) - WALL - DECK, 3) if roof_z(y, x) is not None else None) for x in (0.0, 2.0, 3.0, 3.6, 4.0)}
    r['upperFoldZ'] = round(p[4], 3); r['lowerFoldZ'] = round(p[3], 3); r['hipSwell'] = round(H.hip(y), 3); rows.append(r)
def span(key, sub, ys):
    v = [r[key][sub] for r in rows if ys[0] <= r['y'] <= ys[1] and r[key][sub] is not None]; return [min(v), max(v)]
HOLD = (-11.5, -0.5)
hatch = []
for yc in H.HATCH_Y:
    lo = [H.params(yc + d)[4] for d in (-1.45, 0, 1.45)]; hatch.append({'centreY': yc, 'lengthY': 2.9, 'conceptOpeningZ': [0.05, 2.05], 'upperFoldZMin': round(min(lo), 3), 'sillLoweredToDeckZ': DECK,
                                                                       'clearHeightSillAtDeckConceptTop': round(2.05 - DECK, 3), 'clearHeightIfTopRaisedTo15cmBelowUpperFold': round(min(lo) - 0.15 - DECK, 3), 'sideLeanAtOpening': round(H.params(yc)[11], 3)})
out = {'task': 'ART-SHIP-C03 playable greybox: contract-independent hull measurements', 'concept': {'path': 'Starship-Interior/artifacts/ship-concepts/snowowl-c03-v2/c03_hull.py', 'sha256': HULLSHA, 'version': 'v2.1, confirmed direction'},
       'frame': 'concept metres: Y fore-aft (nose +Y), X starboard, Z up', 'deckZ': DECK, 'groundZ': GROUND, 'deckAboveGround': round(DECK - GROUND, 3), 'wallAllowance': WALL, 'reeferZoneY': list(REEFER), 'holdSpanUsedForMinima': list(HOLD),
       'minOverHold': {'deckWidth': round(2 * span('innerHalfWidthAt', '0.0', HOLD)[0], 3), 'widthAt1.8m': round(2 * span('innerHalfWidthAt', '1.8', HOLD)[0], 3), 'widthAt2.0m': round(2 * span('innerHalfWidthAt', '2.0', HOLD)[0], 3), 'widthAt2.4m': round(2 * span('innerHalfWidthAt', '2.4', HOLD)[0], 3),
                       'ceilingAtCentre': span('ceilingAboveDeckAtX', '0.0', HOLD)[0], 'ceilingAtX3.0': span('ceilingAboveDeckAtX', '3.0', HOLD)[0], 'ceilingAtX4.0': span('ceilingAboveDeckAtX', '4.0', HOLD)[0]},
       'portHatches': hatch, 'conceptCorridor': H.CORRIDOR, 'conceptContainers': H.CONTAINERS, 'gear': H.GEAR, 'crewAirlockY': [0.9, 2.3], 'stations': rows}
os.makedirs(os.path.dirname(OUT), exist_ok=True); json.dump(out, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('C3_MEASURE deck above ground', out['deckAboveGround'], '| min over hold', json.dumps(out['minOverHold']), '\n hatches', json.dumps(hatch))
