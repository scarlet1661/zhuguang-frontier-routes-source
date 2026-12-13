"""Suppress history trails only where the K01 LCD actually changes:
speed ribbon, pitch scale, course tick and route, leaving the shell under TSR."""
from kiln import HERE,issue,digest

def inputs():
    return {k:digest(HERE/k) for k in ('glass_editor.py','digits_cook.py')}

def setup(host):
    assert 'r.Velocity.TemporalResponsiveness.Supported=1' in (host/'Config/DefaultEngine.ini').read_text()
    (host/'IsolatedGlass').write_text('993')
    editor=(HERE/'glass_editor.py').read_text('utf8')
    needle="code='return (1.0 - smoothstep(0.110, 0.120, GlassUV.y)) * smoothstep(0.235, 0.250, GlassUV.x);'"
    assert editor.count(needle)==1
    editor=editor.replace(needle,"""code='''float2 g=GlassUV;
float header=(1.-smoothstep(.11,.12,g.y))*smoothstep(.235,.25,g.x);
float drums=smoothstep(.215,.24,g.y)*(1.-smoothstep(.652,.677,g.y))*(1.-smoothstep(.457,.49,g.x));
float gyro=smoothstep(.43,.48,g.x)*(1.-smoothstep(.811,.85,g.y));
float leftScale=smoothstep(.55,.61,g.y)*(1.-smoothstep(.78,.80,g.y));
return max(header,max(drums,max(.86*gyro,.72*leftScale)));'''""")
    path=host/'lcd.py'
    path.write_text(editor,'utf8')
    return path

if __name__=='__main__':
    issue('readout102',993,'FirstHaulGlass','FIRST_HAUL_GLASS',inputs,setup,('M_BridgeDigits',),
          dict(temporalMask='verticalScales',asset='/Game/FirstHaulGlass/M_BridgeDigits'))
