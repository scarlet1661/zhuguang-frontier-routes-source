"""Display physical receipt and the ready buttons in the first painted frame after release."""
def apply(read,write,unit,patch,version):
    f='WayfarerWorkbench298.inl'
    s=read(f)
    edge='if(Ready&&!WasReady){Motion->Start(Cue::Ready);Refusal.Empty();}'
    # The workbench normally polls its static tree at 10 Hz. Live bindings
    # change every frame, so invalidate that tree on the same cargo edge.
    s=patch(s,edge,edge+'''
            if(Ready!=WasReady||Stage!=LastUnload||Received!=WasReceived)Clock=.1f;''')
    # The vacant deck is a useful physical receipt too. Holding this feed
    # keeps the receipt stable when the last cart parks.
    s=patch(s,'if(CargoDesk298()&&Cargo.Busy())BayView298(Right);',
              'if(CargoDesk298())BayView298(Right);')
    write(f,s)
