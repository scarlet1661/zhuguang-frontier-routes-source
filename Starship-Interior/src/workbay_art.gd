extends Node3D
## Cargo and thermal plant share the cabin's rounded, replaceable panel construction.
var ship: Node3D
var c: Node3D
var restraints: Array[Node3D]=[]
var locks: Array[MeshInstance3D]=[]
var valve: Node3D
var capacity_label: Label3D

func setup(s: Node3D) -> void:
	ship=s
	c=s.cabin
	name="WorkingCompartments"
	var webbing: StandardMaterial3D=ship.materials.cabin_fabric.duplicate()
	webbing.albedo_color=Color("9c7947")
	ship.materials.cargo_webbing=webbing
	for entry in [["coolant_pipe","527c83",.35,.62],["service_metal","848b85",.65,.55]]:
		var mat: StandardMaterial3D=ship.materials.cabin_edge.duplicate()
		mat.albedo_color=Color(entry[1])
		mat.metallic=entry[2]
		mat.roughness=entry[3]
		ship.materials[entry[0]]=mat

func side_panel(at: Vector3, size: Vector2, mat: String, side: float, thickness: float=.045) -> MeshInstance3D:
	return c.slab(at,size,thickness,.07,mat,Vector3(0,0,side*PI*.5))

func pipe(points: Array, radius: float=.035, mat: String="coolant_pipe") -> void:
	# Rounded elbows and a transported radial frame avoid twists at near-vertical bends.
	var path: Array=[points[0]]
	for j in range(1,points.size()-1):
		var p: Vector3=points[j]
		var incoming: Vector3=p-points[j-1]
		var outgoing: Vector3=points[j+1]-p
		var bend: float=minf(radius*2.2,minf(incoming.length(),outgoing.length())*.28)
		var a: Vector3=p-incoming.normalized()*bend
		var b: Vector3=p+outgoing.normalized()*bend
		for k in 6:
			var t:=k/5.0
			path.append(a*(1-t)*(1-t)+p*2*t*(1-t)+b*t*t)
	path.append(points.back())
	var rings: Array=[]
	var normals: Array=[]
	var previous_u:=Vector3.ZERO
	var distance:=0.0
	var distances: Array=[]
	for j in path.size():
		var tangent: Vector3=(path[mini(j+1,path.size()-1)]-path[maxi(j-1,0)]).normalized()
		var u: Vector3=previous_u-tangent*previous_u.dot(tangent)
		if u.length_squared()<.01: u=tangent.cross(Vector3.UP if absf(tangent.y)<.9 else Vector3.RIGHT)
		u=u.normalized()
		previous_u=u
		var v: Vector3=tangent.cross(u).normalized()
		var ring: Array=[]
		var norm: Array=[]
		for i in 20:
			var n: Vector3=u*cos(i*TAU/20.0)+v*sin(i*TAU/20.0)
			ring.append(path[j]+n*radius)
			norm.append(n)
		rings.append(ring)
		normals.append(norm)
		if j>0: distance+=path[j].distance_to(path[j-1])
		distances.append(distance)
	var st:=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j in range(path.size()-1):
		for i in 20:
			for offset in [Vector2i(0,0),Vector2i(1,1),Vector2i(0,1),Vector2i(0,0),Vector2i(1,0),Vector2i(1,1)]:
				var a: int=j+offset.x
				var b: int=(i+offset.y)%20
				st.set_normal(normals[a][b])
				st.set_uv(Vector2((i+offset.y)/20.0,distances[a]))
				st.add_vertex(rings[a][b])
	c.Detail.mesh(ship,st,mat)

func collar(at: Vector3, axis: Vector3, radius: float, length: float, mat: String="service_metal") -> MeshInstance3D:
	var item: MeshInstance3D=ship.cylinder(at,radius,length,mat)
	item.mesh.radial_segments=32
	item.quaternion=Quaternion(Vector3.UP,axis.normalized())
	return item

func flange(at: Vector3, axis: Vector3, radius: float) -> void:
	collar(at,axis,radius,.06)
	collar(at+axis*.04,axis,radius*.75,.035,"cabin_seal")
	var u: Vector3=axis.cross(Vector3.UP).normalized()
	if u.length_squared()<.1: u=Vector3.RIGHT
	var v: Vector3=axis.cross(u).normalized()
	for i in 6:
		collar(at+(u*cos(i*TAU/6.0)+v*sin(i*TAU/6.0))*radius*.77-axis*.038,axis,.012,.025,"cabin_edge")

func freight() -> void:
	for side in [-1,1]:
		# Existing load-bearing deck envelope and clear aisle are retained.
		c.collision(Vector3(side*2.27,.12,4.7),Vector3(1.8,.22,4.6))
		c.slab(Vector3(side*2.27,.13,4.7),Vector2(1.8,4.6),.2,.10,"cabin_seal")
		for x in [1.40,3.06]:
			c.slab(Vector3(side*x,.254,4.7),Vector2(.11,4.48),.055,.025,"service_metal")
			ship.box(Vector3(side*x,.284,4.7),Vector3(.027,.008,4.34),"cabin_seal",false)
			for z in [2.65,3.05,3.45,3.85,4.25,4.65,5.05,5.45,5.85,6.25,6.65]:
				ship.cylinder(Vector3(side*x,.29,z),.027,.009,"cabin_seal")
		for z in [2.6,6.8]:
			pipe([Vector3(side*3.04,.26,z),Vector3(side*3.04,2.35,z),Vector3(side*2.85,2.52,z)],.055,"cabin_edge")
		# Raceway with access cover, clamps and separated supply/return pipes.
		for z in [3.2,4.8,6.4]:
			side_panel(Vector3(side*3.02,2.12,z),Vector2(.27,1.42),"cabin_seal",side)
			side_panel(Vector3(side*2.98,2.12,z),Vector2(.20,1.31),"cabin_panel",side)
		for y in [2.40,2.57]:
			pipe([Vector3(side*2.9,y,2.35),Vector3(side*2.9,y,7.55),Vector3(side*2.72,y-.14,7.8)],.035)
			for z in [2.65,4.15,5.65,7.15]:
				collar(Vector3(side*2.9,y,z),Vector3.BACK,.049,.075,"cabin_seal")
				ship.beam(Vector3(side*3.13,y,z),Vector3(side*2.93,y,z),.035,"cabin_edge")
			flange(Vector3(side*2.9,y,7.25),Vector3.BACK,.076)
	for p in [Vector3(-2.22,.26,3.8),Vector3(2.22,.26,3.8),Vector3(2.22,.26,5.8),Vector3(-2.22,.26,5.8)]:
		cargo_module(p,ship.cargo_crates.size())
	# Cargo-control stand and rear docking comms are attached to the pressure frames.
	for at in [Vector3(-.85,1.95,3.1)]:
		pipe([Vector3(at.x,.06,at.z),Vector3(at.x,at.y-.12,at.z)],.045,"cabin_edge")
		c.slab(Vector3(at.x,.06,at.z),Vector2(.23,.27),.06,.045,"cabin_slate")
	# Front face of the existing header: readable when walking aft from the habitat.
	capacity_label=ship.sign_text("03 货舱 / CARGO · 直行至维修\n容量见货舱状态牌",Vector3(0,2.65,1.86),24,Color("e8c085"),PI)
	capacity_label.pixel_size=.003
	capacity_label.name="RouteCargo";capacity_label.set_meta("wayfinding","cargo_service")
	ship.point_light(Vector3(0,2.35,4.7),Color("c6d7d4"),.48,4.5)

func cargo_module(at: Vector3, index: int) -> void:
	# The standard payload generator owns all cases and their restraints.
	# Keep only the stable bay root; do not build then hide obsolete solid crates.
	var group:=Node3D.new();group.name="CargoBatch"+str(index+1);ship.add_child(group)
	group.position=at+Vector3(0,.04,0);group.scale=Vector3.ONE*.66
	ship.cargo_crates.append(group)
func service() -> void:
	for side in [-1,1]:
		c.collision(Vector3(side*2.6,1.0,8.65),Vector3(1,2,1.8))
		c.form(Vector3(side*2.6,0,8.65),[[.02,.9,1.65,0,.12],[.15,1.0,1.8,0,.16],[1.85,1.0,1.8,0,.16],[2.05,.85,1.61,0,.14]],"cabin_slate")
		side_panel(Vector3(side*2.08,1.04,8.65),Vector2(1.75,1.56),"cabin_seal",side)
		for z in [8.05,9.25]:
			side_panel(Vector3(side*2.045,1.05,z),Vector2(1.66,.24),"cabin_ivory",side)
			pipe([Vector3(side*2.01,.55,z),Vector3(side*1.95,.63,z),Vector3(side*1.95,1.37,z),Vector3(side*2.01,1.45,z)],.022,"cabin_accent")
		for y in [.29,.41,.53]:
			side_panel(Vector3(side*2.025,y,8.65),Vector2(.065,.84),"cabin_edge",side)
		# Two removable modules, independent collars, cradles and retained service covers.
		for z in [8.40,8.91]:
			collar(Vector3(side*2.04,1.06,z),Vector3.UP,.145,.72,"service_metal")
			for y in [.70,.78,1.34,1.42]: collar(Vector3(side*2.04,y,z),Vector3.UP,.169,.055,"cabin_seal")
			side_panel(Vector3(side*1.88,1.07,z),Vector2(.28,.17),"cabin_panel",side)
			pipe([Vector3(side*2.04,1.46,z),Vector3(side*2.04,1.59,z),Vector3(side*2.4,1.67,z),Vector3(side*2.72,2.26,z),Vector3(side*2.72,2.26,7.8)],.033)
			flange(Vector3(side*2.04,1.49,z),Vector3.UP,.078)
			side_panel(Vector3(side*2.02,1.65,z),Vector2(.14,.30),"cabin_ivory",side)
			c.label(("过滤 / FILTER" if side<0 else "供电 / POWER")+" "+("A" if z<8.5 else "B"),Vector3(side*1.99,1.65,z),-side*PI*.5,.0008).modulate=Color("354447")
			c.label("检修模块\nCARTRIDGE",Vector3(side*1.85,1.07,z),-side*PI*.5,.0008)
		for z in [7.75,9.48]:
			pipe([Vector3(side*2.93,2.25,z),Vector3(side*1.95,2.25,z),Vector3(side*1.90,2.05,z)],.035,"cabin_accent")
		c.slab(Vector3(side*2.25,2.13,8.65),Vector2(.14,1.15),.045,.035,"cabin_seal")
		c.slab(Vector3(side*2.25,2.10,8.65),Vector2(.07,1.02),.018,.02,"warm_light")
		ship.point_light(Vector3(side*1.4,2.1,8.7),Color("d2ded8"),.5,2.8)
	# Rear diagnostic backplane with inset covers, a cable tray and retained tools.
	c.slab(Vector3(0,1.42,9.60),Vector2(1.65,1.68),.10,.14,"cabin_seal",Vector3(PI*.5,0,0))
	for x in [-.43,.43]:
		c.slab(Vector3(x,1.43,9.525),Vector2(.75,1.50),.065,.08,"cabin_panel",Vector3(PI*.5,0,0))
		for y in [.85,1.24,1.63]:
			c.slab(Vector3(x,y,9.48),Vector2(.56,.28),.028,.04,"cabin_ivory",Vector3(PI*.5,0,0))
			c.label("PWR / "+str(int(y*10)),Vector3(x,y,9.46),PI,.0012).modulate=Color("354447")
			for dx in [-.21,.21]: collar(Vector3(x+dx,y,9.458),Vector3.FORWARD,.016,.016,"cabin_edge")
		c.label("DC / 24\nISOLATION",Vector3(x,.62,9.47),PI,.0017)
	pipe([Vector3(-2.6,2.46,9.35),Vector3(-1.2,2.46,9.35),Vector3(-.8,2.65,9.35),Vector3(.8,2.65,9.35),Vector3(1.2,2.46,9.35),Vector3(2.6,2.46,9.35)],.045,"cabin_seal")
	for x in [-1.35,1.35]:
		c.slab(Vector3(x,1.15,9.59),Vector2(.50,1.4),.07,.07,"cabin_insert",Vector3(PI*.5,0,0))
		for dx in [-.12,.12]:
			pipe([Vector3(x+dx,.9,9.51),Vector3(x+dx,1.4,9.51)],.018,"service_metal")
			# Open-ended spanner retained by a padded strap, with a socket at its lower end.
			pipe([Vector3(x+dx-.035,1.49,9.51),Vector3(x+dx-.043,1.44,9.51),Vector3(x+dx,1.41,9.51),Vector3(x+dx+.043,1.44,9.51),Vector3(x+dx+.035,1.49,9.51)],.014,"service_metal")
			ship.Art.ring(ship,Vector3(x+dx,.88,9.51),.024,.037,"service_metal",Vector3(PI*.5,0,0))
			c.slab(Vector3(x+dx,1.13,9.475),Vector2(.085,.06),.025,.015,"cabin_accent",Vector3(PI*.5,0,0))
	var route: Label3D=ship.sign_text("04 维修区 / SERVICE\n泵组更换 · 系统诊断",Vector3(0,2.65,7.16),24,Color("a3ccd0"),PI)
	route.pixel_size=.003
	route.name="RouteService";route.set_meta("wayfinding","service")
	pump()
	cold_unit()

func pump() -> void:
	# The original pump interaction envelope stays in place; its machinery is rebuilt.
	c.collision(Vector3(-1.85,.5,8.6),Vector3(.55,1,.7))
	c.form(Vector3(-1.85,0,8.6),[[.04,.55,.7,0,.09],[.18,.53,.66,0,.10],[.73,.43,.58,0,.09]],"cabin_slate")
	c.slab(Vector3(-1.85,.77,8.6),Vector2(.58,.72),.09,.08,"cabin_edge")
	collar(Vector3(-1.85,1.07,8.6),Vector3.UP,.19,.51,"service_metal")
	for y in [.86,.93,1.0,1.07,1.14,1.21]: collar(Vector3(-1.85,y,8.6),Vector3.UP,.215,.026,"cabin_panel")
	collar(Vector3(-1.85,1.36,8.6),Vector3.UP,.23,.17,"coolant_pipe")
	pipe([Vector3(-1.85,1.36,8.6),Vector3(-1.85,1.36,8.05),Vector3(-2.5,1.36,7.9),Vector3(-2.72,2.26,7.8)],.052)
	flange(Vector3(-1.85,1.36,8.23),Vector3.FORWARD,.10)
	pipe([Vector3(-1.85,1.36,8.6),Vector3(-1.85,1.36,9.15),Vector3(-2.5,1.36,9.23)],.052)
	flange(Vector3(-1.85,1.36,8.97),Vector3.BACK,.10)
	# Isolation handwheel changes position when the existing repair sequence isolates power.
	valve=Node3D.new()
	ship.add_child(valve)
	valve.position=Vector3(-1.69,1.36,8.10)
	var old: Array=ship.get_children()
	ship.Art.ring(ship,valve.position,.095,.12,"cabin_accent",Vector3(0,0,PI*.5))
	for angle in [0,PI*.5]:
		var d:=Vector3(0,cos(angle),sin(angle))*.10
		ship.beam(valve.position-d,valve.position+d,.018,"cabin_edge")
	for child in ship.get_children():
		if not child in old: child.reparent(valve,true)
	c.label("C-02 冷却泵\nCOOLANT PUMP",Vector3(-1.55,.59,8.6),PI*.5,.0015)
	# Terminal brackets, separate from the pump and its removable cartridge.
	for side in [-1,1]:
		pipe([Vector3(side*2.03,1.9,8.35),Vector3(side*1.85,1.9,8.35),Vector3(side*1.85,1.80,8.35)],.02,"cabin_edge")

func cold_unit() -> void:
	side_panel(Vector3(-3.025,1.48,4.8),Vector2(1.45,.78),"cabin_seal",-1,.13)
	side_panel(Vector3(-2.945,1.48,4.8),Vector2(1.34,.66),"cabin_ivory",-1,.065)
	for y in [.95,1.05,1.15,1.25]:
		side_panel(Vector3(-2.904,y,4.8),Vector2(.035,.43),"cabin_seal",-1,.015)
	for z in [4.60,5.0]:
		pipe([Vector3(-2.97,2.4,z),Vector3(-2.97,2.18,z),Vector3(-2.94,2.07,z)],.027)
		collar(Vector3(-2.94,2.07,z),Vector3.UP,.044,.09,"cabin_edge")
	c.label("冷链机组\nTHERMAL / 02",Vector3(-2.9,1.78,4.8),PI*.5,.0014)

func sync(d: Dictionary) -> void:
	var isolated: bool=(d.stage=="fault" and int(d.fault_step)>=2) if d.voyage.legacy else (d.voyage.event=="pump" and not d.voyage.resolved and int(d.voyage.step)>=2)
	valve.rotation.x=PI*.25 if isolated else 0.0

