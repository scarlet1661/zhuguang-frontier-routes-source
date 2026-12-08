extends "res://src/ship.gd"
## Kestrel: a compact, continuous, single-deck courier. Exterior and interior
## share coordinates; there is no separate miniature ship or camera teleport.
const Detail = preload("res://src/kestrel_art.gd")
const Cabin = preload("res://src/cabin_art.gd")
const Workbay = preload("res://src/workbay_art.gd")
const BerthArt = preload("res://src/berth_art.gd")
const UpgradeArt = preload("res://src/upgrade_art.gd")
var cabin: Node3D
var workbay: Node3D
var upgrade_art: Node3D
var berth_art: Node3D
const PILOT := Vector3(0,0.12,-7.25)
const PILOT_ACCESS := Vector3(0,0,-5.9)
const SPAWN := Vector3(1.3,0.08,-0.2)
var exhausts: Array[MeshInstance3D] = []
@export_storage var authored_scene := false

func _ready() -> void:
	if authored_scene:
		preload("res://src/ship_scene_bindings.gd").restore(self)
		space()
		space_atmosphere()
		Finishes.environment(self)
		return
	font=Typography.ui(true)
	palette()
	material("hull","9ca4a2",0.25,0.68)
	material("ochre","b87b38",0.2,0.72)
	material("seal","161f26",0.2,0.86)
	material("engine_core","8edbe5",0.2,0.25,2.5)
	material("window","233d4c",0.65,0.18)
	materials.window.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	materials.window.albedo_color.a=0.54
	materials.window.cull_mode=BaseMaterial3D.CULL_DISABLED
	Detail.palette(self)
	cabin=Cabin.new()
	cabin.setup(self)
	add_child(cabin)
	workbay=Workbay.new()
	workbay.setup(self)
	add_child(workbay)
	preload("res://src/station_art.gd").palette(self)
	Finishes.tag(self)
	space()
	space_atmosphere()
	dock()
	structure()
	cockpit()
	living()
	freight()
	service()
	hull()
	get_node("ShipBoarding/MechanismBay").setup(self)
	Detail.interior(self)
	upgrade_art=UpgradeArt.new()
	add_child(upgrade_art)
	upgrade_art.setup(self)
	upgrade_art.capacity_label=workbay.capacity_label
	berth_art=BerthArt.new()
	add_child(berth_art)
	berth_art.setup(self)
	Finishes.apply(self)
	preload("res://src/entry_transition.gd").apply(self)
	preload("res://src/workbay_finish.gd").apply(self)
	preload("res://src/cockpit_finish.gd").apply(self)
	preload("res://src/pressure_liner.gd").apply(self)

func quad(points: Array, mat: String) -> MeshInstance3D:
	var st:=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var normal: Vector3=(points[1]-points[0]).cross(points[2]-points[0]).normalized()
	for i in [0,2,1,0,3,2]:
		st.set_normal(normal)
		st.set_uv(Vector2(points[i].x+points[i].z,points[i].y))
		st.add_vertex(points[i])
	st.generate_tangents()
	var m:=MeshInstance3D.new()
	m.mesh=st.commit()
	var surface: StandardMaterial3D=materials[mat].duplicate()
	surface.cull_mode=BaseMaterial3D.CULL_DISABLED
	m.material_override=surface
	add_child(m)
	return m

func section(z: float, w: float, top: float, bottom: float) -> Array:
	return [Vector3(-w*.77,bottom,z),Vector3(w*.77,bottom,z),Vector3(w,bottom+.55,z),Vector3(w,top-.65,z),Vector3(w*.76,top,z),Vector3(-w*.76,top,z),Vector3(-w,top-.65,z),Vector3(-w,bottom+.55,z)]

func loft(sections: Array, mat: String, glazed: bool=false) -> void:
	for j in sections.size()-1:
		var a: Array=sections[j]
		var b: Array=sections[j+1]
		for i in 8:
			# A genuine side airlock opening, matching the interior door.
			if not glazed and i==2 and a[0].z>=-1.12 and b[0].z<=1.12: continue
			var face_mat:=mat
			if glazed and i in [2,3,4,5,6]: face_mat="window"
			if glazed and i in [3,4,5] and a[0].z>=-6.8: face_mat="hull"
			quad([a[i],a[(i+1)%8],b[(i+1)%8],b[i]],face_mat)

func cap(points: Array, mat: String, reverse: bool=false) -> void:
	var st:=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in range(1,points.size()-1):
		for j in ([0,i,i+1] if reverse else [0,i+1,i]):
			st.set_normal(Vector3.FORWARD if reverse else Vector3.BACK)
			st.add_vertex(points[j])
	var m:=MeshInstance3D.new()
	m.mesh=st.commit()
	var mat_copy: StandardMaterial3D=materials[mat].duplicate()
	mat_copy.cull_mode=BaseMaterial3D.CULL_DISABLED
	m.material_override=mat_copy
	add_child(m)

func space_atmosphere() -> void:
	for child in get_children():
		if child is WorldEnvironment:
			var shader:=Shader.new()
			shader.code="""shader_type sky;
float hash(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453);}
float noise(vec3 p){vec3 i=floor(p);vec3 f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(mix(hash(i),hash(i+vec3(1,0,0)),f.x),mix(hash(i+vec3(0,1,0)),hash(i+vec3(1,1,0)),f.x),f.y),mix(mix(hash(i+vec3(0,0,1)),hash(i+vec3(1,0,1)),f.x),mix(hash(i+vec3(0,1,1)),hash(i+vec3(1,1,1)),f.x),f.y),f.z);}
void sky(){vec3 d=EYEDIR;float n=noise(d*4.0)*0.55+noise(d*9.0)*0.25+noise(d*21.0)*0.12+noise(d*45.0)*0.08;float band=pow(max(0.0,1.0-abs(d.y+d.x*0.38-0.15)),10.0);COLOR=vec3(0.001,0.002,0.004)+vec3(0.008,0.012,0.016)*band*pow(n,2.0);}
"""
			var mat:=ShaderMaterial.new()
			mat.shader=shader
			var sky_env:=Sky.new()
			sky_env.sky_material=mat
			child.environment.sky=sky_env
			child.environment.background_mode=Environment.BG_SKY
			child.environment.ambient_light_energy=.32
	var rim:=DirectionalLight3D.new()
	rim.light_color=Color("9bb5cc")
	rim.light_energy=1.2
	rim.light_cull_mask=2
	rim.rotation_degrees=Vector3(-30,130,0)
	add_child(rim)

func structure() -> void:
	floor_tiles(-2.3,2.3,-8.8,-4.3,0,"rubber")
	floor_tiles(-3.25,3.25,-4.3,9.7,0,"rubber")
	# Interior side skins, panel recesses, structural ribs and conduits.
	for side in [-1.0,1.0]:
		for z in [-3.2,-1.6,0.0,1.6,3.2,4.8,6.4,8.0,9.2]:
			if side>0 and absf(z)<1.7: continue
			box(Vector3(side*3.3,1.3,z),Vector3(.18,2.6,1.57),"navy")
			cabin.wall_panel(side,z)
			box(Vector3(side*3.12,.35,z),Vector3(.07,.45,1.4),"seal",false)
			# Frame ribs and the bay light lie on the liner's sloping shoulder instead of
			# hanging off free struts; rib ends bury in the wall top and the ceiling slab.
			shoulder_strip(side,z-.72,.18,.03,.018,.12,"trim")
			# The short last bay (1.2 m pitch) starts after the previous strip and stops ahead of
			# the aft bulkhead (z 9.7): no coplanar overlap and no light piercing the bulkhead.
			var light_start: float=z-.725 if z<9 else 8.745
			var light_end: float=minf(z+.725,9.69)
			shoulder_strip(side,(light_start+light_end)*.5,.16,.012,.012,light_end-light_start,"warm_light" if z<2 else "cyan",.07)
			for y in [.65,2.15]:
				for dz in [-.55,.55]:
					var bolt:=cylinder(Vector3(side*3.11,y,z+dz),.025,.025,"trim")
					bolt.rotation.z=PI/2
		# The service conduit runs tight under the wall head rather than floating mid-air.
		beam(Vector3(side*3.17,2.52,-4),Vector3(side*3.17,2.52,9.4),.07,"ochre")
		box(Vector3(side*.68,.035,2),Vector3(.025,.015,14.7),"amber",false)
	for z in [-3.5,-.5,2.5,5.5,8.5]:
		# The forward ceiling reaches into the tapered neck; its corners must stay inside the skin.
		box(Vector3(0,2.96,z),Vector3(5.0 if z==-3.5 else 5.5,.12,2.9),"navy")
		Detail.ceiling(self,Vector3(0,2.84,z),z<2)
	for z in [-4.3,2.0,7.3]:
		if z==-4.3:
			cockpit_partition()
			continue
		# Open pressure frames leave the central 1.8 m passage uninterrupted.
		for side in [-1,1]:
			box(Vector3(side*2.2,1.35,z),Vector3(2.6,2.7,.18),"dark")
			box(Vector3(side*.95,1.25,z),Vector3(.12,2.5,.25),"trim",false)
			box(Vector3(side*.85,1.4,z),Vector3(.035,1.7,.03),"cyan",false)
		box(Vector3(0,2.65,z),Vector3(1.85,.3,.25),"trim")
		box(Vector3(0,.03,z),Vector3(1.8,.04,.35),"dark",false)
	var flight_door: Node3D=door(Vector3(0,0,-4.3),0,"01 / FLIGHT")
	flight_door.name="FlightPressureDoor"
	for leaf in flight_door.panels:
		for m in leaf.get_children():
			if not m is MeshInstance3D:continue
			m.set_meta("cockpit_door",true)
			if m.get_child_count()>0:
				m.mesh=Art.soft_box(Vector3(.9,2.46,.16),"cabin_slate");m.position.y=1.24
				m.material_override=materials.cabin_slate
				for shape in m.find_children("*","CollisionShape3D",true,false):shape.shape.size=Vector3(.9,2.46,.16)
			elif m.position.y>1:m.material_override=materials.cabin_panel
	labels.back().position=Vector3(0,2.66,-4.035);labels.back().pixel_size=.0025
	door(Vector3(3.35,0,0),PI/2,"BOARDING")
	boarding_seal()
	labels.back().text="01 / AIRLOCK"
	labels.back().position=Vector3(4.018,2.515,0)
	labels.back().rotation.y=PI/2+atan(.5/2.24)
	labels.back().pixel_size=.0032
	labels.back().layers=2
	# The only side opening is the 2.2 m airlock, including between panel modules.
	for z in [-1.78,1.78]:
		box(Vector3(3.3,1.3,z),Vector3(.18,2.6,1.32),"navy")
		box(Vector3(3.18,1.4,z),Vector3(.07,1.9,1.15),"white",false)
	# Keep the inner header below the sloping shoulder instead of protruding through its paint.
	box(Vector3(3.20,2.8,0),Vector3(.25,.25,2.2),"trim")
	# Seat the rounded aft bulkhead below the deck top; its old y=0 edge left a low slit.
	# Top, side and forward faces retain their positions; collision follows the same solid.
	box(Vector3(0,1.38,9.8),Vector3(6.6,2.84,.2),"navy")
	box(Vector3(0,.5,-9),Vector3(4.5,1,.25),"navy")
	# The final sloping canopy and shell now provide their own hollow collision skin.
	# Legacy rectangular safety guards protruded beyond the visible glass and roof.

func shoulder_strip(side: float, z: float, rise: float, thickness: float, offset: float, length: float, mat: String, span: float=0.0) -> MeshInstance3D:
	# Pressure liner shoulder: (3.32, 2.60) -> (2.72, 2.98). rise is the strip centre above 2.60;
	# span 0 runs the full slope from the wall head (y 2.58) into the ceiling slab (y 2.96).
	var low:=Vector2(3.32,2.60);var high:=Vector2(2.72,2.98)
	var along:Vector2=(high-low).normalized();var inward:=Vector2(-along.y,along.x)
	if inward.y>0:inward=-inward
	var at_y:=func(y: float) -> Vector2: return low+along*((y-low.y)/along.y)
	var centre: Vector2;var size_along: float
	if span<=0:
		var a: Vector2=at_y.call(2.58);var b: Vector2=at_y.call(2.96)
		centre=(a+b)*.5;size_along=a.distance_to(b)
	else:
		centre=at_y.call(2.60+rise);size_along=span
	centre+=inward*offset
	var strip:=box(Vector3(side*centre.x,centre.y,z),Vector3(size_along,thickness,length),mat,false)
	strip.rotation.z=atan2(along.y,along.x*side)
	return strip

func cockpit_partition() -> void:
	# Two skins enclose a real pocket. The leaf and its raised front trim remain inside it.
	var root:=Node3D.new();root.name="CockpitDoorPockets";add_child(root)
	for side in [-1,1]:
		for z in [-4.48,-4.10]:
			box(Vector3(side*1.46,1.25,z),Vector3(1.08,2.5,.07),"cabin_slate",true,root)
			box(Vector3(side*.94,1.25,z+(-.045 if z< -4.3 else .045)),Vector3(.08,2.5,.10),"cabin_edge",true,root)
		box(Vector3(side*2.60,1.35,-4.30),Vector3(1.2,2.7,.45),"cabin_slate",true,root)
		box(Vector3(side*1.98,1.25,-4.30),Vector3(.08,2.5,.40),"cabin_edge",true,root)
		box(Vector3(side*1.46,-.075,-4.30),Vector3(1.08,.15,.45),"cabin_seal",true,root)
		box(Vector3(side*.94,1.35,-4.00),Vector3(.022,1.5,.012),"cyan",false,root)
	box(Vector3(0,2.65,-4.30),Vector3(6.3,.30,.45),"cabin_slate",true,root)
	box(Vector3(0,-.025,-4.30),Vector3(1.8,.05,.45),"cabin_seal",false,root)
	for m in root.find_children("*","MeshInstance3D",true,false):m.set_meta("cockpit_door",true)

func cockpit() -> void:
	cabin.cockpit()

func boarding_seal() -> void:
	# The hull opening is 2.22m, the moving leaves 1.80m. Continuous jambs bridge that gap.
	var d: Node3D=doors[1]
	d.name="BoardingPressureDoor"
	# Join the deck edge to the return liner below the moving leaves. The top stays below deck finish.
	var sill:=box(Vector3(3.36,-.08,0),Vector3(.28,.16,2.28),"cabin_edge")
	sill.name="BoardingThreshold";sill.layers=3
	for side in [-1,1]:
		var jamb:=box(Vector3(3.35,1.36,side*1.015),Vector3(.28,2.76,.25),"cabin_edge")
		jamb.name="BoardingJamb"+str(side);jamb.layers=3
		box(Vector3(3.49,1.36,side*.916),Vector3(.025,2.72,.035),"seal",false).layers=3
	# Return liners close the depth between the sloped outer shell and the inner pressure frame.
	var inner: Array=[Vector3(3.35,-.12,-1.12),Vector3(3.35,-.12,1.12),Vector3(3.35,2.76,1.12),Vector3(3.35,2.76,-1.12)]
	var outer: Array=[Vector3(3.67,-.17,-1.12),Vector3(4.17,-.24,1.12),Vector3(4.17,2.57,1.12),Vector3(3.67,2.62,-1.12)]
	for i in 4:
		var liner:=quad([inner[i],inner[(i+1)%4],outer[(i+1)%4],outer[i]],"cabin_slate")
		liner.name="BoardingReturn"+str(i);liner.layers=3
	# A moving overlap seal closes the centre meeting line without obstructing an open doorway.
	var overlap: MeshInstance3D=box(Vector3(.45,1.37,-.095),Vector3(.055,2.72,.035),"seal",false,d.panels[0])
	overlap.layers=3;overlap.set_meta("airlock_overlap",true)
	for leaf in d.panels:
		for m in leaf.find_children("*","MeshInstance3D",true,false): m.layers=3
	preload("res://src/airlock_art.gd").fit(self)

func living() -> void:
	cabin.living()

func freight() -> void:
	workbay.freight()

func service() -> void:
	workbay.service()

func hull() -> void:
	var before:=get_children()
	Detail.body(self)
	# Exterior fill light does not wash out the warm interior or equipment shadows.
	for child in get_children():
		if not child in before: exterior_layers(child)

func exterior_layers(node: Node) -> void:
	if node is MeshInstance3D: node.layers=2
	for child in node.get_children(): exterior_layers(child)

func dock() -> void:
	dock_root=preload("res://src/hangar_services.gd").boarding(self)
	var boarding=preload("res://src/ship_boarding.gd").new()
	boarding.name="ShipBoarding";add_child(boarding);boarding.setup(self)

func region(pos: Vector3) -> String:
	if absf(pos.x)>3.65 or pos.y<-.45 or pos.z>10.5 or pos.z< -10.5: return "机库"
	if pos.z< -4.3: return "驾驶舱"
	if pos.z<2: return "生活区 / 气闸"
	if pos.z<7.3: return "货舱 / 冷藏区"
	return "尾部维修区"

