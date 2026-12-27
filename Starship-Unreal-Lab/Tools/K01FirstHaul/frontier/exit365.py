"""Preview residual local intake under a real lease without posting a receipt."""
def install(change,read,unit):
    old=next(s for s in read('WayfarerWorkbench298.inl').splitlines() if '当前本地收货余位' in s)
    region=unit('lease364.h').strip()
    change('ClientHUD.cpp',(region,region+'\n'+unit('lease_preview365.h')))
    change('Workbench298.inl',(old,'                '+unit('lease_preview365.inl').strip()))
