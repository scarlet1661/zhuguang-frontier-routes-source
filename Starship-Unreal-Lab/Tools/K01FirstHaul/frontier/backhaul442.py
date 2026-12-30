"""In-person return space at the two surface suppliers. Use only docked market offers."""

def install(change,read,unit):
    name='Workbench298.inl'
    text=read('Wayfarer'+name)
    i=text.index('// A spare-space offer is a view into the exact trade quote')
    j=text.index('// Give the two competing requests',i)
    assert 'SessionNow.Dock()!=TEXT("relay")' in text[i:j] and 'ReturnCoLoad(' in text[i:j]
    change(name,
        (text[i:j],unit('backhaul442.inl')+'\n'),
        ('if(!ReturnOrder.IsEmpty()&&Good==TEXT("ore")&&G.Session.Dock()==TEXT("relay")){',
         'if(!ReturnOrder.IsEmpty()&&Trade.Buying&&((Good==TEXT("ore")&&In(G.Session.Dock(),{"relay","mine_surface"}))||\n'
         '            (Good==TEXT("food")&&G.Session.Dock()==TEXT("agri_surface")))){'),
        ('if(B(Remembered,"acceptable")){',
         'if(B(Remembered,"acceptable")&&S(Remembered,"destination")==TEXT("haven")&&WFEconomy::Destination(D)==TEXT("haven")){'))
