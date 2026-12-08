extends RefCounted
var t: SceneTree

func check(title: String,ok: bool,detail: String="") -> void:
	t.check("cockpit door / "+title,ok,detail)

func export_mesh(tag: String) -> void:
	var rows: Array=[]
	for m in t.game.ship.find_children("*","MeshInstance3D",true,false):
		if not m.is_visible_in_tree() or not m.mesh or not m.layers&1:continue
		var center: Vector3=m.global_transform*m.mesh.get_aabb().get_center()
		if center.z< -5.3 or center.z> -3.7 or absf(center.x)>3.6:continue
		var color:=Color("65706c");var mat: Material=m.material_override
		if mat is ShaderMaterial:
			var tint=mat.get_shader_parameter("tint")
			if tint is Color:color=tint
		elif mat is StandardMaterial3D:color=mat.albedo_color
		for si in m.mesh.get_surface_count():
			var arrays: Array=m.mesh.surface_get_arrays(si);var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
			var ids: PackedInt32Array=arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
			for i in range(0,vertices.size() if ids.is_empty() else ids.size(),3):
				var points: Array=[]
				for j in 3:
					var v: Vector3=m.global_transform*vertices[i+j if ids.is_empty() else ids[i+j]];points.append([v.x,v.y,v.z])
				rows.append([points,[color.r,color.g,color.b]])
	FileAccess.open(t.output_dir.path_join("cockpit-door-"+tag+".json"),FileAccess.WRITE).store_string(JSON.stringify(rows))

func run(harness: SceneTree) -> void:
	t=harness
	var g=t.game;var d: Node3D=g.ship.doors[0]
	d.set_physics_process(false);d.progress=0;d.locked=true;d._physics_process(0)
	await t.frames(2)
	export_mesh("closed")
	g.player.position=Vector3(0,0,-3.5);g.player.test_direction=Vector3.FORWARD
	await t.frames(40);g.player.test_direction=Vector3.ZERO
	check("closed leaf blocks actual player capsule",g.player.position.z> -4.0,str(g.player.position))
	g.player.position=Vector3(0,0,-3.35);await t.frames(2)
	var excluded: Array[RID]=[]
	for leaf in d.panels:
		for body in leaf.find_children("*","StaticBody3D",true,false):excluded.append(body.get_rid())
	var clear:=true;var hits_found: Array=[]
	for tick in 21:
		d.progress=tick/20.0;d._physics_process(0);await t.frames(2)
		for leaf in d.panels:
			var query:=PhysicsShapeQueryParameters3D.new();var shape:=BoxShape3D.new();shape.size=Vector3(.90,2.46,.208)
			query.shape=shape;query.collision_mask=1;query.margin=.001;query.exclude=excluded
			query.transform=leaf.global_transform*Transform3D(Basis.IDENTITY,Vector3(0,1.24,.024))
			var hits: Array=g.get_world_3d().direct_space_state.intersect_shape(query)
			if not hits.is_empty() and hits_found.size()<4:hits_found.append([tick,str(hits[0].collider.get_path()),str(hits[0].collider.global_position)])
			clear=clear and hits.is_empty()
	check("entire opening sweep clears bulkhead skins and header",clear,str(hits_found))
	export_mesh("open")
	var hidden:=true
	for side in [-1,1]:
		for z in [-3.6,-5.1]:
			var hit: Dictionary=g.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(side*1.4,1.2,z),Vector3(side*1.4,1.2,-4.3),1))
			hidden=hidden and not hit.is_empty() and g.ship.get_node("CockpitDoorPockets").is_ancestor_of(hit.collider)
	check("fully open leaves are behind pocket skins from both cabins",hidden)
	check("open central passage stays clear",g.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(0,1.2,-3.6),Vector3(0,1.2,-5.1),1)).is_empty())
	var skin: Array=[]
	for root in g.ship.get_children():
		if not root.get_meta("integrated_shell",false):continue
		for mesh in root.find_children("*","MeshInstance3D",true,false):
			var faces: PackedVector3Array=mesh.mesh.get_faces()
			for i in range(0,faces.size(),3):
				var a: Vector3=mesh.global_transform*faces[i];var b: Vector3=mesh.global_transform*faces[i+1];var c: Vector3=mesh.global_transform*faces[i+2]
				if maxf(a.z,maxf(b.z,c.z))>=-4.6 and minf(a.z,minf(b.z,c.z))<=-4.0:skin.append([a,b,c])
	var inside:=true;var points:=0;var protrusions: Array=[]
	for m in g.ship.get_node("CockpitDoorPockets").find_children("*","MeshInstance3D",true,false):
		for corner in 8:
			var p: Vector3=m.global_transform*m.mesh.get_aabb().get_endpoint(corner)
			if absf(p.x)<.1:continue
			var from:=Vector3(0,p.y,p.z);var dir:=Vector3(signf(p.x),0,0);var distance:=INF
			for tri in skin:
				var hit=Geometry3D.ray_intersects_triangle(from,dir,tri[0],tri[1],tri[2])
				if hit is Vector3:distance=minf(distance,absf(hit.x))
			points+=1
			var valid: bool=distance<INF and absf(p.x)<distance-.005
			if not valid and protrusions.size()<5:protrusions.append([str(p),distance])
			inside=inside and valid
	check("pocket and header outer corners remain behind actual hull skin",inside and points>40,str(protrusions))
	d.locked=false;d.set_physics_process(true)
	await t.route([Vector3(0,0,-5.8),Vector3(0,0,-3.6)],"cockpit door opens and player walks both directions")
