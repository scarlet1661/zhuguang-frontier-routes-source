"""Refit the existing cut covers, rear head shell, steel heel slides and the stick-cable termination.

Dimensions are hull centimetres. Nothing here drives the seat position or the foot controls.
The sewn borders stay in their photographed positions. All facing fabrics keep their existing cut UVs.
"""
from math import cos, exp, pi, sin

import bpy
from mathutils import Vector


HEAD = "Head | one sewn pad with loaded cheeks"
SHELL = "Head | dished moulded rear carrier and returned lip"
PAN = "Upholstery | waterfall seat and formed thigh rolls"
BACK = "Upholstery | one lumbar shoulder and thoracic cover"
HEELS = tuple("K01 pedals | longitudinal pressed heel slide " + side for side in ("-1", "1"))
CABLE = "Seat works | sidestick harness to seat pan"
GLAND = "Seat works | captive pan feedthrough and tapered cable boot"
CARRIAGE = "K01 | pilot seat carriage and arm pads"


def ramp(start, end, x):
    t = max(0., min(1., (x-start)/(end-start)))
    return t*t*(3.-2.*t)


def gaussian(offset, width):
    return exp(-(offset/width)**2)


def shape_cover(obj, axis, displacement):
    for v in obj.data.vertices:
        v.co[axis] += displacement(*v.co)
    obj.data.update()


def head_contact(x, y, z):
    # Occipital pocket between the loaded cheeks and the shallow transverse
    # draw below it. Tension tapers to zero before the original sewn side darts.
    side = abs(y)
    inside = (1.-ramp(10.6, 12.85, side))*ramp(701., 704., x)
    inside *= ramp(161.2, 163.1, z)*(1.-ramp(177.8, 181., z))
    bowl = 1.24*gaussian(y, 7.8)*gaussian(z-171.1, 5.15)
    draw_line = 165.1+.020*y*y+.025*y
    tuck = .47*gaussian(z-draw_line, .95)*gaussian(side-6.8, 7)
    pad_roll = .22*gaussian(z-draw_line+1.27, 1.4)
    return inside*(-bowl-tuck+pad_roll)


def thigh_contact(x, y, z):
    # Each thigh sits in a widening shallow cradle, with an uncut foam bridge
    # at the front. The steel pan, piping and the fitted side bolsters stay fixed.
    side = abs(y)
    inside = ramp(696,704,x)*(1-ramp(742,751,x))*(1-ramp(16,19.1,side))*ramp(64,67.3,z)
    track = 8.6+.072*(x-711.)
    pocket = 1.02*gaussian(side-track, 5.7)*gaussian(x-718, 16.5)
    hip = .47*gaussian(side, 14)*gaussian(x-711, 9.7)
    eased_front = .16*gaussian(side-track,5)*gaussian(x-738,4.6)
    return inside*(-pocket-hip+eased_front)


def torso_contact(x, y, z):
    # Two broad, compliant areas either side of the spine. The original
    # transverse welt and moving shoulder straps lie outside this deformation.
    side = abs(y)
    inside = ramp(708.,711.7,x)*(1-ramp(7.6,9.9,side))*ramp(73,79,z)*(1-ramp(132,138,z))
    lumbar = .72*gaussian(z-85.2,5.5)*gaussian(y,7.8)
    thorax = -.90*gaussian(z-120,10)*gaussian(y,6.7)
    gathering = -.29*gaussian(z-91.8-.034*y*y,1.48)*gaussian(side-4,5.1)
    return inside*(lumbar+thorax+gathering)*ramp(2,5,abs(z-100.1))


def form_carrier(obj):
    # Only refine the seven-sided profile bands to resolve a drawn pressing.
    # Simple subdivision retains all existing rim and socket mating stations.
    modifier = obj.modifiers.new("R18 drawn rear-shell surface resolution", 'SUBSURF')
    modifier.subdivision_type = 'SIMPLE'
    modifier.levels = 2
    modifier.render_levels = 2
    graph = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graph), preserve_all_data_layers=True,
                                           depsgraph=graph)
    obj.modifiers.remove(modifier)
    old = obj.data
    obj.data = mesh
    mesh.name = old.name + " - socket pressing"
    for v in mesh.vertices:
        x, y, z = v.co
        side = abs(y)
        # The two die-pressed haunches fade into the crown and roll off at the
        # carrier's lower bend; these are part of the carrier wall itself.
        y0 = 11.8-.31*(z-164.0)
        mask = (1-ramp(686.9,688.8,x))*ramp(161.8,164.3,z)*(1-ramp(173.4,177.6,z))
        gain = .61*gaussian(side-y0,1.9)+.20*gaussian(side-y0,4.25)
        v.co.x -= gain*mask
    mesh.update()


def heel_press(side):
    def height(x, y, z):
        lateral = (y-side*25)*side
        inside = ramp(781.6,784.4,x)*(1-ramp(808.7,812.25,x))*(1-ramp(15.30,16.35,abs(lateral)))
        # A single swept horseshoe of sheet metal locating the heel, open at
        # the pedal end. Do not sink the embossed sheet through the carrier.
        t = (x-783.)/29
        path = 10.2+3.7*ramp(0,1,t)
        flank = (.74+.16*side*lateral/17)*gaussian(abs(lateral)-path,1.75)
        rear = .44*gaussian(x-785.6-.018*lateral*lateral,1.6)*gaussian(lateral,8.7)
        return inside*(flank*(1-.66*ramp(0.60,1,t))+rear)
    return height


def terminate_harness(cable):
    # The original cable approached above the side lip and disappeared into
    # the cushion pan. Lead the fixed end into a blind feedthrough on the pan.
    pan = bpy.data.objects["Seat base | formed cushion pan"]
    xc, zc = 713.65, 55.9
    def shell_y(x, z):
        hit, p, _, _ = pan.ray_cast(Vector((x,-51.,z)), Vector((0,1,0)))
        if not hit:
            raise ValueError(("missing formed pan below connector", x, z))
        return p.y
    panel = shell_y(xc,zc)
    # section = lateral half-axis, vertical half-axis, stand-off, material
    # Closed ring with a clear central bore, including the turned-under seat
    # against the slightly sloping sheet. The cable seats inside this bore.
    profile=[(2.82,1.72,-.048,0),(2.84,1.73,.03,0),(2.78,1.69,.17,0),
             (2.52,1.49,.27,0),(1.49,1.24,.28,1),(1.33,1.18,.43,1),
             (1.24,1.14,.59,1),(1.15,1.09,.64,2),(.99,.97,.67,2),
             (.94,.93,.89,2),(1.,.96,1.02,2),(.98,.94,1.13,2),
             (.82,.80,1.25,2),(.80,.79,1.62,2),(.85,.83,1.73,2),
             (.83,.81,1.85,2),(.68,.67,2.00,2),(.64,.64,2.52,2),
             (.60,.60,2.63,2),(.55,.55,2.64,2),(.542,.542,2.41,2),
             (.542,.542,.77,1),(.542,.542,.23,1),(.56,.56,-.045,0)]
    verts, faces, slots=[],[],[]
    count=48
    for xr,zr,height,_ in profile:
        for i in range(count):
            a=2*pi*i/count
            x,z=xc+xr*cos(a),zc+zr*sin(a)
            # Flange follows the sheet; 7 mm from it the inner bore is axial.
            y=(1-ramp(.18,.74,height))*shell_y(x,z)+ramp(.18,.74,height)*panel
            verts.append((x,y-height,z))
    for k,(_,_,_,mat_id) in enumerate(profile):
        following=(k+1)%len(profile)
        for i in range(count):
            j=(i+1)%count
            faces.append((k*count+i,k*count+j,following*count+j,following*count+i))
            slots.append(mat_id)
    mesh=bpy.data.meshes.new(GLAND)
    mesh.from_pydata(verts,[],faces)
    for n in ("Frame | anthracite anodised aluminium","Retainer | hard satin edge",
              "K01 seat service | neck bushes and edge welt"):
        mesh.materials.append(bpy.data.materials[n])
    mesh.polygons.foreach_set('material_index',slots)
    for p in mesh.polygons:
        p.use_smooth=True
    mesh.update()
    fitting=bpy.data.objects.new(GLAND,mesh)
    cable.users_collection[0].objects.link(fitting)
    # The final 2.5 cm is axial, with 1.76 cm of physical capture.
    points=cable.data.splines[0].bezier_points
    for point,co in zip(points[-4:],[(701.65,-44.10,62.55),(711.25,-40.45,57.25),
                                     (xc,panel-3.38,zc),(xc,panel-.88,zc)]):
        point.co=co
    last=points[-2]
    last.handle_left_type='FREE'
    last.handle_right_type='FREE'
    last.handle_left=last.co+Vector((0,-.94,0))
    last.handle_right=last.co+Vector((0,.78,0))
    return fitting


def apply():
    if bpy.data.objects.get(GLAND):
        raise ValueError("The R18 seat finish has already been applied")
    for obj,axis,shape in ((HEAD,0,head_contact),(PAN,2,thigh_contact),(BACK,0,torso_contact)):
        shape_cover(bpy.data.objects[obj],axis,shape)
    form_carrier(bpy.data.objects[SHELL])
    for name,side in zip(HEELS,(-1,1)):
        shape_cover(bpy.data.objects[name],2,heel_press(side))
    terminate_harness(bpy.data.objects[CABLE])
    bpy.context.view_layer.update()
    return [HEAD,PAN,BACK,SHELL,*HEELS,CABLE,{"module":CARRIAGE,"object":GLAND,"action":"add"}]
