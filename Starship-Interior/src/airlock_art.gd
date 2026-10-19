extends RefCounted
## One pressure-door assembly, using the same coating and scale as the adjacent hull.
## All new skins are non-colliding; the existing sealed frame and moving leaves remain authoritative.
const Surface=preload("res://src/hull_surface.gd")

static func finish(a: RefCounted,parent: Node3D,title: String) -> Node3D:
	# Vertices are authored in the target parent's local space; finish() performs no coordinate conversion.
	a.finish()
	var group: Node3D=a.ship.get_child(a.ship.get_child_count()-1)
	group.name=title
	if parent!=a.ship: group.reparent(parent,false)
	for mesh in group.get_children(): mesh.layers=3
	return group

static func face(x: float,z: float,y: float) -> Vector3:
	# The hull aperture widens toward the freight body, rather than meeting a square facade.
	return Vector3(x+(z+1.12)*(.5/2.24),y,z)

static func ring(a: RefCounted,outer: Array,inner: Array,wear: float=0) -> void:
	for i in 4:
		var j: int=(i+1)%4
		var q: Array=[inner[i],inner[j],outer[j],outer[i]]
		# Metre-scaled ship coordinates keep all four rails on the same texture field.
		var uv: Array=[]
		for p in q: uv.append(Vector2(p.z,p.y))
		a.polygon(q,uv,"blue_dark",wear)

static func fit(ship: Node3D) -> void:
	var a=Surface.new(ship)
	var door: Node3D=ship.doors[1]
	# Primitive meshes have white vertex colours; do not interpret their entire face as exposed wear.
	var backing: ShaderMaterial=a.finishes.blue_dark.duplicate()
	var backing_shader:=Shader.new();backing_shader.code=Surface.COATING.replace("COLOR.r","0.0")
	backing.shader=backing_shader
	for key in ["BoardingJamb-1","BoardingJamb1","BoardingThreshold"]:
		ship.get_node(key).material_override=backing
	for i in 4:
		# Return surfaces have a quieter version of the same coat, not a bright metal tunnel.
		ship.get_node("BoardingReturn"+str(i)).material_override=backing
	# A closed section sits just above the adjacent armour and stays below the roof fold.
	var outer: Array=[Vector2(-1.25,-.23),Vector2(1.25,-.30),Vector2(1.25,2.575),Vector2(-1.25,2.625)]
	var inner: Array=[Vector2(-1.08,-.10),Vector2(1.08,-.17),Vector2(1.08,2.405),Vector2(-1.08,2.455)]
	var lip_outer: Array=[];var lip_inner: Array=[];var front_outer: Array=[];var front_inner: Array=[]
	for i in 4:
		var out_inset: Vector2=outer[i].lerp(inner[i],.10)
		var in_inset: Vector2=inner[i].lerp(outer[i],.10)
		lip_outer.append(face(3.745,outer[i].x,outer[i].y));lip_inner.append(face(3.745,inner[i].x,inner[i].y))
		front_outer.append(face(3.76,out_inset.x,out_inset.y));front_inner.append(face(3.76,in_inset.x,in_inset.y))
	ring(a,front_outer,front_inner)
	ring(a,lip_outer,front_outer,.30)
	ring(a,front_inner,lip_inner,.30)
	for i in 4:
		var j: int=(i+1)%4
		var depth:=Vector3(.085,0,0)
		var outer_wall: Array=[lip_outer[i],lip_outer[j],lip_outer[j]-depth,lip_outer[i]-depth]
		var inner_wall: Array=[lip_inner[i]-depth,lip_inner[j]-depth,lip_inner[j],lip_inner[i]]
		for q in [outer_wall,inner_wall]:
			var uv: Array=[Vector2.ZERO,Vector2(q[0].distance_to(q[1]),0),Vector2(q[0].distance_to(q[1]),.085),Vector2(0,.085)]
			a.polygon(q,uv,"edge")
	# The identifier is printed directly on the upper collar, with no separate stand-off sign.
	# Narrow metal compression strips are inset in the painted frame; no chrome perimeter.
	for side in [-1,1]:
		var z: float=side*.91
		var strip: MeshInstance3D=ship.box(Vector3(3.504,1.35,z),Vector3(.012,2.60,.016),"seal",false)
		strip.material_override=a.finishes.edge;strip.layers=3
		for y in [.42,1.36,2.30]:
			var keeper: MeshInstance3D=ship.box(Vector3(3.51,y,side*1.025),Vector3(.025,.13,.085),"seal",false)
			keeper.material_override=a.finishes.edge;keeper.layers=3
	finish(a,ship,"AirlockCollar")
	for index in 2:
		var leaf: Node3D=door.panels[index]
		# Retain the original door collision body; replace only the generic pale inset and light bar.
		for mesh in leaf.get_children():
			if mesh is MeshInstance3D:
				if mesh.has_meta("airlock_overlap"): continue
				if mesh.material_override in [ship.materials.wall,ship.materials.cyan]:
					leaf.remove_child(mesh);mesh.free()
				else: mesh.material_override=backing
		var skin=Surface.new(ship)
		# These coordinates are leaf-local, then attached with identity transform; no ship-space offset.
		var panel: Array=[Vector3(-.45,.58,.08),Vector3(.45,.58,.08),Vector3(.45,2.67,.08),Vector3(-.45,2.67,.08)]
		skin.plate(panel,Rect2(0,0,1,1),"blue",.038,false)
		var kick: Array=[Vector3(-.45,.08,.08),Vector3(.45,.08,.08),Vector3(.45,.53,.08),Vector3(-.45,.53,.08)]
		skin.plate(kick,Rect2(0,0,1,1),"edge",.034,false)
		# Flush manual-release recess and fine witness marks follow their own moving leaf.
		var at:=Vector2(.77 if index==0 else .12,.43)
		skin.stripe(panel,Rect2(at,Vector2(.11,.12)),.041,"gasket")
		skin.stripe(panel,Rect2(at+Vector2(.03,.025),Vector2(.05,.07)),.042,"steel")
		skin.stripe(panel,Rect2(.11,.12,.78,.014),.041,"mark")
		skin.stripe(panel,Rect2(.11,.15,.17,.009),.041,"caution")
		finish(skin,leaf,"PressureLeafSkin")

static func bridge_landing(ship: Node3D) -> void:
	var a=Surface.new(ship)
	var pad: Array=[Vector3(3.48,.017,.88),Vector3(4.42,.017,.88),Vector3(4.42,.017,-.88),Vector3(3.48,.017,-.88)]
	var edge: Array=a.outline(Rect2(.025,.025,.95,.95),Vector2(.04,.025))
	var inner: Array=a.outline(Rect2(.035,.035,.93,.93),Vector2(.03,.02))
	a.skin(pad,edge,.002,"gasket")
	a.rim(pad,edge,inner,.004,.008,"edge",.2)
	a.skin(pad,inner,.008,"rubber")
	# Drain/traction channels; the outer guide lights are the only approach alignment cue.
	for u in [.18,.36,.54,.72]: a.stripe(pad,Rect2(u,.08,.018,.84),.010,"gasket")
	var group:=finish(a,ship,"BridgeLandingShoe")
	for mesh in group.get_children(): mesh.layers=2
