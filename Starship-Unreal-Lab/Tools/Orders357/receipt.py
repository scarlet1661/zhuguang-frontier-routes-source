"""Collect MAIN357 measured data and original image identities; no visual pass is inferred."""
import hashlib,json
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]
OUT=LAB/'Automation/Evidence/Orders357'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),'utf8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(LAB).as_posix()
def main():
 plan=read(OUT/'normal-r7/plan.json');exe=plan['normalExecutableSHA']
 result=dict(task='MAIN357',version=357,normalExecutableSHA=exe,resolutions={},syntheticOnly=True,
  manualPilotingFeelVerified=False,osInput=False,nativeWindows=0,personalSaveAccessed=False)
 originals={}
 for h in (720,1080):
  root=OUT/f'shipping-r7/{h}/meadow_return';s=read(root/'status.json')
  assert s['passed'] and s['sha256']==exe and s['pid'] is None
  p=read(root/'phase-94.json')['presentationMetrics'];q=read(root/'phase-95.json')['presentationMetrics']
  assert p['finalState']==q['recoveredState']
  assert p['credits']==4871 and q['purchaseTotal']==597 and q['credits']==4274
  shots=p['samples']+q['samples']
  assert all(x['worldInstrument0']==x['instrument0'] for x in shots)
  imgs=read(root/'originals.json')
  for name,digest in imgs.items():
   assert sha(root/name)==digest
   originals[rel(root/name)]=digest
  by={x['file']:x for x in shots}
  text=lambda name:[t['text'] for t in by[name]['ui']['texts']]
  row=dict(receipt=rel(root/'status.json'),passed=True,crossProcessStateEqual=True,settlements=q['settlements'],
   purchaseTotal=q['purchaseTotal'],postPurchaseCredits=q['credits'],snapshots=shots,
   routeRows=[t for t in text('tr-route.png') if '量子' in t or '当前停靠' in t],
   actualBayUnits=by['hv-parts-ready.png']['bayUnits'],
   comparisonTexts=text('tr-compare.png'),
   afterDestination=by['tr-helm-meadow.png']['navigationDestination'])
  assert row['actualBayUnits']==[0,0,0,8,0] and row['afterDestination']=='meadow'
  result['resolutions'][str(h)]=row
  other=OUT/f'shipping-r7/{h}/relief';st=read(other/'status.json')
  assert st['passed'] and st['sha256']==exe
  for name,digest in read(other/'originals.json').items():
   assert sha(other/name)==digest;originals[rel(other/name)]=digest
 result['values']=dict(port='haven',cycle=9,partsUnits=8,purchaseTotal=597,creditsBeforeBuy=4871,
  creditsAfterBuy=4274,freeAfterUnits=16,unitBasis='whole 8 U batch, not first-unit price',
  samePortSaleQuote=467,samePortProfit=-130,relayProjectedSale=669,relayProjectedProfit=72,
  meadowProjectedSale=894,meadowProjectedProfit=297,transportCostsIncluded=False,
  actualSalePerformed=False,quantumMenuSeconds=dict(relay=34,meadow=28,agri_surface=28,mining_surface=40),
  quantumScope='current damaged independent profile menu, not wall-clock measured duration')
 result['observations']=[
  'Normal Tick already refreshes cabin; old Orders357 audit skipped Cabin.Apply. Harness corrected, not navigation/save data.',
  'Busy F2 buy/sell are explanation actions, C there does not depart; F1 C reports remaining cargo.',
  'A new explicit next-orders entry opens orders; ordinary F2 keeps damaged ship yard default.',
  'Load and return complete before departure; choosing meadow updates actual world instrument in same session.',
  'Actual packaged RenderOffScreen/Slate paths; accelerated simulation; no operating-system input.'
 ]
 write(OUT/'native-results.json',result)
 write(OUT/'originals-for-claude.json',dict(task='MAIN357',normalExecutableSHA=exe,images=originals,
  count=len(originals),source='actual unchanged ordinary Shipping viewport originals; no composite or edited images'))
 print(json.dumps(dict(passed=True,images=len(originals),sha=exe)))
if __name__=='__main__':main()

