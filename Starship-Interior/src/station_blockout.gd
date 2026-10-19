extends RefCounted
## v33 maintained wall skins on the approved v29 massing. Footprints stay unchanged.
var a: RefCounted
const CLEARANCE_X := 18.0

static func enabled() -> bool:
	return bool(ProjectSettings.get_setting("port_preview/enabled",false)) or "--port-blockout" in OS.get_cmdline_user_args()

static func palette(ship: Node3D) -> void:
	for pair in [["block_light","9b9e9f"],["block_mid","727779"],["block_dark","494f52"]]:
		ship.material(pair[0],pair[1],0,.88)
	preload("res://src/station_finish.gd").palette(ship)
	preload("res://src/station_wall.gd").palette(ship)
	preload("res://src/station_dock_detail.gd").palette(ship)

static func neutralize_dock(node: Node,ship: Node3D) -> void:
	# Called after ship finish conversion. Keep rails metallic; coat only walkable tiles.
	for item in node.find_children("*","MeshInstance3D",true,false):
		item.layers=2|8
		var size: Vector3=item.mesh.get_aabb().size
		if size.y<.04 and size.x>1 and size.z>1 and item.material_override in [ship.materials.trim,ship.materials.floor]:
			item.material_override=ship.materials.station_deck
			ship.finish_mesh(item)

static func obstructs(local: Vector3) -> bool:
	# The old quay is gone. Protect the main station core beginning at x24, allowing for the hull.
	return AABB(Vector3(CLEARANCE_X,-20,-90),Vector3(127,56,129)).has_point(local)

func _init(factory: RefCounted) -> void:
	a=factory

func mass(title: String,outline: Array,bottom: float,top: float,bevel: float,mat: String="block_mid") -> MeshInstance3D:
	mat=finish_material(mat)
	var center:=Vector2.ZERO
	for p in outline: center+=p/float(outline.size())
	var rings: Array=[[],[],[],[]]
	for p in outline:
		var inward: Vector2=(center-p).normalized()*bevel
		rings[0].append(Vector3(p.x+inward.x,bottom,p.y+inward.y))
		rings[1].append(Vector3(p.x,bottom+minf(bevel,(top-bottom)*.25),p.y))
		rings[2].append(Vector3(p.x,top-minf(bevel,(top-bottom)*.25),p.y))
		rings[3].append(Vector3(p.x+inward.x,top,p.y+inward.y))
	var polys: Array=[rings[0],rings[3]]
	for k in 3:
		for i in outline.size():
			var j: int=(i+1)%outline.size()
			polys.append([rings[k][i],rings[k][j],rings[k+1][j],rings[k+1][i]])
	var m: MeshInstance3D=a.faces(polys,mat,Vector3(center.x,(bottom+top)*.5,center.y))
	m.name=title
	if title in ["FreightCore","UpperCore","DockShoulder","AftQuay","BerthFoundation"]:
		wall_structure(outline,bottom+bevel,top-bevel,center,mat,title=="UpperCore")
		if title!="BerthFoundation": roof_structure(outline,top,bevel,center)
	return m

func finish_material(key: String) -> String:
	return {"block_light":"station_ivory","block_mid":"station_slate","block_dark":"station_dark"}.get(key,key)

func roof_structure(outline: Array,top: float,bevel: float,center: Vector2) -> void:
	var inner: Array=[]
	for p in outline: inner.append(p+(center-p).normalized()*(bevel+1.1))
	# Inset maintenance boundary and broad roof bays; all sit on the original surface.
	for i in inner.size():
		var p: Vector2=inner[i];var q: Vector2=inner[(i+1)%inner.size()]
		a.beam(Vector3(p.x,top+.028,p.y),Vector3(q.x,top+.028,q.y),.07,"port_dark")
	for x in range(20,120,12):
		var cuts: Array[float]=[]
		for i in inner.size():
			var p: Vector2=inner[i];var q: Vector2=inner[(i+1)%inner.size()]
			if (p.x<=x and q.x>x) or (q.x<=x and p.x>x): cuts.append(lerpf(p.y,q.y,(x-p.x)/(q.x-p.x)))
		if cuts.size()==2:
			a.beam(Vector3(x,top+.025,cuts[0]),Vector3(x,top+.025,cuts[1]),.045,"port_dark")

func wall_structure(outline: Array,bottom: float,top: float,center: Vector2,mat: String,occupied: bool) -> void:
	# Continuous belts and thin wall skins derive from the actual wall plane, not added buildings.
	var inside:=Vector3(center.x,(bottom+top)*.5,center.y)
	for i in outline.size():
		var p: Vector2=outline[i];var q: Vector2=outline[(i+1)%outline.size()]
		var n:=Vector2(q.y-p.y,p.x-q.x).normalized()
		if n.dot((p+q)*.5-center)<0: n=-n
		var outward:=Vector3(n.x,0,n.y)
		var start:=Vector3(p.x,0,p.y)+outward*.045
		var end:=Vector3(q.x,0,q.y)+outward*.045
		var belt: float=lerpf(bottom,top,.28)
		wall_quad(start,end,belt-.35,belt+.35,"port_dark",inside)
		for y in [bottom+.18,top-.18]:
			a.beam(start+Vector3.UP*y,end+Vector3.UP*y,.16,"port_metal")
		var divisions:=maxi(1,int(ceil(p.distance_to(q)/11.0)))
		for j in divisions:
			var left: Vector3=start.lerp(end,(j+.012)/divisions)+outward*.025
			var right: Vector3=start.lerp(end,(j+.988)/divisions)+outward*.025
			if top-bottom>1.4:
				preload("res://src/station_wall.gd").skin(a,left,right,belt+.44,top-.36,mat,inside,float(i*7+j*3)+center.x*.17,occupied)
			if j>0:
				var rib_at: Vector3=start.lerp(end,float(j)/divisions)+outward*.06
				a.beam(rib_at+Vector3.UP*(bottom+.2),rib_at+Vector3.UP*(top-.2),.12,"port_metal")
			if occupied:
				var w0: Vector3=left.lerp(right,.18)+outward*.035
				var w1: Vector3=left.lerp(right,.82)+outward*.035
				var wy: float=lerpf(bottom,top,.68)
				wall_quad(w0,w1,wy-.55,wy+.55,"port_glass",inside)
				if (j+i)%3!=0:
					wall_quad(w0.lerp(w1,.05)+outward*.015,w0.lerp(w1,.85)+outward*.015,wy-.35,wy-.19,"port_warm",inside)

func wall_quad(p: Vector3,q: Vector3,low: float,high: float,mat: String,inside: Vector3) -> void:
	a.faces([[p+Vector3.UP*low,q+Vector3.UP*low,q+Vector3.UP*high,p+Vector3.UP*high]],mat,inside)

func apron() -> void:
	# One landing surface at the original four feet, now carried into the port's plinth.
	a.deck([Vector2(-7.2,-14.5),Vector2(7.2,-14.5),Vector2(10,-11.7),Vector2(10,11.7),Vector2(7.2,14.5),Vector2(-7.2,14.5),Vector2(-10,11.7),Vector2(-10,-11.7)],-2.15,-1.64,"station_deck")
	mass("BerthFoundation",[Vector2(-9,-11),Vector2(-6,-14),Vector2(8,-14),Vector2(29,-10),Vector2(35,7),Vector2(27,17),Vector2(-5,13),Vector2(-9,9)],-7,-2.15,2.0,"block_mid")
	mass("ConcoursePlinth",[Vector2(8,-5.6),Vector2(26,-7),Vector2(32,4),Vector2(26,8),Vector2(8,5.6)],-6,-.09,1.2,"block_mid")
	# Vestibule ends inside the main shoulder. Original walking floor and rails remain.
	a.shell([[17.95,3.6,-.5,4.0],[21,5.2,-1,5.4],[28,5.2,-1,5.4]],0,"station_ivory")
	a.box(Vector3(17.89,1.4,0),Vector3(.1,2.8,2.7),"port_dark")
	a.port_sign("站区暂未开放",Vector3(17.685,2.13,0),-PI*.5,.0036)
	# Paired solid quay shoulders leave the existing z +/-4.5 walking corridor clear.
	mass("DockShoulder",[Vector2(14,-5.6),Vector2(14,-20),Vector2(23,-24),Vector2(39,-15),Vector2(34,-6)],-10,6.2,.8,"block_mid")
	mass("AftQuay",[Vector2(14,5.6),Vector2(48,3),Vector2(58,16),Vector2(50,27),Vector2(21,27),Vector2(14,20)],-10,5.2,.8,"block_mid")
	berth_finish()

func berth_finish() -> void:
	for side in [-1,1]:
		# Low flush fittings retain the open axial flight corridor.
		for z in [-10,-5,0,5,10]:
			a.box(Vector3(side*8.9,-1.61,z),Vector3(.18,.04,1.5),"port_dark")
			a.box(Vector3(side*8.9,-1.58,z),Vector3(.07,.02,.9),"port_cool")
		for z in [-9,-4,1,6,11]:
			a.box(Vector3(side*4.9,-1.628,z),Vector3(7.1,.012,.035),"port_dark")
		for loc in [Vector2(1.8,-4.45),Vector2(3.7,8.25)]:
			for dz in [-.72,.72]: a.box(Vector3(side*loc.x,-1.62,loc.y+dz),Vector3(1.4,.018,.1),"port_mark")
	for z in [-8,8]:
		# Each bracket is anchored in a shoulder, not a free-floating streetlight.
		a.beam(Vector3(14.2,4.1,z),Vector3(12,4.1,z),.20,"port_metal")
		a.box(Vector3(12,4.1,z),Vector3(.55,.22,.9),"port_dark")
		a.box(Vector3(11.98,3.98,z),Vector3(.34,.035,.65),"port_warm")
		a.lamp(Vector3(11.8,3.9,z),Vector3(1,-1.6,z*.65),Color("e5dfcc"),3.8,22,52)
	# Pressure ribs use the original vestibule's profiles; no new obstruction or shell volume.
	for profile in [[18.1,3.72,-.5,4.08],[21,5.3,-1,5.48],[27.8,5.3,-1,5.48]]:
		a.rib(profile[0],profile[1],profile[2],profile[3],0,.14)
	a.box(Vector3(17.94,3.45,0),Vector3(.16,.14,3.2),"port_dark")
	a.box(Vector3(17.85,3.4,0),Vector3(.04,.08,2.7),"port_warm")
	a.lamp(Vector3(17.6,3.3,0),Vector3(14,.2,0),Color("e9d9ba"),.85,9,62)
	# Linear diffuse fill supplements the shadowed key light without grazing-shadow aliasing.
	for z in [-.85,.85]:
		a.lamp(Vector3(17.54,3.3,z),Vector3(17.70,1.2,z*.76),Color("e9d9ba"),3.0,5,72,false)
	for z in [-2.1,2.1]:
		# Surface safety marking: its thin backing must not create grazing-light shadow teeth.
		var marking: MeshInstance3D=a.box(Vector3(17.94,1.9,z),Vector3(.08,1.6,.12),"station_mark")
		marking.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	preload("res://src/station_dock_detail.gd").new(a).build()
	preload("res://src/station_finish.gd").reflections(a.root)
	for light in a.root.find_children("*","SpotLight3D",true,false):
		light.light_size=.025
		light.light_specular=.60

func orbital(_id: String) -> void:
	# A single broad, stepped freight core replaces the long bridge and upright hub.
	mass("FreightCore",[Vector2(26,-6),Vector2(24,-22),Vector2(38,-34),Vector2(78,-42),Vector2(103,-32),Vector2(119,-19),Vector2(110,2),Vector2(72,9),Vector2(43,4)],-12,10,1.4,"block_mid")
	mass("UpperCore",[Vector2(53,-12),Vector2(51,-28),Vector2(88,-35),Vector2(109,-28),Vector2(106,-10),Vector2(87,3),Vector2(63,1)],8,22,1.2,"block_light")
	# Cargo wing is merged into AftQuay's single footprint instead of a shallow stacked cap.
	mass("ServiceRoot",[Vector2(82,-36),Vector2(104,-32),Vector2(114,-46),Vector2(95,-55)],-6,5,1,"block_dark")
	# A side-mounted crescent grows from the far core, rather than making an upright handle.
	var original: Node3D=a.root
	var habitat:=Node3D.new();habitat.name="HabitatArc";original.add_child(habitat)
	habitat.position=Vector3(87,6,-24);habitat.rotation=Vector3(deg_to_rad(-65),-.35,0)
	a.root=habitat
	a.arc(Vector3.ZERO,35,deg_to_rad(-18),deg_to_rad(112),4.2,6.5,"station_ivory")
	for angle in range(-12,110,16):
		a.arc(Vector3.ZERO,35,deg_to_rad(angle-.3),deg_to_rad(angle+.3),4.28,6.58,"port_dark")
	for side in [-1,1]:
		for index in 8:
			var angle: int=-9+index*16
			var center:=Vector3(0,0,side*6.55)
			a.arc(center,35,deg_to_rad(angle),deg_to_rad(angle+7),.65,.035,"port_glass")
			if index%3==1:
				a.arc(center+Vector3(0,0,side*.06),35.1,deg_to_rad(angle+.5),deg_to_rad(angle+5.5),.11,.012,"port_warm")
	a.root=original
	var ends: Array=[]
	for angle in [-18,112]: ends.append(habitat.position+habitat.basis*Vector3(cos(deg_to_rad(angle)),sin(deg_to_rad(angle)),0)*35)
	var low_direction: Vector3=(ends[0]-Vector3(106,-4,-17)).normalized()
	var high_direction: Vector3=(ends[1]-Vector3(75,15,-31)).normalized()
	a.beam(Vector3(106,-4,-17),ends[0]+low_direction*2.5,8,"port_dark")
	a.beam(Vector3(75,15,-31),ends[1]+high_direction*2.5,10,"port_dark")
	# Only a large folded radiator silhouette, with a thick root; no fin detailing yet.
	mass("RadiatorRoot",[Vector2(96,-36),Vector2(109,-32),Vector2(125,-55),Vector2(114,-65)],-4,4,1,"block_dark")
	var panel:=Node3D.new();panel.name="RadiatorPanel";original.add_child(panel)
	panel.position=Vector3(125,0,-65);panel.rotation_degrees.z=-16;a.root=panel
	a.box(Vector3.ZERO,Vector3(14,1.3,32),"port_dark")
	for x in [-6.6,6.6]: a.box(Vector3(x,.72,0),Vector3(.18,.18,31.7),"port_metal")
	for z in range(-14,15,2): a.box(Vector3(0,.68,z),Vector3(13,.06,.05),"port_metal")
	a.root=original
