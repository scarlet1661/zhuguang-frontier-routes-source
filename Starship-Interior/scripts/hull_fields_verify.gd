extends RefCounted
var faces: Array=[]

func roof_y(x: float, z: float) -> float:
	var nearest:=-INF
	for f in faces:
		var hit=Geometry3D.segment_intersects_triangle(Vector3(x,4.5,z),Vector3(x,2,z),f[0],f[1],f[2])
		if hit is Vector3:nearest=maxf(nearest,hit.y)
	return nearest

func run(t: SceneTree) -> void:
	var exporter=preload("res://scripts/boarding_animation_export.gd").new()
	var exterior: Array=[]
	for mesh in t.game.ship.find_children("*","MeshInstance3D",true,false):
		if not mesh.mesh or not mesh.is_visible_in_tree() or not mesh.layers&2:continue
		var center: Vector3=mesh.global_transform*mesh.mesh.get_aabb().get_center()
		if center.y> -1.3 and center.y<5 and absf(center.x)<8 and absf(center.z)<13:exterior.append_array(exporter.triangles(mesh))
		if mesh.get_parent().name!="HullArmor":continue
		var vertices: PackedVector3Array=mesh.mesh.get_faces()
		for i in range(0,vertices.size(),3):
			if minf(vertices[i].y,minf(vertices[i+1].y,vertices[i+2].y))>2.3:
				faces.append([mesh.to_global(vertices[i]),mesh.to_global(vertices[i+1]),mesh.to_global(vertices[i+2])])
	FileAccess.open(t.output_dir.path_join("hull-preview.json"),FileAccess.WRITE).store_string(JSON.stringify({"triangles":exterior}))
	var continuous:=true;var minimum_step:=INF;var largest_step:=0.0
	for z in [-1.11,1.11,2.8,5.5,8.2,9.85]:
		for x in [-1.2,0.0,1.2]:
			var a:=roof_y(x,z-.001);var b:=roof_y(x,z+.001)
			continuous=continuous and is_finite(a) and is_finite(b)
			largest_step=maxf(largest_step,absf(a-b))
			minimum_step=minf(minimum_step,roof_y(x,z))
	t.check("formed roof has no open or stepped cross-section joints",continuous and largest_step<.003 and minimum_step>3,"largest joint step "+str(largest_step))
	var depth:=roof_y(1.2,5.5)-roof_y(0,5.5)
	t.check("roof has a real shallow service channel between broad lands",depth>.05 and depth<.085,"depth "+str(depth))
	t.check("roof remains within 15 cm of original crown",roof_y(1.2,5.5)<3.93 and roof_y(1.2,5.5)>3.88)
	t.check("existing grouped jet throats remain open and supported",preload("res://scripts/cargo_bays_verify.gd").new().nozzle_walls(t.game))
	audit_socket_contact(t)

func audit_socket_contact(t: SceneTree) -> void:
	var shell: Array=[];var actual_vertices: Dictionary={}
	for mesh in t.game.ship.find_children("*","MeshInstance3D",true,false):
		if mesh.get_parent().name!="HullArmor" and not mesh.get_meta("pressure_shell_surface",false):continue
		var v: PackedVector3Array=mesh.mesh.get_faces()
		for i in range(0,v.size(),3):shell.append([mesh.transform*v[i],mesh.transform*v[i+1],mesh.transform*v[i+2]])
	for mesh in t.game.ship.get_node("ManeuverBanks").get_children():
		if mesh is MeshInstance3D:
			for v in mesh.mesh.get_faces():actual_vertices[(mesh.transform*v).snapped(Vector3.ONE*.0001)]=true
	var found:=true;var hits:=0;var worst_gap:=0.0;var worst_burial:=0.0
	for bank in t.game.ship.get_meta("jet_socket_seats",[]):
		var candidates: Array=[]
		for f in shell:
			if maxf(f[0].z,maxf(f[1].z,f[2].z))<bank.center.z-1.3 or minf(f[0].z,minf(f[1].z,f[2].z))>bank.center.z+1.3:continue
			if -(f[1]-f[0]).cross(f[2]-f[0]).normalized().dot(bank.normal)>.15:candidates.append(f)
		for i in bank.roots.size():
			found=found and actual_vertices.has(bank.roots[i].snapped(Vector3.ONE*.0001))
			for fraction in [0.0,.25,.5,.75]:
				var p: Vector3=bank.roots[i].lerp(bank.roots[(i+1)%bank.roots.size()],fraction)
				var origin: Vector3=p+bank.normal*.20;var distance:=INF
				for f in candidates:
					var hit=Geometry3D.segment_intersects_triangle(origin,p-bank.normal*.30,f[0],f[1],f[2])
					if hit is Vector3:distance=minf(distance,origin.distance_to(hit))
				if is_finite(distance):
					hits+=1;worst_gap=maxf(worst_gap,distance-.20);worst_burial=maxf(worst_burial,.20-distance)
	t.check("jet socket return vertices are emitted into actual mesh",found and actual_vertices.size()>0)
	t.check("jet sockets seat against bent main shell along entire perimeter",hits==1024 and worst_gap<.008 and worst_burial<.12,"samples "+str(hits)+"; gap "+str(worst_gap)+"; buried mounting lap "+str(worst_burial))
	var radiator_hits:=0;var radiator_probes:=0;var seam_error:=0.0
	for probe in t.game.ship.get_meta("radiator_seams",[]):
		var q: Array=probe.q
		var n: Vector3=((q[1]-q[0]).cross(q[3]-q[0])+(q[2]-q[3]).cross(q[2]-q[1])).normalized()
		for edge in [probe.area.position.x,probe.area.end.x]:
			for dv in [-.015,-.005,.005,.015]:
				for du in [-.002,0.0,.002]:
					radiator_probes+=1
					var uv:=Vector2(edge+du,edge+dv)
					var base: Vector3=q[0]+(q[1]-q[0])*uv.x+(q[2]-q[1])*uv.y if uv.x>=uv.y else q[0]+(q[2]-q[3])*uv.x+(q[3]-q[0])*uv.y
					var expected: Vector3=base+n*(.32*.24)
					var origin: Vector3=expected+n*.03;var nearest:=INF
					for f in shell:
						var hit=Geometry3D.segment_intersects_triangle(origin,expected-n*.03,f[0],f[1],f[2])
						if hit is Vector3:nearest=minf(nearest,origin.distance_to(hit))
					if is_finite(nearest):radiator_hits+=1;seam_error=maxf(seam_error,absf(nearest-.03))
	t.check("radiator diagonal returns meet cassette skins without exposed backing",radiator_probes==96 and radiator_hits==96 and seam_error<.003,"hits "+str(radiator_hits)+"/"+str(radiator_probes)+"; deviation "+str(seam_error))
