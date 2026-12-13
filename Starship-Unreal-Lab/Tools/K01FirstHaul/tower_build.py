"""Fitted controls and bridge over the outboard landing."""
from pathlib import Path
HERE=Path(__file__).resolve().parent

def extension(arm):
    a,b=arm.split('        // End-on a deep return,')
    arm=a+'        endReceiver();\n    }\n    // Pair of distinct transfer landings.'+b.split('// Pair of distinct transfer landings.')[1]
    a,b=arm.split('        // Face numbers are physical')
    arm=a+'        cabBridge(x,side,top);\n        for(int i=0;i<4;i++){\n            const double u=x-12.33'+b.split('const double u=x-12.33')[1]
    a,b=arm.split('    void apron(){')
    extra=(HERE/'signal_gantry.inl').read_text('utf8')
    return a+extra+'\n    void build(){'+b.split('    void build(){')[1]

def art(s,patch,unit):
    arm=unit('spur.inl')
    s=patch(s,arm,extension(arm))
    s=patch(s,'FRotator(5.45,0.,-6.5)','FRotator(5.15,-13.7,-6.5)')
    return s
