# ART-UI-05 (Claude): what 4 U of collected parts would actually fetch at each port, from a saved state, with a Python port of the installed
# WFEconomy pricing (WayfarerEconomy.cpp: Base table, UnitPrice, TradeTotal, Restock, Focus, AdvanceMarket / ProjectedMarket, meadow parts
# demand while the greenhouse shortage is unbooked). The docked port is quoted on the current market (as the installed sell quote);
# other stations one market cycle ahead (as the installed destination forecast). Profit = proceeds - hold cost basis (as QuoteSummary).
# Only the parts-relevant rules are ported; the engine result is authoritative. Usage: python pt_sell_quotes.py <state json> <out json>
import sys, json, math, copy
SRC, OUT = sys.argv[1:3]
GOODS = ['water', 'food', 'medicine', 'ore', 'parts']; PLACES = ['haven', 'relay', 'meadow']
MARKET = [[[38, 30, 48], [60, 48, 40], [180, 145, 12], [130, 110, 12], [95, 75, 32]], [[110, 90, 12], [165, 135, 16], [330, 270, 8], [45, 35, 60], [115, 90, 24]],
          [[65, 50, 24], [38, 30, 48], [250, 200, 10], [85, 65, 20], [150, 120, 12]]]
NAMES = {'haven': '启明港', 'relay': '远望站', 'meadow': '麦穗站', 'agri_surface': '青禾地表港', 'mine_surface': '石脊矿港'}


def base(port, good, col):
    return MARKET[PLACES.index(port)][GOODS.index(good)][col]


def unreserved(E):
    f = E.get('frontier')
    return max(0, 8 - f['delivered']) if f and not f.get('booked') else 0


def focus(E, port):
    if port == 'meadow' and unreserved(E) > 0:
        return 'parts'
    return GOODS[(E['market']['cycle'] + (3 if port == 'haven' else 0)) % 4]


def unit_price(E, port, good, buying, stock, supplied):
    basis = base(port, good, 0 if buying else 1); edge = max(0, stock - (1 if buying else 0)); normal = base(port, good, 2)
    demand = .35 if focus(E, port) == good else 0.
    if port == 'meadow' and good == 'parts':
        demand = .4 if unreserved(E) > supplied else 0.
    fac = min(1.65, max(.65, 1 + .45 * (normal - edge) / max(24., normal) + demand))
    return max(1, math.ceil(basis * fac) if buying else math.floor(basis * fac))


def trade_total(E, port, good, qty, buying):
    tot = 0
    for j in range(qty):
        on = E['stocks'][port][good] + (-j if buying else j)
        if not buying and port == 'meadow' and good == 'parts':
            on -= min(j, unreserved(E))
        tot += unit_price(E, port, good, buying, on, 0 if buying else j)
    return tot


def move(v, goal, step):
    return min(v + step, goal) if v < goal else max(v - step, goal)


def projected(E, port):
    P = copy.deepcopy(E); m = P['market']
    if m['last_port'] == port:
        return P
    m['cycle'] += 1; m['last_port'] = port; f = P.get('frontier')
    if f and f['phase'] == 'shortage' and not f.get('booked') and m['cycle'] >= f['opened'] + 6:
        f['delivered'] = 8; f['phase'] = 'restoring'
    for st in PLACES:
        for g in GOODS:
            if ('mining' in P and st == 'haven' and g == 'ore') or ('industry' in P and st == 'haven' and g == 'parts') or ('agriculture' in P and st == 'haven' and g == 'food'):
                continue
            normal = base(st, g, 2)
            if st == 'meadow' and g == 'food' and (not f or f['phase'] != 'recovered'):
                normal = 8
            if st == 'meadow' and g == 'parts' and f and f['phase'] == 'shortage':
                normal = 0
            P['stocks'][st][g] = move(P['stocks'][st][g], normal, 8)
    for st in PLACES:
        g = focus(P, st)
        if st == 'haven' and (('mining' in P and g == 'ore') or ('agriculture' in P and g == 'food')):
            continue
        P['stocks'][st][g] = max(0, P['stocks'][st][g] - 6)
    return P


S = json.load(open(SRC, encoding='utf-8')); D = S.get('finalState', S); E = D['economy']; dock = D['flight']['dock']; held = E['hold']['parts']; qty = held['units']; cost = held['cost']
rows = []
for port in PLACES:
    M = E if port == dock else projected(E, port); tot = trade_total(M, port, 'parts', qty, False)
    first = unit_price(M, port, 'parts', False, M['stocks'][port]['parts'], 0)
    rows.append({'port': port, 'name': NAMES[port], 'when': 'now (docked)' if port == dock else 'after one arrival (projected cycle %d)' % M['market']['cycle'],
                 'stockAtSale': M['stocks'][port]['parts'], 'firstUnit': first, 'total': tot, 'perUnit': round(tot / qty, 2), 'profit': tot - cost,
                 'greenhousePremium': port == 'meadow' and unreserved(M) > 0, 'greenhouseRemaining': unreserved(M) if port == 'meadow' else None})
buy_here = unit_price(E, dock, 'parts', True, E['stocks'][dock]['parts'], 0)
out = {'source': SRC, 'dock': dock, 'credits': D['credits'], 'held': {'units': qty, 'cost': cost, 'perUnit': round(cost / qty, 2)}, 'cycle': E['market']['cycle'],
       'quotes': rows, 'surfacePortsBuyParts': False,
       'installedColumn': {'buyHereFirstUnit': buy_here, 'marginToDestinationFirstUnit': {r['port']: r['firstUnit'] - buy_here for r in rows if r['port'] != dock}}}
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for r in rows:
    print(r['name'], r['when'], 'stock', r['stockAtSale'], 'first', r['firstUnit'], 'total', r['total'], 'profit', r['profit'], 'premium' if r['greenhousePremium'] else '')
print('held', qty, 'U cost', cost, '| installed margin column (first unit vs buy here %d):' % buy_here, out['installedColumn']['marginToDestinationFirstUnit'])
