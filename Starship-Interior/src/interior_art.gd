extends RefCounted
## Original procedural art. No third-party meshes or texture assets.

static var mesh_cache: Dictionary = {}

static func soft_box(size: Vector3, material_key: String) -> Mesh:
	var radius := minf(0.012, minf(size.x, minf(size.y, size.z)) * 0.12)
	if material_key in ["cloth", "cushion", "blanket"]:
		radius = minf(0.13, minf(size.x, minf(size.y, size.z))*0.42)
	if material_key in ["glass", "cyan", "light", "screen"] or radius < 0.008:
		var simple := BoxMesh.new()
		simple.size = size
		return simple
	var key := str(size)+"/"+str(radius)
	if mesh_cache.has(key): return mesh_cache[key]
	var half := size*0.5
	var core := half-Vector3.ONE*radius
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	# Each face has a flat centre and three segments around each rounded edge.
	for axes in [[Vector3.RIGHT,Vector3.UP,Vector3.BACK], [Vector3.LEFT,Vector3.UP,Vector3.FORWARD], [Vector3.BACK,Vector3.RIGHT,Vector3.UP], [Vector3.FORWARD,Vector3.RIGHT,Vector3.DOWN], [Vector3.UP,Vector3.BACK,Vector3.RIGHT], [Vector3.DOWN,Vector3.BACK,Vector3.LEFT]]:
		var u: Vector3 = axes[0]
		var v: Vector3 = axes[1]
		var n: Vector3 = axes[2]
		var hu: float = u.abs().dot(half)
		var hv: float = v.abs().dot(half)
		var hn: float = n.abs().dot(half)
		var us := [-hu, -hu+radius*0.33, -hu+radius*0.66, -hu+radius, hu-radius, hu-radius*0.66, hu-radius*0.33, hu]
		var vs := [-hv, -hv+radius*0.33, -hv+radius*0.66, -hv+radius, hv-radius, hv-radius*0.66, hv-radius*0.33, hv]
		for iy in 7:
			for ix in 7:
				for corner in [Vector2i(0,0),Vector2i(0,1),Vector2i(1,1),Vector2i(0,0),Vector2i(1,1),Vector2i(1,0)]:
					var p: Vector3 = n*hn+u*us[ix+corner.x]+v*vs[iy+corner.y]
					var nearest := p.clamp(-core,core)
					var normal := (p-nearest).normalized()
					st.set_normal(normal)
					st.set_uv(Vector2(us[ix+corner.x],vs[iy+corner.y]))
					st.add_vertex(nearest+normal*radius)
	st.index()
	var result := st.commit()
	mesh_cache[key] = result
	return result

static func surface_materials(s: Node3D) -> void:
	s.material("cushion","596365",0.0,0.96)
	s.material("blanket","91745c",0.0,0.99)
	s.material("rubber","303539",0.0,0.91)
	s.material("ceramic","d3c8af",0.0,0.28)
	s.material("leaf","455c3a",0.0,0.85)
	s.material("earth","28241e",0.0,1.0)
	s.material("warm_light","ffe2aa",0.0,0.4,1.3)
	s.material("felt","78827c",0.0,1.0)
	# Tiled microdetail uses generated, mipmapped maps with triplanar projection.
	var noise := FastNoiseLite.new()
	noise.seed = 4817
	noise.frequency = 0.17
	for family in ["metal","fabric","deck"]:
		var color_map := Image.create(128,128,false,Image.FORMAT_RGB8)
		var height_map := Image.create(128,128,false,Image.FORMAT_RGB8)
		var rough_map := Image.create(128,128,false,Image.FORMAT_RGB8)
		for y in 128:
			for x in 128:
				var n := noise.get_noise_2d(x,y)*0.5+0.5
				var h := 0.5
				var a := 0.90+n*0.10
				if family == "metal":
					h = 0.45+noise.get_noise_2d(x*0.08,y*3.0)*0.08
					a = 0.94+n*0.06
				elif family == "fabric":
					h = 0.45+0.18*sin(float(x)*PI/2.0)*sin(float(y)*PI/2.0)
					a = 0.82+h*0.18+n*0.05
				else:
					var p := Vector2(float(x%16)-7.5,float(y%16)-7.5)
					h = smoothstep(2.5,4.8,p.length())
					a = 0.48+h*0.45+n*0.07
				color_map.set_pixel(x,y,Color(a,a,a))
				height_map.set_pixel(x,y,Color(h,h,h))
				rough_map.set_pixel(x,y,Color(0.75+n*0.25,0.75+n*0.25,0.75+n*0.25))
		height_map.bump_map_to_normal_map(1.7 if family=="deck" else 0.7)
		color_map.generate_mipmaps()
		height_map.generate_mipmaps()
		rough_map.generate_mipmaps()
		var color_tex := ImageTexture.create_from_image(color_map)
		var normal_tex := ImageTexture.create_from_image(height_map)
		var rough_tex := ImageTexture.create_from_image(rough_map)
		var keys: Array = ["wall","white","dark","trim","navy","warm","floor"] if family=="metal" else (["cloth","cushion","blanket","felt"] if family=="fabric" else ["rubber"])
		for key in keys:
			var m: StandardMaterial3D = s.materials[key]
			m.albedo_texture = color_tex
			m.normal_enabled = true
			m.normal_texture = normal_tex
			m.normal_scale = 0.5 if family=="metal" else 0.8
			m.roughness_texture = rough_tex
			m.uv1_triplanar = true
			m.uv1_triplanar_sharpness = 6.0
			m.uv1_scale = Vector3.ONE*(3.0 if family=="fabric" else 1.6)
			m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC

static func downlight(s: Node3D, pos: Vector3, tint: Color, energy: float, reach: float, cone: float = 65.0) -> void:
	var light := SpotLight3D.new()
	light.position = pos
	light.rotation_degrees.x = -90
	light.light_color = tint
	light.light_energy = energy
	light.spot_range = reach
	light.spot_angle = cone
	light.spot_attenuation = 0.65
	light.shadow_enabled = true
	light.shadow_bias = 0.04
	light.light_size = 0.36
	s.add_child(light)
	s.room_lights.append(light)

static func ring(s: Node3D, p: Vector3, inner: float, outer: float, mat: String, rot: Vector3 = Vector3.ZERO) -> MeshInstance3D:
	var mesh := TorusMesh.new()
	mesh.inner_radius = inner
	mesh.outer_radius = outer
	mesh.rings = 32
	mesh.ring_segments = 10
	var m := MeshInstance3D.new()
	m.mesh = mesh
	m.material_override = s.materials[mat]
	s.add_child(m)
	m.position = p
	m.rotation = rot
	return m

static func cup(s: Node3D, p: Vector3) -> void:
	s.cylinder(p+Vector3(0,0.1,0),0.075,0.2,"ceramic")
	s.cylinder(p+Vector3(0,0.205,0),0.062,0.006,"earth")
	ring(s,p+Vector3(0.095,0.1,0),0.04,0.06,"ceramic",Vector3(PI/2,0,0))

static func plant(s: Node3D, p: Vector3) -> void:
	s.cylinder(p+Vector3(0,0.3,0),0.32,0.6,"white")
	s.cylinder(p+Vector3(0,0.605,0),0.28,0.015,"earth")
	for i in 11:
		var angle := i*2.39996
		var mesh := SphereMesh.new()
		mesh.radius = 0.5
		mesh.height = 1.0
		mesh.radial_segments = 12
		mesh.rings = 6
		var leaf := MeshInstance3D.new()
		leaf.mesh = mesh
		leaf.material_override = s.materials.leaf
		s.add_child(leaf)
		leaf.position = p+Vector3(sin(angle)*0.22,1.03+float(i%3)*0.12,cos(angle)*0.22)
		leaf.scale = Vector3(0.16,0.95,0.055)
		leaf.rotation = Vector3(0.40+float(i%4)*0.14,angle,0)

static func ceiling_island(s: Node3D, p: Vector3, size: Vector2) -> void:
	s.box(p,Vector3(size.x,0.2,size.y),"dark",false)
	s.box(p+Vector3(0,-0.12,0),Vector3(size.x-0.3,0.08,size.y-0.3),"trim",false)
	s.box(p+Vector3(0,-0.17,0),Vector3(size.x-0.45,0.06,size.y-0.45),"dark",false)
	for x in [-1,1]:
		s.box(p+Vector3(x*(size.x/2-0.17),-0.18,0),Vector3(0.045,0.025,size.y-0.38),"warm_light",false)
	for z in [-1,1]:
		s.box(p+Vector3(0,-0.18,z*(size.y/2-0.17)),Vector3(size.x-0.38,0.025,0.045),"warm_light",false)
	for x in [-0.6,0,0.6]:
		s.box(p+Vector3(x,-0.2,0),Vector3(0.035,0.04,size.y-0.7),"navy",false)
	downlight(s,p+Vector3(0,-0.23,0),Color("ffe4bd"),3.0,7.5)

static func commons(s: Node3D) -> void:
	s.floor_tiles(-10,10,-5,7)
	s.ceiling(-10,10,-5,7,4.2)
	s.box(Vector3(0,3.95,-5),Vector3(20,0.5,0.3),"dark")
	s.side_wall(-10,-5,7,4.2,0,true)
	s.side_wall(10,-5,7,4.2,0,true)
	# Inset activity islands, softened furniture and functional working light.
	s.box(Vector3(-5.2,0.055,0.8),Vector3(7.0,0.06,7.8),"trim",false)
	s.box(Vector3(-5.2,0.09,0.8),Vector3(6.84,0.045,7.64),"rubber",false)
	# Sculpted pool-table pedestal, protective bumper, pockets and corner fittings.
	s.box(Vector3(-5.2,0.18,1.3),Vector3(2.35,0.22,1.2),"trim")
	var plinth: MeshInstance3D = s.box(Vector3(-5.2,0.52,1.3),Vector3(1.9,0.65,0.92),"navy")
	plinth.rotation.z = -0.08
	s.box(Vector3(-5.2,0.83,1.3),Vector3(3.25,0.28,1.87),"dark")
	s.box(Vector3(-5.2,0.98,1.3),Vector3(3.32,0.10,1.94),"trim",false)
	s.box(Vector3(-5.2,1.045,1.3),Vector3(3.17,0.07,1.79),"navy",false)
	s.box(Vector3(-5.2,1.086,1.3),Vector3(2.82,0.018,1.43),"felt",false)
	for x in [-6.64,-5.2,-3.76]:
		for z in [0.57,2.03]:
			s.cylinder(Vector3(x,1.102,z),0.085,0.015,"dark")
	for x in [-6.2,-5.75,-4.65,-4.2]:
		for z in [0.48,2.12]: s.cylinder(Vector3(x,1.09,z),0.015,0.008,"white")
	for i in 7:
		var ball := SphereMesh.new()
		ball.radius = 0.052
		ball.height = 0.104
		var m := MeshInstance3D.new()
		m.mesh = ball
		m.material_override = s.materials[["ceramic","amber","navy","red"][i%4]]
		m.position = Vector3(-5.5+(i%3)*0.15,1.15,1.0+floori(i/3.0)*0.15)
		s.add_child(m)
	s.beam(Vector3(-6.4,1.13,0.48),Vector3(-4.1,1.13,0.54),0.023,"warm")
	s.sign_text("W / 01",Vector3(-5.2,0.88,2.25),17,Color("b9c2c5"))
	# Segmented upholstered window seat: actual cushion silhouette, piping, armrests.
	s.box(Vector3(-8.85,0.27,-1.15),Vector3(1.28,0.5,4.55),"navy")
	for z in [-2.7,-1.65,-0.6,0.45]:
		s.box(Vector3(-8.7,0.59,z),Vector3(1.12,0.26,0.99),"cushion")
		var back: MeshInstance3D = s.box(Vector3(-9.19,1.08,z),Vector3(0.25,0.85,0.99),"cushion")
		back.rotation.z = -0.12
		s.box(Vector3(-8.13,0.56,z),Vector3(0.018,0.025,0.87),"warm",false)
	for z in [-3.27,1.03]: s.box(Vector3(-8.7,0.8,z),Vector3(1.15,0.18,0.16),"navy")
	var pillow: MeshInstance3D = s.box(Vector3(-8.75,0.94,-2.7),Vector3(0.3,0.55,0.6),"blanket",false)
	pillow.rotation.z = -0.32
	s.box(Vector3(-6.65,0.5,-2.15),Vector3(2.0,0.12,0.95),"white")
	s.cylinder(Vector3(-6.65,0.23,-2.15),0.29,0.46,"trim")
	s.box(Vector3(-6.65,0.57,-2.15),Vector3(0.48,0.025,0.33),"navy",false).rotation.y = 0.2
	cup(s,Vector3(-7.1,0.57,-2.15))
	# A galley with recessed doors, handles, sink, faucet, appliances and meal settings.
	s.box(Vector3(5.0,0.83,-0.7),Vector3(3.3,0.15,1.5),"white")
	s.box(Vector3(5.0,0.28,-0.7),Vector3(2.35,0.38,0.85),"navy")
	for x in [4.1,5.8]:
		dining_chair(s,Vector3(x,0,0.8),0)
		dining_chair(s,Vector3(x,0,-2.2),PI)
	for z in [-2.5,-0.5,1.5,3.5]:
		s.box(Vector3(8.9,0.64,z),Vector3(1.4,1.28,1.9),"dark")
		s.box(Vector3(8.17,0.68,z),Vector3(0.08,1.05,1.75),"navy",false)
		s.box(Vector3(8.09,1.08,z),Vector3(0.08,0.05,0.7),"trim",false)
		s.box(Vector3(8.9,1.34,z),Vector3(1.55,0.12,1.95),"white")
		s.box(Vector3(8.9,2.7,z),Vector3(1.4,0.8,1.85),"navy")
		s.box(Vector3(8.17,2.7,z),Vector3(0.06,0.65,1.69),"dark",false)
		s.box(Vector3(8.1,2.45,z),Vector3(0.05,0.04,0.52),"trim",false)
		s.box(Vector3(8.55,2.24,z),Vector3(0.6,0.04,1.7),"warm_light",false)
		downlight(s,Vector3(8.2,2.2,z),Color("ffdea9"),0.65,3,55)
	s.box(Vector3(8.85,1.415,-0.5),Vector3(0.95,0.025,1.14),"trim",false)
	s.box(Vector3(8.85,1.43,-0.5),Vector3(0.78,0.025,0.95),"dark",false)
	s.beam(Vector3(9.3,1.4,-0.5),Vector3(9.3,1.85,-0.5),0.045,"trim")
	s.beam(Vector3(9.3,1.85,-0.5),Vector3(8.99,1.85,-0.5),0.045,"trim")
	s.box(Vector3(8.95,1.73,1.5),Vector3(0.65,0.65,0.7),"dark",false)
	s.box(Vector3(8.6,1.81,1.5),Vector3(0.025,0.3,0.4),"screen",false)
	s.cylinder(Vector3(8.5,1.42,1.5),0.18,0.03,"trim")
	cup(s,Vector3(8.5,1.44,1.5))
	for x in [4.1,5.8]:
		for z in [-1.13,-0.27]:
			s.box(Vector3(x,0.915,z),Vector3(0.65,0.012,0.38),"rubber",false)
			s.cylinder(Vector3(x,0.93,z),0.17,0.025,"ceramic")
			cup(s,Vector3(x+0.29,0.93,z))
	# Functional circulation stays unobstructed.
	s.box(Vector3(0,0.04,1),Vector3(1.5,0.04,11.7),"rubber",false)
	for x in [-0.85,0.85]: s.box(Vector3(x,0.065,1),Vector3(0.028,0.02,11.7),"trim",false)
	s.bulkhead(7,20,4.0,4.2)
	s.sign_text("04  /  COMMONS",Vector3(0,3.4,6.78),46,Color("bcc7c9"),PI)
	ceiling_island(s,Vector3(-5.2,3.32,1.3),Vector2(4.2,2.8))
	ceiling_island(s,Vector3(5.0,3.32,-0.7),Vector2(4.3,2.6))
	s.point_light(Vector3(-5,2.6,0),Color("ffe4bd"),0.7,8)
	s.point_light(Vector3(5,2.6,0),Color("ffe4bd"),0.7,8)
	s.point_light(Vector3(0,3.4,5),Color("c1d3df"),0.8,8)
	plant(s,Vector3(-3.3,0.1,-3.85))
	plant(s,Vector3(6.9,0,5.9))
	# Ribbed lounge wall and crew noticeboard, clear of doors.
	for x in [-8.8,-7.7,-6.6,-5.5,-4.4]:
		s.box(Vector3(x,1.75,-4.78),Vector3(1.02,2.6,0.18),"navy",false)
		for y in [0.8,1.0,1.2,1.4]: s.box(Vector3(x,y,-4.66),Vector3(0.94,0.045,0.045),"trim",false)
	s.box(Vector3(-6.8,2.25,-4.62),Vector3(3.6,1.1,0.12),"dark",false)
	s.sign_text("CREW / OFF WATCH\nMESS  •  19:30     |     BERTH 07",Vector3(-6.8,2.25,-4.54),23,Color("a9c8cb"))
	s.box(Vector3(-6.8,1.63,-4.61),Vector3(3.6,0.035,0.06),"warm_light",false)
	# Cue rack and spares tucked against the rear bulkhead.
	for x in [-8.6,-8.35,-8.1]: s.beam(Vector3(x,0.3,6.65),Vector3(x,2.3,6.65),0.025,"warm")
	for y in [0.6,1.9]: s.box(Vector3(-8.35,y,6.67),Vector3(0.95,0.08,0.18),"trim",false)

static func finish(s: Node3D) -> void:
	# Canted arch shoulders create a manufactured shell instead of a rectangular room.
	for spec in [[-28.0,5.7,3.7],[-24.0,5.7,3.7],[-18.0,5.7,3.7],[-2.9,9.65,4.2],[3.9,9.65,4.2],[9.0,9.5,5.2],[20.7,9.5,5.2],[26.0,9.5,4.2],[34.4,5.7,3.7]]:
		var z: float = spec[0]
		var w: float = spec[1]
		var h: float = spec[2]
		for side in [-1,1]:
			s.beam(Vector3(side*w,0.18,z),Vector3(side*w,h-0.95,z),0.18,"navy")
			s.beam(Vector3(side*w,h-0.95,z),Vector3(side*(w-0.8),h-0.2,z),0.22,"white")
			s.beam(Vector3(side*(w-0.8),h-0.2,z),Vector3(side*1.65,h-0.2,z),0.16,"navy")
			s.beam(Vector3(side*w-0.04*side,h-0.96,z+0.12),Vector3(side*(w-0.8),h-0.22,z+0.12),0.028,"light")
	# Visible wall modules, access hatches, vents and restrained fasteners.
	for side in [-1,1]:
		for z in [-12.5,-9.5,-6.5,10.5,13.5,16.5,19.5]:
			var x: float = side*9.8
			for y in [1.45,2.55]:
				s.box(Vector3(x,y,z),Vector3(0.06,0.91,2.55),"wall",false)
				for dz in [-1.13,1.13]:
					for dy in [-0.34,0.34]:
						var bolt: MeshInstance3D = s.cylinder(Vector3(x-side*0.045,y+dy,z+dz),0.025,0.018,"trim")
						bolt.rotation.z = PI/2
			for k in 7: s.box(Vector3(x-side*0.05,0.45+k*0.055,z),Vector3(0.035,0.018,1.7),"dark",false)
	# Bunk privacy frames, soft folded throws, reading lamps and personal shelves.
	for z in [-12.4,-7.0]:
		for y in [0.45,1.85]:
			s.box(Vector3(-7.05,y+0.29,z),Vector3(1.6,0.12,0.97),"blanket",false)
			s.box(Vector3(-8.48,y+0.36,z),Vector3(0.62,0.21,0.79),"cushion",false)
			s.box(Vector3(-8.96,y+0.65,z+0.12),Vector3(0.12,0.18,0.38),"dark",false)
			s.box(Vector3(-8.87,y+0.64,z+0.12),Vector3(0.02,0.09,0.26),"warm_light",false)
			s.box(Vector3(-8.6,y+0.49,z-0.52),Vector3(0.7,0.04,0.19),"navy",false)
			s.point_light(Vector3(-8.3,y+0.83,z),Color("ffdfb0"),0.25,1.65)
	# Distinct bridge floor inlays and seat upholstery; equipment-mounted task lights.
	for p in [Vector3(-2.2,0,-28.4),Vector3(2.2,0,-28.4),Vector3(-3.74,0,-24.5),Vector3(3.74,0,-24.5)]:
		for x in [-0.24,0.24]: s.box(p+Vector3(x,0.63,0),Vector3(0.13,0.08,0.59),"cushion",false)
		s.box(p+Vector3(0,1.15,0.18),Vector3(0.48,0.67,0.13),"cushion",false)
		for y in [0.95,1.12,1.29]: s.box(p+Vector3(0,y,0.1),Vector3(0.44,0.018,0.018),"dark",false)
	for z in [-27.0,-23.8]: downlight(s,Vector3(0,3.4,z),Color("d5e4ed"),1.0,7)
	# Mechanical runs with round pipe profiles and collars.
	for side in [-1,1]:
		for x_offset in [0.0,0.22]:
			var pipe: MeshInstance3D = s.cylinder(Vector3(side*(8.9+x_offset),3.57,27),0.065,7.0,"trim")
			pipe.rotation.x = PI/2
			for z in [24.5,27.0,29.5]: ring(s,Vector3(side*(8.9+x_offset),3.57,z),0.064,0.09,"warm",Vector3(PI/2,0,0))
	# Save baseline illumination once; emergency mode also covers new task lamps.
	for l in s.room_lights: l.set_meta("normal_color",l.light_color)
	# Flush ceiling panels break up the large black expanses without lowering clearance.
	for spec in [[-31.0,-23.0,5.5,3.7],[-21.0,-15.0,5.5,3.7],[-13.0,-6.0,9.4,3.7],[-4.0,6.0,9.4,4.2],[8.0,22.0,9.4,5.2],[24.0,30.0,9.4,4.2]]:
		var z: float = spec[0]
		while z < spec[1]:
			for side in [-1,1]:
				var width: float = (spec[2]-1.4)*0.5
				for band in 2:
					var x: float = side*(1.4+width*(band+0.5))
					s.box(Vector3(x,spec[3]-0.035,z),Vector3(width-0.12,0.06,1.68),"navy",false)
			z += 2.0
	# Different deck finishes: non-slip mats only where crew stand or service equipment.
	for p in [Vector3(-2.2,0.04,-27.4),Vector3(2.2,0.04,-27.4),Vector3(-3.74,0.04,-24.6),Vector3(3.74,0.04,-24.6)]:
		s.box(p,Vector3(2.05,0.025,2.0),"rubber",false)
	for z in [-20.5,-17.5,-12.5,-9.5,-6.5,8.5,21.5,24.5,27.5]:
		for x in [-0.9,0.9]: s.box(Vector3(x,0.04,z),Vector3(0.045,0.014,0.5),"white",false)
	# Chamfered door reveals, maintenance labels and grilles across broad bulkheads.
	for spec in [[-22.0,1.0,12.0],[-14.0,1.65,20.0],[7.0,2.0,20.0],[23.0,1.5,20.0],[31.0,1.5,20.0]]:
		var z: float = spec[0]
		var opening: float = spec[1]
		for side in [-1,1]:
			for face in [-1,1]:
				var zz: float = z+face*0.27
				s.beam(Vector3(side*opening,2.55,zz),Vector3(side*(opening-0.25),2.83,zz),0.12,"trim")
				s.box(Vector3(side*(opening+0.45),1.58,zz),Vector3(0.24,0.38,0.08),"dark",false)
				s.box(Vector3(side*(opening+0.45),1.66,zz+face*0.06),Vector3(0.14,0.11,0.015),"cyan",false)
				for y in [0.7,0.8,0.9]: s.box(Vector3(side*(opening+1.25),y,zz),Vector3(1.05,0.035,0.035),"dark",false)
	# Reactor containment: vertical cage, coils, supply pipes and technical access base.
	for i in 8:
		var angle := TAU*float(i)/8
		var p := Vector3(-3+cos(angle)*0.72,0,29+sin(angle)*0.72)
		s.beam(p+Vector3(0,0.3,0),p+Vector3(0,2.95,0),0.09,"trim")
	for y in [0.4,0.55,0.7,2.5,2.65,2.8]: ring(s,Vector3(-3,y,29),0.48,0.6,"warm")
	s.cylinder(Vector3(-3,0.15,29),1.0,0.3,"navy")
	s.box(Vector3(-3,0.7,27.74),Vector3(1.8,0.48,0.04),"dark",false)
	s.sign_text("R–01 / CONTAINMENT\nSTABLE   •   74.2%",Vector3(-3,0.7,27.70),17,Color("9ccad0"),PI)
	for side in [-1,1]:
		for z in [25.0,28.5]:
			var x: float = side*7.8
			s.box(Vector3(x,1.2,z-1.11),Vector3(1.55,1.85,0.06),"navy",false)
			for k in 8:
				var dial: MeshInstance3D = s.cylinder(Vector3(x-0.46+(k%2)*0.92,0.62+floori(k/2.0)*0.3,z-1.16),0.095,0.025,"dark")
				dial.rotation.x = PI/2
				ring(s,Vector3(x-0.46+(k%2)*0.92,0.62+floori(k/2.0)*0.3,z-1.18),0.07,0.085,"trim",Vector3(PI/2,0,0))
			for xx in [-0.72,0.72]: s.box(Vector3(x+xx,1.22,z-1.18),Vector3(0.035,0.5,0.06),"warm",false)

static func dining_chair(s: Node3D, pos: Vector3, yaw: float) -> void:
	var chair := Node3D.new()
	s.add_child(chair)
	chair.position = pos
	chair.rotation.y = yaw
	s.cylinder(Vector3(0,0.07,0),0.33,0.14,"trim",chair)
	s.cylinder(Vector3(0,0.27,0),0.095,0.42,"dark",chair)
	s.box(Vector3(0,0.49,0),Vector3(0.72,0.12,0.7),"navy",true,chair)
	s.box(Vector3(0,0.6,0),Vector3(0.65,0.15,0.62),"cushion",true,chair)
	var back: MeshInstance3D = s.box(Vector3(0,0.99,0.29),Vector3(0.68,0.83,0.16),"navy",true,chair)
	back.rotation.x = 0.12
	var pad: MeshInstance3D = s.box(Vector3(0,1.0,0.18),Vector3(0.55,0.64,0.13),"cushion",false,chair)
	pad.rotation.x = 0.12
	for side in [-1,1]:
		s.box(Vector3(side*0.36,0.77,0.05),Vector3(0.07,0.07,0.48),"trim",false,chair)
		s.box(Vector3(side*0.36,0.65,0.22),Vector3(0.05,0.24,0.05),"navy",false,chair)

static func flight_console(s: Node3D, pos: Vector3, yaw: float, caption: String) -> void:
	var root := Node3D.new()
	s.add_child(root)
	root.position = pos
	root.rotation.y = yaw
	s.box(Vector3(0,0.14,0),Vector3(1.35,0.25,0.72),"navy",true,root)
	s.box(Vector3(0,0.5,-0.12),Vector3(1.08,0.7,0.47),"dark",true,root)
	s.box(Vector3(0,0.85,0),Vector3(1.5,0.12,0.85),"navy",false,root)
	var display := Node3D.new()
	root.add_child(display)
	display.position = Vector3(0,1.14,-0.15)
	display.rotation.x = deg_to_rad(-23)
	s.box(Vector3.ZERO,Vector3(1.47,0.78,0.11),"trim",false,display)
	s.box(Vector3(0,0,0.067),Vector3(1.36,0.68,0.025),"dark",false,display)
	s.box(Vector3(0,0,0.084),Vector3(1.28,0.61,0.012),"screen",false,display)
	# Thin chart lines and bounded readouts are attached to the tilted display plane.
	for x in [-0.55,-0.36,-0.17,0.02,0.21,0.4,0.59]:
		s.box(Vector3(x,-0.05,0.097),Vector3(0.003,0.36,0.003),"navy",false,display)
	for y in [-0.23,-0.14,-0.05,0.04,0.13]:
		s.box(Vector3(0,y,0.098),Vector3(1.17,0.003,0.003),"navy",false,display)
	for i in 12:
		var h := 0.06+0.14*(sin(i*1.5)*0.5+0.5)
		s.box(Vector3(-0.52+i*0.06,-0.21+h/2,0.102),Vector3(0.025,h,0.006),"cyan",false,display)
	for i in 3: s.box(Vector3(0.4,0.06-i*0.1,0.104),Vector3(0.24-i*0.04,0.025,0.005),"amber" if i==2 else "cyan",false,display)
	var label := Label3D.new()
	label.font = s.font
	label.text = caption
	label.font_size = 24
	label.pixel_size = 0.0019
	label.outline_size = 0
	label.modulate = Color("bbd8da")
	display.add_child(label)
	label.position = Vector3(0,0.235,0.11)
	for i in 6:
		s.box(Vector3(-0.54+i*0.18,0.93,0.28),Vector3(0.11,0.045,0.08),"white" if i<4 else "amber",false,root)
	for side in [-1,1]:
		s.box(Vector3(side*0.68,0.94,0.06),Vector3(0.1,0.08,0.35),"dark",false,root)
		s.cylinder(Vector3(side*0.61,1.02,0.28),0.035,0.14,"rubber",root)
