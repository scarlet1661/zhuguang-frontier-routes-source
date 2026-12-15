"""Flight deck light falling off behind the title's near-plane controls."""

def apply(read,write,unit,patch,version):
    title='WayfarerTitle316.inl'
    plates='WayfarerWorkbenchColors.h'
    s=read(title)
    # Retain action ID, focus, pointer hit box and departure layers. The
    # position indicator belongs with the action, below the altitude tape.
    s=patch(s,'State.Action,4,789,916,342,89,30','State.Action,4,789,936,342,87,30')
    s=patch(s,'430,863,1060,51,Status,17,98','430,887,1060,47,Status,18,77')
    write(title,s)
    # Work on the existing visor layer. No opaque card, no changes to the
    # glass instruments, luminance, saved pose, or the physical HUD in flight.
    p=patch(read(plates),'{.586f,dark(.09f)},{.80f,dark(.46f)},{1,dark(.955f)}',
        '{.575f,dark(.087f)},{.668f,dark(.20f)},{.737f,dark(.56f)},'
        '{.793f,dark(.872f)},{.832f,dark(.995f)},{.899f,dark(.998f)},{1,dark(.979f)}')
    write(plates,p)
    runtime='WayfarerRuntime.cpp'
    r=patch(read(runtime),'686.f+33.f*Coast','757.f+36.f*Coast')
    r=patch(r,'22.f-35.f*Coast,8.f+12.f*Coast','11.f-27.f*Coast,20.f+11.f*Coast')
    write(runtime,r)
