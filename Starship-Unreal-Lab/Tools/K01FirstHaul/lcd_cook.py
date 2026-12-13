"""Suppress history trails only where the K01 LCD actually changes:
speed ribbon, pitch scale, course tick and route, leaving the shell under TSR."""
from kiln import HERE,issue,digest

def inputs():
    return {k:digest(HERE/k) for k in ('glass_editor.py','lcd_cook.py')}

def setup(host):
    assert 'r.Velocity.TemporalResponsiveness.Supported=1' in (host/'Config/DefaultEngine.ini').read_text()
    (host/'IsolatedGlass').write_text('993')
    editor=(HERE/'glass_editor.py').read_text('utf8')
    needle="code='return (1.0 - smoothstep(0.110, 0.120, GlassUV.y)) * smoothstep(0.235, 0.250, GlassUV.x);'"
    assert editor.count(needle)==1
    editor=editor.replace(needle,"""code='''float2 g=GlassUV;
float2 inboard=smoothstep(float2(.004,.004),float2(.015,.015),min(g,1.0-g));
return min(inboard.x,inboard.y);'''""")
    path=host/'lcd.py'
    path.write_text(editor,'utf8')
    return path

if __name__=='__main__':
    issue('readout103',993,'FirstHaulGlass','FIRST_HAUL_GLASS',inputs,setup,('M_BridgeDigits',),
          dict(temporalMask='insetFace',asset='/Game/FirstHaulGlass/M_BridgeDigits'))
