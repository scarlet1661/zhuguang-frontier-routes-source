"""From the chart to a ship under power. One audio mixer. No detached media."""
def install(read,write,unit,patch,version):
    name='WayfarerGameRuntime.cpp'
    s=read(name)
    s=patch(s,'float Brake=0, Load=0;', 'float Brake=0, Load=0, Dawn=0, QPos=0;')
    s=patch(s,'struct Field {', unit('soundmark.inl')+'\nstruct Field {\n    WakeChord Music;')
    s=patch(s,'slip(Cur.Power,To.Power,.00083f);','''slip(Cur.Power,To.Power,.00083f);
            slip(Cur.Dawn,To.Dawn,Cur.Dawn<To.Dawn?.0001f:.000025f);
            slip(Cur.QPos,To.QPos,.00031f);''')
    s=patch(s,'Left[D]=l;Right[D]=r;', '''Music.mix(l,r,Cur.Dawn,Flow,Cur.QPos,Trim);
            Left[D]=l;Right[D]=r;''')
    s=patch(s,'X.Power=Run?1.f:0.f;X.Fan=G.External?.32f:(G.Seated?.89f:1.05f);',
            '''const bool Title=!G.Started && G.Paused && !G.ReportOpen;
        X.Power=Run||Title?1.f:0.f;
        X.Dawn=Title?1.f:0.f;
        X.Fan=Title?.37f:(G.External?.32f:(G.Seated?.89f:1.05f));''')
    s=patch(s,'if(Run||Mixer){','if(Run||Title||Mixer){')
    s=patch(s,'X.Flow=Excited?', '''X.QPos=Exit?1.f:(Excited?float(Motion.PhaseProgress):0.f);
            X.Flow=Excited?''')
    write(name,s)
