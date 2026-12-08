from pathlib import Path
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;OLD=HERE.parent/'Review387'
for name in ('verify.py','browser.py','publish.py','review.py','desktop.ps1','finish.py'):
 s=(OLD/name).read_text('utf-8-sig').replace('Review387','Review388').replace('MAIN387','MAIN388').replace('native387','native388')
 if name=='verify.py':
  s=s.replace("SOURCES=(*guards.SOURCES,'Private/WayfarerPracticeHUD387.inl')","SOURCES=(*guards.SOURCES,'Private/WayfarerPracticeHUD387.inl','Private/WayfarerPracticeMotion388.inl')")
  s=s.replace("(HERE/'HudNative.inl').read_text('utf8')","(HERE.parent/'Review387/HudNative.inl').read_text('utf8')+'\\n'+(HERE/'HudNative.inl').read_text('utf8')")
  s=s.replace('Set(Measurements,"patch387",Widget->VerifyPatch387());','Set(Measurements,"patch387",Widget->VerifyPatch387());Set(Measurements,"motion388",Widget->VerifyMotion388());')
  s=s.replace("return dict(r,camera385=c,patrol386=p,patch387=h)","m=report['stability']['motion388'];assert m['passed'],m\n return dict(r,camera385=c,patrol386=p,patch387=h,motion388=m)")
 if name=='browser.py':
  s=s.replace('staging-p0','staging-motion').replace('source-p0/u12_checks.js','source-motion/u12m_checks.js').replace('u12_checks_cpu.js','u12m_checks_cpu.js').replace("report=OUT/'browser.json'","report=OUT/'browser';report.mkdir(exist_ok=True)")
  s=s.replace("PKG/'session.html'","PKG/'motion.html'").replace("d=json.loads(report.read_text('utf8'));assert d['passed'],d['failures']","d=json.loads((report/'motion-checks.json').read_text('utf8'));assert not d['failures'],d['failures']")
 if name=='publish.py':
  s=s.replace('Wayfarer-Playable-387','Wayfarer-Playable-388').replace("==387","==388").replace('release.build(387)','release.build(388)').replace("Review386/normal/installed.json","Review387/normal/installed.json").replace('client.install(386,387)','client.install(387,388)')
  s=s.replace('SHOTS = {','SHOTS = {\n    113: ["motion-hit","motion-hit-end","motion-arrival","motion-arrival-end","motion-blocked","motion-blocked-end","motion-paused","motion-resumed","motion-rapid","motion-rapid-end","motion-reduced","motion-restarted","motion-view","motion-result"],')
 if name=='desktop.ps1':s=s.replace('Review386','Review387').replace('MAIN386','MAIN387').replace(' -eq 387',' -eq 388').replace('=387','=388')
 (HERE/name).write_text(s,'utf8')
print('MAIN388 runners reuse existing ordinary-client gates.')
