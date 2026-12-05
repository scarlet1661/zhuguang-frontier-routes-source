# TL26 loaded-cart return A formal (Claude): probe 2: the accepted load figures and the cart / module collision boxes of the base proposal.
# Usage: python -B mrf_probe2.py <candidate-machinery-handover-b dir>
import sys, os, json
sys.dont_write_bytecode = True
BASE = sys.argv[1]; j = os.path.join; CK = json.load(open(j(BASE, 'data', 'check.json'), encoding='utf-8')); CB = json.load(open(j(BASE, 'data', 'collision-proposal.json'), encoding='utf-8'))
print('check keys', list(CK.keys())); st = CK['study']; print('study keys', list(st.keys())); print('load', json.dumps(st['load'], ensure_ascii=False)[:2500])
print('counts', CB['counts'], 'keys', [k for k in CB if k not in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')])
for x in CB['moving']:
    if x.get('mechanism') in ('service_cart', 'service_module'): print(' ', x['name'], x.get('part'), x['mechanism'], json.dumps(x['states']), json.dumps(x.get('handover', {}).get('seated')), json.dumps(x.get('handover', {}).get('landed')))
print(json.dumps([x for x in CB['moving'] if x.get('mechanism') == 'service_cart'][0], ensure_ascii=False))
