"""Show actionable fitting conflicts; previous human-review editions remain individually reproducible."""
def install(change,read,unit):
    anchor='class SWayfarerVein : public SLeafWidget {'
    change('ClientHUD.cpp',(anchor,unit('fit_plan314.inl')+'\n'+anchor))
    body=read('WayfarerWorkbench298.inl')
    a=body.index('    DuoRead(Right,TEXT("设备总重")',body.index('void Switchboard298('))
    b=body.index('    BenchAction(TEXT("bus:save")',a)
    change('Workbench298.inl',
        ('int RigSlot=0,RigDraft=-1,RigRevision=-1;', 'int RigSlot=0,RigDraft=-1,RigRevision=-1,UndoFit314=-1;'),
        ('RigHull=hull;RigDraft=before;RigRevision=revision;', 'RigHull=hull;RigDraft=before;RigRevision=revision;UndoFit314=-1;'),
        ('RigDraft=ZGBus::replace(RigDraft,pos,id);','UndoFit314=-1;RigDraft=ZGBus::replace(RigDraft,pos,id);'),
        (body[a:b],unit('fit_cards314.inl')),
        ('RigDraft=-1;RigIssue.Empty();Rebuild();','RigDraft=-1;UndoFit314=-1;RigIssue.Empty();Rebuild();'))
