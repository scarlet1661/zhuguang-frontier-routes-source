"""An older save may allow a repair panel before its first district watch."""
def install(change,read,unit):
    line='Row298(Mid,TEXT("冷却泵组"),UI.Pump,UI.Fault?WFBenchColor::Loss:WFBenchColor::Good);'
    change("Workbench298.inl",
        (line,line+'''
            if(!UI.Docked&&!HasWatch298()&&WFEngineer::Employed(Data)){
                const int held361=I(M(Data,"engineer"),"escrow");
                if(held361>0)Row298(Mid,TEXT("轮机员工资"),FString::Printf(TEXT("已预留 %d CR"),held361),WFBenchColor::Amber);
            }'''),
        ('[this,Id](){Runtime->Game->DriveCrewCommand(Id);Rebuild();}',
         '[this,Id,stamp361=RosterStamp360(G.Session.Data())](){if(!StillHere360(stamp361))return;Runtime->Game->DriveCrewCommand(Id);Rebuild();}'),
        ('TEXT("离港工资还差")','TEXT("下趟工资还差")'))
