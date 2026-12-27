"""Kestrel exterior zones: one existing .cpp, no cook, no new assets. Same change/read/unit hooks as the other frontier modules."""
def install(change,read,unit):
    head='#ifndef WF_KESTREL_FORMED_SKINS\n'
    paint='    for(const FJob& Job:PaintQueue)Job.Piece->SetMaterial(Job.Index,Job.Coat);\n'
    change('CabinPresentation.cpp',
        (head,unit('zones102.inl')+head),
        (paint+'}\n',paint+'#if WF_ZONES_102\n    WFZones102::Configure(PaintQueue);\n#endif\n}\n'))
