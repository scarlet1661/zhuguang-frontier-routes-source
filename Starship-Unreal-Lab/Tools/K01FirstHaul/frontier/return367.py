"""Show both the extra runs and net projected total. Stock can displace a later batch."""
def install(change,read,unit):
    anchor=unit('capacity366.h').strip()
    change('ClientHUD.cpp',(anchor,anchor+'\n'+unit('capacity367.h')))
    trigger='const auto future366=Cap366::forecast(x362,b,station366,!own366);'
    change('Workbench298.inl',
        (trigger,unit('capacity367_forecast.inl').strip()),
        ('Ruling(Mid,9);\n            const auto& entries366',unit('capacity367_volume.inl')+'            Ruling(Mid,9);\n            const auto& entries366'),
        ('第 %d 班扩建后 · 本站增产','第 %d 班扩建后 · 加班产出'),
        ('各站合计增产','各站加班产出'),
        ('增产归当地库存 · 不派发现金','产出入当地仓 · 仅成交入账'),
        ('按当班余料和空位回看，未计入产量','回看按当班条件 · 试算按现行排程'))
