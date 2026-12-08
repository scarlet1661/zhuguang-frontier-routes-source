extends Node3D

const DoorScript = preload("res://src/door.gd")
const Art = preload("res://src/interior_art.gd")
const Finishes = preload("res://src/ship_finish.gd")
const Typography = preload("res://src/typography.gd")
var materials: Dictionary = {}
var doors: Array = []
var room_lights: Array[Light3D] = []
var labels: Array[Label3D] = []
var font: Font
var reactor: Node3D
var emergency := false
var cargo_crates: Array[Node3D] = []
var dock_root: Node3D

func _ready() -> void:
	font = Typography.ui(true)
	palette()
	space()
	dock()
	bridge()
	vestibule()
	habitation()
	mess()
	cargo()
	engineering()
	exterior()
	detail_pass()
	Art.finish(self)

func material(key: String, color: String, metallic: float = 0.0, roughness: float = 0.7, emission: float = 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(color)
	m.metallic = metallic
	m.roughness = roughness
	if emission > 0:
		m.emission_enabled = true
		m.emission = Color(color)
		m.emission_energy_multiplier = emission
	materials[key] = m
	return m

func palette() -> void:
	material("wall", "676d73", 0.45, 0.48)
	material("white", "b6b7ae", 0.3, 0.39)
	material("dark", "20262c", 0.5, 0.45)
	material("floor", "42474b", 0.45, 0.76)
	material("trim", "7b858e", 0.8, 0.3)
	material("navy", "313e49", 0.55, 0.46)
	material("cloth", "626b6c", 0.0, 0.97)
	material("warm", "74654f", 0.4, 0.42)
	material("amber", "e7a04c", 0.3, 0.4, 0.3)
	material("cyan", "94c5d1", 0.1, 0.3, 0.75)
	material("light", "fff0d7", 0.0, 0.4, 1.4)
	material("screen", "103849", 0.2, 0.35, 0.6)
	material("green", "28766b", 0.0, 0.9)
	material("red", "ff7559", 0.1, 0.4, 1.0)
	material("glass", "1e4b61", 0.15, 0.12)
	materials.glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	materials.glass.albedo_color.a = 0.12
	materials.glass.cull_mode = BaseMaterial3D.CULL_DISABLED
	Art.surface_materials(self)

func box(pos: Vector3, size: Vector3, mat: String, solid: bool = true, parent: Node3D = null) -> MeshInstance3D:
	var mesh := MeshInstance3D.new()
	mesh.mesh = Art.soft_box(size, mat)
	mesh.material_override = materials[mat]
	(parent if parent else self).add_child(mesh)
	mesh.position = pos
	finish_mesh(mesh)
	if solid:
		var body := StaticBody3D.new()
		var c := CollisionShape3D.new()
		var b := BoxShape3D.new()
		b.size = size
		c.shape = b
		body.add_child(c)
		mesh.add_child(body)
	return mesh

func cylinder(pos: Vector3, radius: float, height: float, mat: String, parent: Node3D = null) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	var c := CylinderMesh.new()
	c.top_radius = radius
	c.bottom_radius = radius
	c.height = height
	c.radial_segments = 20
	m.mesh = c
	m.material_override = materials[mat]
	(parent if parent else self).add_child(m)
	m.position = pos
	finish_mesh(m)
	return m

func finish_mesh(mesh: MeshInstance3D) -> void:
	Finishes.configure(mesh)

func beam(a: Vector3, b: Vector3, width: float, mat: String, solid: bool = false) -> MeshInstance3D:
	var m := box((a + b) * 0.5, Vector3(width, width, a.distance_to(b)), mat, solid)
	m.look_at(b, Vector3.UP if absf((b-a).normalized().y) < 0.99 else Vector3.FORWARD)
	return m

func sign_text(text: String, pos: Vector3, size: int = 42, color: Color = Color("c9e6ec"), yaw: float = 0.0) -> Label3D:
	var l := Label3D.new()
	l.text = text
	l.font = font
	l.font_size = size
	l.pixel_size = 0.007
	l.modulate = color
	l.outline_size = 0
	l.no_depth_test = false
	l.double_sided = false
	l.position = pos
	l.rotation.y = yaw
	l.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	add_child(l)
	labels.append(l)
	return l

func point_light(pos: Vector3, color: Color, energy: float = 1.0, reach: float = 8.0) -> void:
	var l := OmniLight3D.new()
	l.position = pos
	l.light_color = color
	l.light_energy = energy
	l.omni_range = reach
	l.omni_attenuation = 1.2
	add_child(l)
	room_lights.append(l)

func floor_tiles(x1: float, x2: float, z1: float, z2: float, y: float = 0.0, mat: String = "floor") -> void:
	box(Vector3((x1+x2)/2, y-0.18, (z1+z2)/2), Vector3(x2-x1, 0.34, z2-z1), "dark")
	var z := z1
	while z < z2-0.05:
		var x := x1
		while x < x2-0.05:
			var w := minf(2.0, x2-x)
			var d := minf(2.5, z2-z)
			box(Vector3(x+w/2, y+0.004, z+d/2), Vector3(w-0.045, 0.025, d-0.045), mat, false)
			x += 2.0
		z += 2.5

func ceiling(x1: float, x2: float, z1: float, z2: float, y: float = 3.7) -> void:
	box(Vector3((x1+x2)/2, y+0.12, (z1+z2)/2), Vector3(x2-x1, 0.24, z2-z1), "dark")
	var z := z1+1.0
	while z < z2:
		box(Vector3((x1+x2)/2, y-0.02, z), Vector3(x2-x1-0.2, 0.16, 0.22), "trim", false)
		for x in [lerpf(x1,x2,0.25), lerpf(x1,x2,0.75)]:
			box(Vector3(x, y-0.13, z+0.6), Vector3(0.15, 0.09, 1.0), "light", false)
		z += 3.0

func side_wall(x: float, z1: float, z2: float, h: float = 3.7, base: float = 0.0, windows: bool = false) -> void:
	var z := z1
	var inward := -1.0 if x > 0 else 1.0
	while z < z2-0.1:
		var d := minf(3.0,z2-z)
		if windows and d > 2:
			box(Vector3(x,base+0.5,z+d/2),Vector3(0.32,1.0,d),"navy")
			box(Vector3(x,base+h-0.35,z+d/2),Vector3(0.32,0.7,d),"wall")
			box(Vector3(x,base+(h+0.3)/2,z+d/2),Vector3(0.06,h-1.7,d-0.14),"glass")
		else:
			box(Vector3(x,base+h/2,z+d/2),Vector3(0.3,h,d),"wall")
			box(Vector3(x+inward*0.17,base+0.55,z+d/2),Vector3(0.08,0.95,d-0.12),"navy",false)
			box(Vector3(x+inward*0.17,base+h-0.7,z+d/2),Vector3(0.09,0.65,d-0.12),"white",false)
		box(Vector3(x+inward*0.05,base+h/2,z),Vector3(0.42,h,0.13),"trim",false)
		box(Vector3(x+inward*0.23,base+0.14,z+d/2),Vector3(0.07,0.045,d-0.14),"cyan",false)
		var bevel := box(Vector3(x+inward*0.36,base+h-0.26,z+d/2),Vector3(0.65,0.11,d-0.1),"trim",false)
		bevel.rotation.z = inward*PI/4
		z += 3

func bulkhead(z: float, width: float, opening_width: float = 2.3, h: float = 3.7, center: float = 0.0) -> void:
	var left := center-opening_width/2
	var right := center+opening_width/2
	box(Vector3((-width/2+left)/2,h/2,z),Vector3(left+width/2,h,0.3),"wall")
	box(Vector3((width/2+right)/2,h/2,z),Vector3(width/2-right,h,0.3),"wall")
	box(Vector3(center,3.25,z),Vector3(opening_width,0.9,0.3),"dark")
	for x in [left,right]:
		box(Vector3(x,1.4,z),Vector3(0.16,2.8,0.42),"trim",false)
		box(Vector3(x,1.4,z+0.23),Vector3(0.035,2.25,0.035),"cyan",false)
	for side in [-1.0,1.0]:
		var start_x := right+0.5 if side>0 else -width/2+0.5
		var end_x := width/2-0.4 if side>0 else left-0.4
		var x := start_x
		while x < end_x:
			var pane_w := minf(1.65,end_x-x)
			for front in [-1.0,1.0]:
				box(Vector3(x+pane_w/2,1.55,z+front*0.17),Vector3(pane_w-0.08,2.45,0.06),"white",false)
				box(Vector3(x+pane_w/2,0.37,z+front*0.22),Vector3(pane_w-0.15,0.24,0.055),"navy",false)
			x += 1.65

func door(pos: Vector3, yaw: float, title: String) -> Node3D:
	var d := Node3D.new()
	d.set_script(DoorScript)
	add_child(d)
	d.position = pos
	d.rotation.y = yaw
	for i in 2:
		var panel := Node3D.new()
		d.add_child(panel)
		d.panels.append(panel)
		box(Vector3(0,1.37,0),Vector3(0.9,2.74,0.16),"navy",true,panel)
		box(Vector3(0,1.55,0.09),Vector3(0.72,1.35,0.03),"wall",false,panel)
		box(Vector3(0,0.75,0.11),Vector3(0.55,0.06,0.035),"cyan",false,panel)
	doors.append(d)
	sign_text(title,pos+Vector3(0,3.15,0.26),29,Color("a8dce6"),yaw)
	return d

func rail(a: Vector3, b: Vector3) -> void:
	beam(a+Vector3(0,1.05,0),b+Vector3(0,1.05,0),0.065,"trim")
	beam(a+Vector3(0,0.57,0),b+Vector3(0,0.57,0),0.045,"trim")
	var steps := maxi(1,int(a.distance_to(b)/1.6))
	for i in steps+1:
		beam(a.lerp(b,float(i)/steps),a.lerp(b,float(i)/steps)+Vector3(0,1.07,0),0.07,"trim")
	var size := (b-a).abs()+Vector3(0.08,1.1,0.08)
	var barrier := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var boxshape := BoxShape3D.new()
	boxshape.size = size
	shape.shape = boxshape
	barrier.add_child(shape)
	add_child(barrier)
	barrier.position = (a+b)/2+Vector3(0,0.55,0)

func console(pos: Vector3, yaw: float = 0, caption: String = "NAV / 01") -> void:
	Art.flight_console(self,pos,yaw,caption)

func chair(pos: Vector3, yaw: float = 0) -> void:
	var root := Node3D.new()
	add_child(root)
	root.position = pos
	root.rotation.y = yaw
	cylinder(Vector3(0,0.22,0),0.31,0.44,"trim",root)
	box(Vector3(0,0.52,0),Vector3(0.72,0.18,0.72),"cloth",true,root)
	box(Vector3(0,1.03,0.31),Vector3(0.73,0.92,0.19),"navy",true,root)
	box(Vector3(0,1.62,0.31),Vector3(0.5,0.32,0.22),"cloth",true,root)
	for x in [-0.46,0.46]:
		box(Vector3(x,0.82,0.03),Vector3(0.12,0.12,0.66),"dark",true,root)

func space() -> void:
	var environment := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("050b19")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("b2bdc9")
	env.ambient_light_energy = 0.32
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.ssao_enabled = RenderingServer.get_current_rendering_method()=="forward_plus"
	env.ssao_radius = 1.2
	env.ssao_intensity = 1.8
	env.ssil_enabled = RenderingServer.get_current_rendering_method()=="forward_plus"
	env.ssil_intensity = 0.55
	env.glow_enabled = true
	env.glow_intensity = 0.22
	env.glow_bloom = 0.015
	environment.environment = env
	add_child(environment)
	var sun := DirectionalLight3D.new()
	sun.light_color = Color("c3ddff")
	sun.light_energy = 1.1
	sun.rotation_degrees = Vector3(-35,-25,0)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 90
	# Avoid shadow-frustum pancaking artifacts on the hangar's long roof faces.
	sun.directional_shadow_pancake_size = 0
	add_child(sun)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	var star := SphereMesh.new()
	star.radius = 0.28
	star.height = 0.56
	star.radial_segments = 6
	star.rings = 3
	mm.mesh = star
	mm.instance_count = 650
	var rng := RandomNumberGenerator.new()
	rng.seed = 140107
	for i in 650:
		var dir := Vector3(rng.randf_range(-1,1),rng.randf_range(-1,1),rng.randf_range(-1,1)).normalized()
		var s := rng.randf_range(0.35,1.8)
		mm.set_instance_transform(i,Transform3D(Basis.IDENTITY.scaled(Vector3.ONE*s),dir*rng.randf_range(450,800)))
	var stars := MultiMeshInstance3D.new()
	stars.name="SkyStars"
	stars.multimesh = mm
	stars.material_override = materials.light
	stars.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(stars)
	var planet := MeshInstance3D.new()
	planet.name="OrbitPlanet"
	var sphere := SphereMesh.new()
	sphere.radius = 2200
	sphere.height = 4400
	sphere.radial_segments = 96
	sphere.rings = 64
	planet.mesh = sphere
	planet.position = Vector3(-4000,1200,-5000)
	var shader := Shader.new()
	shader.code = "shader_type spatial; varying vec3 surface; void vertex(){surface=VERTEX/2200.0;} void fragment(){vec3 p=surface; float n=sin(p.x*8.0+sin(p.y*5.0)*3.0)*cos(p.z*7.0+sin(p.x*4.0)*2.0); float cloud=pow(max(0.0,sin(p.y*13.0+p.x*3.0+sin(p.z*6.0)*2.0)),8.0); ALBEDO=mix(vec3(0.025,0.09,0.18),vec3(0.08,0.23,0.16),smoothstep(0.05,0.5,n)); ALBEDO=mix(ALBEDO,vec3(0.6,0.73,0.82),cloud*0.75); ROUGHNESS=0.9; EMISSION=ALBEDO*0.08;}"
	var sm := ShaderMaterial.new()
	sm.shader = shader
	planet.material_override = sm
	add_child(planet)

func dock() -> void:
	var before:=get_children()
	floor_tiles(13,33,-27,-7,0,"trim")
	floor_tiles(6,15,-19.5,-16.5)
	rail(Vector3(7,0,-19.5),Vector3(13,0,-19.5))
	rail(Vector3(7,0,-16.5),Vector3(13,0,-16.5))
	for z in [-27.0,-7.0]:
		rail(Vector3(13,0,z),Vector3(33,0,z))
	rail(Vector3(33,0,-27),Vector3(33,0,-7))
	rail(Vector3(13,0,-27),Vector3(13,0,-19.5))
	rail(Vector3(13,0,-16.5),Vector3(13,0,-7))
	for x in [15,21,27,32]:
		box(Vector3(x,0.03,-25.5),Vector3(0.12,0.04,2),"amber",false)
		box(Vector3(x,0.03,-8.5),Vector3(0.12,0.04,2),"amber",false)
	box(Vector3(29,1.6,-14),Vector3(0.3,3.2,4),"dark")
	sign_text("逐 光 / WAYFARER\nW–01    多用途巡航舰\n\n←  登舰通道 / BOARDING",Vector3(28.82,1.9,-14),38,Color("9cdae6"),-PI/2)
	for z in [-25.0,-9.0]:
		box(Vector3(31,2.4,z),Vector3(0.15,4.8,0.15),"trim")
		box(Vector3(30.5,4.8,z),Vector3(1.3,0.12,0.3),"light",false)
		point_light(Vector3(29,4,z),Color("b2d9ff"),2.0,14)
	dock_root=Node3D.new()
	dock_root.name="BoardingDock"
	add_child(dock_root)
	for child in get_children():
		if child!=dock_root and not child in before: child.reparent(dock_root)

func bridge() -> void:
	floor_tiles(-6,6,-32,-22)
	ceiling(-6,6,-32,-22,3.7)
	side_wall(-6,-32,-22,3.7,0,true)
	side_wall(6,-32,-22,3.7,0,true)
	box(Vector3(0,0.6,-32),Vector3(12,1.2,0.3),"navy")
	box(Vector3(0,2.3,-32),Vector3(12,2.2,0.06),"glass")
	box(Vector3(0,3.5,-32),Vector3(12,0.4,0.4),"trim")
	for x in [-5.8,0,5.8]:
		box(Vector3(x,2.25,-31.9),Vector3(0.14,2.5,0.22),"trim")
	for x in [-2.2,2.2]:
		console(Vector3(x,0,-29.7),0,"FLIGHT / 01" if x<0 else "NAVIGATION")
		chair(Vector3(x,0,-28.4))
		console(Vector3(x*1.7,0,-25.8),0,"TACTICAL" if x<0 else "SYSTEMS")
		chair(Vector3(x*1.7,0,-24.5))
	box(Vector3(0,0.04,-27.4),Vector3(1.4,0.03,7.5),"navy",false)
	for x in [-0.75,0.75]:
		box(Vector3(x,0.06,-27.4),Vector3(0.035,0.02,7.5),"cyan",false)
	sign_text("01 / FLIGHT DECK",Vector3(0,3.1,-31.65),40)
	bulkhead(-22,12,2.0)
	door(Vector3(0,0,-22),0,"舰 桥  /  BRIDGE")
	point_light(Vector3(0,3.2,-27),Color("8bc8ee"),1.6,10)
	point_light(Vector3(0,3.1,-23),Color("b9d8e8"),0.8,7)

func vestibule() -> void:
	floor_tiles(-6,6,-22,-14)
	ceiling(-6,6,-22,-14)
	side_wall(-6,-22,-14)
	side_wall(6,-22,-19.1)
	side_wall(6,-16.9,-14)
	box(Vector3(6,3.25,-18),Vector3(0.3,0.9,2.2),"dark")
	door(Vector3(6,0,-18),PI/2,"登 舰  /  AIRLOCK")
	for z in [-20.5,-19,-17.5,-16]:
		box(Vector3(-5.48,1.3,z),Vector3(0.7,2.6,1.2),"navy")
		box(Vector3(-5.1,1.45,z),Vector3(0.08,1.7,0.9),"dark",false)
		box(Vector3(-5.03,2.35,z),Vector3(0.04,0.08,0.8),"cyan",false)
		var suit := cylinder(Vector3(-5.0,1.6,z),0.23,0.65,"cloth")
		suit.rotation.z = PI/2
		box(Vector3(-5.0,1.05,z),Vector3(0.4,0.55,0.52),"white",false)
	sign_text("02 / EQUIPMENT",Vector3(-5.8,3,-18),32,Color("c0dfe6"),PI/2)
	sign_text("舰桥  ←      船员区 / 休闲区  →",Vector3(0,2.7,-14.2),32,Color("83c9d5"),PI)
	point_light(Vector3(1,3.2,-18),Color("b1d6e7"),1.3,9)

func habitation() -> void:
	floor_tiles(-10,10,-14,-5)
	ceiling(-10,10,-14,-5)
	side_wall(-10,-14,-5)
	side_wall(10,-14,-5,3.7,0,true)
	bulkhead(-14,20,3.3)
	# Port-side sleeping cabin, starboard utility passage. The main passage stays open.
	side_wall(-2.3,-14,-11.5)
	side_wall(-2.3,-9.2,-5)
	var bunk_wall := box(Vector3(-6.1,1.85,-5),Vector3(7.8,3.7,0.25),"wall")
	bunk_wall.name = "CrewCabinBack"
	for z in [-12.4,-7.0]:
		for y in [0.45,1.85]:
			box(Vector3(-7.5,y,z),Vector3(3.0,0.17,1.15),"trim")
			box(Vector3(-7.5,y+0.16,z),Vector3(2.8,0.19,1.02),"cloth")
			box(Vector3(-8.45,y+0.29,z),Vector3(0.65,0.12,0.8),"white",false)
			box(Vector3(-7.5,y+1.03,z-0.54),Vector3(2.7,0.035,0.05),"light",false)
		for x in [-9.0,-6.0]:
			box(Vector3(x,1.7,z),Vector3(0.09,3.0,1.2),"navy")
	for i in 4:
		box(Vector3(-8.8+i*1.5,1.2,-5.5),Vector3(1.2,2.4,0.65),"white")
		box(Vector3(-8.8+i*1.5,1.2,-5.86),Vector3(0.07,0.3,0.05),"amber",false)
	sign_text("03 / CREW QUARTERS",Vector3(-6.1,3.05,-5.15),32,Color("b9d9dc"),PI)
	sign_text("CREW  /  01—04",Vector3(-2.12,2.95,-10.35),27,Color("a9d5e0"),PI/2)
	# Washroom and emergency stores on the starboard side, two wide openings.
	side_wall(4,-14,-11.7)
	side_wall(4,-9.3,-5)
	box(Vector3(7,1.85,-5),Vector3(6,3.7,0.25),"wall")
	box(Vector3(8.8,0.8,-12.3),Vector3(1.5,1.6,0.65),"white")
	box(Vector3(8.8,1.64,-12.3),Vector3(1.1,0.07,0.5),"dark",false)
	box(Vector3(8.8,2.3,-12.65),Vector3(1.4,1.1,0.04),"glass",false)
	box(Vector3(8.6,1.4,-7.1),Vector3(1.9,2.8,1.6),"glass")
	sign_text("HYGIENE\n生活保障",Vector3(5,2.7,-5.2),28,Color("b5d8e2"),PI)
	point_light(Vector3(-6,3.1,-10),Color("ffdbb2"),1.2,7)
	point_light(Vector3(1,3.1,-9),Color("bfdbe6"),1.1,9)
	point_light(Vector3(7,3.1,-10),Color("c9e1e9"),1.0,7)
	for z in [-12,-9,-6]:
		box(Vector3(0,0.04,z),Vector3(0.07,0.03,1.5),"amber",false)

func mess() -> void:
	Art.commons(self)

func cargo() -> void:
	# Elevated observation gallery surrounds a lower cargo deck. A sloping service ramp connects them.
	floor_tiles(-10,10,7,10)
	floor_tiles(-10,10,20,23)
	floor_tiles(7,10,10,20)
	floor_tiles(-10,10,10,20,-3)
	ceiling(-10,10,7,23,5.2)
	box(Vector3(0,4.7,7),Vector3(20,1.0,0.3),"dark")
	side_wall(-10,7,23,8.2,-3)
	side_wall(10,7,23,8.2,-3)
	box(Vector3(0,-1.6,10),Vector3(14,3,0.25),"navy")
	box(Vector3(0,-1.6,20),Vector3(20,3,0.25),"navy")
	rail(Vector3(-7,0,10),Vector3(7,0,10))
	rail(Vector3(7,0,10),Vector3(7,0,20))
	rail(Vector3(-10,0,20),Vector3(7,0,20))
	var ramp := box(Vector3(-8.5,-1.6,14.5),Vector3(2.9,0.22,sqrt(90.0)),"floor")
	ramp.rotation.x = atan(3.0/9.0)
	# Rails follow the grade and do not obstruct the ends.
	rail(Vector3(-7.05,0,10),Vector3(-7.05,-3,19))
	for i in 16:
		var z := 10.25+i*0.54
		box(Vector3(-8.5,-(z-10)/3+0.02,z),Vector3(2.7,0.025,0.09),"amber",false)
	for pos in [Vector3(-3,-3,13),Vector3(3,-3,13.5),Vector3(3,-3,17.2),Vector3(-2.7,-3,17.6)]:
		crate(pos)
	for x in [-6.0,0.0,6.0]:
		box(Vector3(x,-2.97,15),Vector3(0.06,0.03,9.3),"amber",false)
	for z in [10.5,15.0,19.5]:
		box(Vector3(0,-2.96,z),Vector3(13,0.03,0.06),"amber",false)
	for z in [9.0,15.0,21.0]:
		point_light(Vector3(0,4.6,z),Color("a3d1e9"),2.3,13)
		for x in [-9.4,9.4]:
			box(Vector3(x,1.0,z),Vector3(0.18,7.4,0.3),"trim",false)
			box(Vector3(x,3.5,z+0.18),Vector3(0.15,1.8,0.05),"light",false)
	sign_text("05 / CARGO",Vector3(0,3.5,22.8),64,Color("e0bd78"),PI)
	sign_text("24U  /  FREIGHT DECK\n↓  货舱坡道",Vector3(-9.8,1.9,8.5),29,Color("e0bd78"),PI/2)
	bulkhead(23,20,3.0,5.2)

func crate(pos: Vector3) -> void:
	var first := get_child_count()
	box(pos+Vector3(0,0.85,0),Vector3(2.4,1.7,2.0),"navy")
	for x in [-1.14,1.14]:
		for z in [-0.94,0.94]:
			box(pos+Vector3(x,0.85,z),Vector3(0.15,1.82,0.15),"trim",false)
	for y in [0.09,1.62]:
		box(pos+Vector3(0,y,0),Vector3(2.49,0.12,2.09),"trim",false)
	box(pos+Vector3(0,1.05,-1.025),Vector3(0.9,0.38,0.035),"amber",false)
	sign_text("WF  /  07",pos+Vector3(0,1.05,-1.05),23,Color("152533"),PI)
	var parts := get_children().slice(first)
	var group := Node3D.new()
	group.name = "CargoBatch"+str(cargo_crates.size()+1)
	add_child(group)
	for part in parts: part.reparent(group,true)
	cargo_crates.append(group)

func engineering() -> void:
	floor_tiles(-10,10,23,31)
	ceiling(-10,10,23,31,4.2)
	side_wall(-10,23,31,4.2,0,true)
	side_wall(10,23,31,4.2,0,true)
	for x in [-7.8,7.8]:
		for z in [25,28.5]:
			box(Vector3(x,1.2,z),Vector3(1.7,2.4,2.1),"dark")
			for i in 7:
				box(Vector3(x,0.5+i*0.25,z-1.07),Vector3(1.4,0.07,0.04),"trim",false)
			box(Vector3(x,2.1,z-1.1),Vector3(0.8,0.1,0.06),"cyan",false)
		console(Vector3(x*0.63,0,25),0,"POWER / ONLINE")
	# A small reactor behind protective glass, with a clear central passage.
	reactor = Node3D.new()
	add_child(reactor)
	reactor.position = Vector3(-3,0,29)
	cylinder(Vector3(0,1.6,0),0.65,2.7,"glass",reactor)
	cylinder(Vector3(0,1.6,0),0.43,2.9,"cyan",reactor)
	for y in [0.25,1.0,2.2,3.0]:
		cylinder(Vector3(0,y,0),0.76,0.15,"dark",reactor)
	box(Vector3(-3,1.6,27.8),Vector3(3.0,3.2,0.045),"glass")
	bulkhead(31,20,3.0,4.2)
	sign_text("06 / ENGINEERING",Vector3(0,3.5,30.8),45,Color("85dbe8"),PI)
	point_light(Vector3(0,3.5,26),Color("9bcedc"),1.6,11)
	point_light(Vector3(-3,2,29),Color("56cee2"),1.2,6)
	# Aft observation bay. A docked original utility snub is visible through the floor-side glass.
	floor_tiles(-6,6,31,38)
	ceiling(-6,6,31,38,3.7)
	side_wall(-6,31,38,3.7,0,true)
	side_wall(6,31,38,3.7,0,true)
	box(Vector3(0,0.25,38),Vector3(12,0.5,0.3),"navy")
	box(Vector3(0,2.0,38),Vector3(12,3.0,0.08),"glass")
	box(Vector3(0,3.6,38),Vector3(12,0.2,0.35),"trim")
	for x in [-5.8,0,5.8]:
		box(Vector3(x,2.3,38),Vector3(0.12,2.6,0.25),"trim")
	console(Vector3(3.5,0,36.5),PI,"SNUB / DOCKED")
	sign_text("07 / OBSERVATION",Vector3(0,3.1,37.8),35,Color("b8dfe5"),PI)
	point_light(Vector3(0,3,34),Color("afcedf"),1.3,10)
	box(Vector3(0,0.1,42),Vector3(3.2,1.5,6),"navy")
	box(Vector3(0,1.05,41),Vector3(1.5,0.65,2.4),"glass",false)
	for x in [-2.0,2.0]:
		var wing := box(Vector3(x,-0.45,43),Vector3(2.3,0.25,3.7),"wall")
		wing.rotation.y = x*0.13
		box(Vector3(x,-0.2,44.9),Vector3(0.9,0.6,0.1),"cyan",false)
	beam(Vector3(0,-0.5,37.8),Vector3(0,-0.5,40),0.35,"trim")

func exterior() -> void:
	# Exterior cladding follows the same physical compartments as the walkable interior.
	for x in [-1.0,1.0]:
		box(Vector3(x*10.55,-1.2,8),Vector3(0.65,3.0,41),"dark")
		box(Vector3(x*10.55,4.5,8),Vector3(0.65,0.65,41),"wall",false)
		box(Vector3(x*10.92,-0.1,2),Vector3(0.12,0.7,29),"wall",false)
		box(Vector3(x*11,0.3,5),Vector3(0.08,0.12,34),"amber",false)
		var nacelle := cylinder(Vector3(x*12.0,0.0,23),2.0,13,"navy")
		nacelle.rotation.x = PI/2
		var engine := cylinder(Vector3(x*12.0,0.0,29.6),1.5,0.15,"cyan")
		engine.rotation.x = PI/2
		for z in [18.0,24.0]:
			box(Vector3(x*11,0,z),Vector3(3,0.6,1.5),"trim",false)
		box(Vector3(x*6.3,2,-27),Vector3(0.3,3.6,9.8),"glass")
		var nose := box(Vector3(x*4,-0.3,-34.5),Vector3(7.0,1,6),"navy")
		nose.rotation.y = x*0.3
		box(Vector3(x*5,4.0,-25),Vector3(0.3,0.3,12),"white",false)
	sign_text("WAYFARER  /  W–01",Vector3(11.04,-0.1,-3),48,Color("d9e7ea"),PI/2)
	box(Vector3(0,-3.6,15),Vector3(21.5,0.7,18),"navy")
	var outline := PackedVector2Array([Vector2(-3,-38),Vector2(3,-38),Vector2(6.5,-31),Vector2(6.5,-22),Vector2(7,-14),Vector2(11,-10),Vector2(13,12),Vector2(15,24),Vector2(13,31),Vector2(6.3,39),Vector2(-6.3,39),Vector2(-13,31),Vector2(-15,24),Vector2(-13,12),Vector2(-11,-10),Vector2(-7,-14),Vector2(-6.5,-22),Vector2(-6.5,-31)])
	hull_plate(outline,-3.7,-0.35)

func hull_plate(outline: PackedVector2Array, bottom: float, top: float) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var triangles := Geometry2D.triangulate_polygon(outline)
	for y in [bottom]:
		for index in triangles:
			var p := outline[index]
			# The upper surface is formed by room floors, preserving the open cargo well.
			st.add_vertex(Vector3(p.x,y,p.y))
	for i in outline.size():
		var a := outline[i]
		var b := outline[(i+1)%outline.size()]
		var v := [Vector3(a.x,bottom,a.y),Vector3(b.x,bottom,b.y),Vector3(b.x*0.99,top,b.y*0.99),Vector3(a.x*0.99,top,a.y*0.99)]
		for n in [0,1,2,0,2,3]: st.add_vertex(v[n])
	st.generate_normals()
	var m := MeshInstance3D.new()
	m.mesh = st.commit()
	var mat: StandardMaterial3D = materials.navy.duplicate()
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.material_override = mat
	add_child(m)

func detail_pass() -> void:
	# Soft overhead panels, service trays and repeated ribs make the rooms read as a ship.
	for z in [-29.0,-25.0,-19.0,-10.0,0.0,4.0,26.0,34.0]:
		var width := 3.0 if z < -14 or z>31 else 5.2
		var height := 3.68 if z < -5 or z>31 else 4.18
		if z < -14: height = 3.68
		box(Vector3(0,height-0.06,z),Vector3(width,0.1,1.25),"trim",false)
		box(Vector3(0,height-0.13,z),Vector3(width-0.2,0.06,1.02),"white",false)
		for x in [-width/2+0.15,width/2-0.15]:
			box(Vector3(x,height-0.17,z),Vector3(0.05,0.04,0.9),"light",false)
	# Room-facing signage with contrasting mounting plates.
	for item in [[Vector3(-6,2.2,-4.81),"CREW\nPRIVATE QUARTERS",0.0],[Vector3(7,2.2,-4.81),"HYGIENE\nLIFE SUPPORT",0.0],[Vector3(-5,2.2,6.8),"COMMONS\n04 / PORT LOUNGE",PI],[Vector3(5,2.2,6.8),"GALLEY\n04 / STARBOARD",PI]]:
		box(item[0],Vector3(3.0,1.25,0.08),"navy",false)
		var offset := Vector3(0,0,0.06 if item[2]==0.0 else -0.06)
		sign_text(item[1],item[0]+offset,30,Color("b1d4dc"),item[2])
	# Cargo wall service panels, staggered deck numbers and exposed pipe runs.
	for side in [-1.0,1.0]:
		for z in [11.0,15.0,19.0]:
			box(Vector3(side*9.79,0.25,z),Vector3(0.08,2.8,2.3),"navy",false)
			for k in 5:
				box(Vector3(side*9.73,0.0+k*0.22,z),Vector3(0.06,0.07,1.85),"trim",false)
			box(Vector3(side*9.72,1.25,z),Vector3(0.06,0.12,1.7),"amber",false)
			beam(Vector3(side*9.6,3.0,z-1.3),Vector3(side*9.6,3.0,z+1.3),0.14,"trim")
		for z in [24.0,27.0,30.0]:
			beam(Vector3(side*9.5,3.6,z-1),Vector3(side*9.5,3.6,z+1),0.16,"trim")
	for z in [12.5,17.5]:
		point_light(Vector3(0,0.5,z),Color("b4cddd"),0.7,9)
	# Bunk ladders, individual reading controls, bedding seams.
	for z in [-12.4,-7.0]:
		for x in [-6.6,-6.1]:
			beam(Vector3(x,0.15,z+0.65),Vector3(x,2.7,z+0.65),0.035,"trim")
		for y in [0.4,0.8,1.2,1.6,2.0,2.4]:
			beam(Vector3(-6.6,y,z+0.65),Vector3(-6.1,y,z+0.65),0.04,"trim")
		for y in [0.9,2.3]:
			box(Vector3(-8.92,y,z-0.1),Vector3(0.04,0.25,0.35),"screen",false)
			box(Vector3(-7.15,y-0.14,z),Vector3(0.14,0.03,0.98),"navy",false)
	# Fabric seams and bolted pedestal detail on the bridge seats.
	for p in [Vector3(-2.2,0,-28.4),Vector3(2.2,0,-28.4),Vector3(-3.74,0,-24.5),Vector3(3.74,0,-24.5)]:
		box(p+Vector3(0,1.1,0.42),Vector3(0.55,0.65,0.035),"cloth",false)
		for x in [-0.25,0.25]:
			box(p+Vector3(x,1.1,0.445),Vector3(0.025,0.62,0.02),"white",false)
	# Docked snub details are visible from the aft windows.
	for x in [-0.64,0.64]:
		box(Vector3(x,0.95,41),Vector3(0.05,0.07,2.5),"cyan",false)
	point_light(Vector3(0,2.5,40),Color("96bdd7"),1.8,10)

func bind_player(p: CharacterBody3D) -> void:
	for d in doors:
		d.player = p

func set_emergency(value: bool) -> void:
	emergency = value
	for l in room_lights:
		if not l.has_meta("normal_color"):
			l.set_meta("normal_color",l.light_color)
		l.light_color = Color("ff995e") if value else l.get_meta("normal_color")

func region(pos: Vector3) -> String:
	if pos.x > 11 or (pos.x > 6.4 and pos.z < -14):
		return "登舰平台"
	if pos.z < -22:
		return "舰桥"
	if pos.z < -14:
		return "登舰气闸 / 装备区"
	if pos.z < -5:
		if pos.x < -2.3: return "船员寝舱"
		if pos.x > 4: return "盥洗室"
		return "船员通道"
	if pos.z < 7: return "餐厅 / 休闲区"
	if pos.z < 23: return "下层货舱" if pos.y < -1.2 else "货舱观景廊"
	if pos.z < 31: return "工程舱"
	return "尾部观察舱"


