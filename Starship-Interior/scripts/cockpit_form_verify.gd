extends RefCounted
## Geometry/attachment checks only; run from the approved headless smoke harness.
var t: SceneTree

func check(title: String, ok: bool, detail: String="") -> void:
	t.check("cockpit form / "+title,ok,detail)

func triangles(mesh: MeshInstance3D) -> Array:
	var result: Array=[]
	for surface in mesh.mesh.get_surface_count():
		var data: Array=mesh.mesh.surface_get_arrays(surface)
		var points: PackedVector3Array=data[Mesh.ARRAY_VERTEX]
		var indices: PackedInt32Array=data[Mesh.ARRAY_INDEX] if data[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
		var count: int=points.size() if indices.is_empty() else indices.size()
		for i in range(0,count,3):
			var face: Array=[]
			for j in 3:face.append(mesh.transform*points[i+j if indices.is_empty() else indices[i+j]])
			result.append(face)
	return result

func closed_single_shell(faces: Array) -> bool:
	var edges: Dictionary={};var neighbors: Dictionary={}
	for f in faces:
		if (f[1]-f[0]).cross(f[2]-f[0]).length_squared()<.0000000001:return false
		for i in 3:
			var a: String=str(f[i].snapped(Vector3.ONE*.00001))
			var b: String=str(f[(i+1)%3].snapped(Vector3.ONE*.00001))
			var key: String=a+"/"+b if a<b else b+"/"+a
			if not edges.has(key):edges[key]=[0,0]
			edges[key][0]+=1;edges[key][1]+=1 if a<b else -1
			if not neighbors.has(a):neighbors[a]=[]
			neighbors[a].append(b)
	for e in edges.values():
		if e[0]!=2 or e[1]!=0:return false
	if neighbors.is_empty():return false
	var pending: Array=[neighbors.keys()[0]];var visited: Dictionary={}
	while not pending.is_empty():
		var p: String=pending.pop_back()
		if visited.has(p):continue
		visited[p]=true
		for n in neighbors[p]:
			if not visited.has(n):pending.append(n)
	return visited.size()==neighbors.size()

func first_hit(faces: Array, a: Vector3, b: Vector3) -> Variant:
	var nearest: Variant=null;var distance:=INF
	for f in faces:
		var p=Geometry3D.segment_intersects_triangle(a,b,f[0],f[1],f[2])
		if p is Vector3 and a.distance_squared_to(p)<distance:
			distance=a.distance_squared_to(p);nearest=p
	return nearest

func bearing_interval(faces: Array, x: float, z: float) -> Vector2:
	var top=first_hit(faces,Vector3(x,1.4,z),Vector3(x,.5,z))
	var bottom=first_hit(faces,Vector3(x,.5,z),Vector3(x,1.4,z))
	return Vector2(bottom.y,top.y) if top is Vector3 and bottom is Vector3 else Vector2(INF,-INF)

func run(harness: SceneTree) -> void:
	t=harness
	if DisplayServer.get_name()!="headless" or not "--logic-only" in OS.get_cmdline_user_args():
		check("requires headless logic context",false);return
	var g: Node3D=t.game;var c: Node3D=g.ship.cabin
	var saved: String=FileAccess.get_sha256(g.mission.path);var state: String=JSON.stringify(g.mission.data)
	var parts: Dictionary={};var evidence: Array=[];var triangle_count:=0
	for mesh in c.find_children("*","MeshInstance3D",true,false):
		if not mesh.has_meta("cockpit_structure"):continue
		parts[str(mesh.name)]=mesh
		var faces:=triangles(mesh);triangle_count+=faces.size()
		check(str(mesh.name)+" is a single closed consistently wound solid",closed_single_shell(faces))
		check(str(mesh.name)+" reuses cockpit finish without adding collision",mesh.material_override is ShaderMaterial and mesh.get_meta("cockpit_finish",false) and mesh.find_children("*","CollisionShape3D",true,false).is_empty())
		var bounds: AABB=mesh.transform*mesh.mesh.get_aabb()
		evidence.append({"name":str(mesh.name),"role":mesh.get_meta("cockpit_structure"),"triangles":faces.size(),"bounds_min":[bounds.position.x,bounds.position.y,bounds.position.z],"bounds_max":[bounds.end.x,bounds.end.y,bounds.end.z]})
	check("continuous console and seat structures are present",parts.has("ConsoleBridge") and parts.has("PilotSeatShell") and parts.has("PilotSeatSpine") and parts.has("ConsoleReturnLeft") and parts.has("ConsoleReturnRight"))
	if not parts.has("ConsoleBridge") or not parts.has("PilotSeatShell"):return
	var bridge:=triangles(parts.ConsoleBridge);var shell:=triangles(parts.PilotSeatShell)
	# Sample the actual lower control surfaces, including the bridge-to-wing transition.
	var supported:=true
	for x in [-1.6,-1.3,-1.0,-.7,0.0,.7,1.0,1.3,1.6]:
		var z: float=-8.2 if absf(x)>.8 else -8.43
		var hit=first_hit(bridge,Vector3(x,1.2,z),Vector3(x,.5,z))
		supported=supported and hit is Vector3
		if hit is Vector3:supported=supported and hit.y>=.93 and hit.y<=1.031
	check("control bridge has unbroken bearing surface across both wings",supported)
	# Probe actual insert faces over their usable area, rather than accepting a floating pad
	# merely because a different point on the bridge has the expected height.
	var inserts: Dictionary={};var insert_contacts: Array=[]
	var wrist: MeshInstance3D=null;var pedestal: MeshInstance3D=null
	for mesh in c.find_children("*","MeshInstance3D",true,false):
		if mesh.has_meta("console_insert"):inserts[int(mesh.get_meta("console_insert"))]=mesh
		if mesh.position.is_equal_approx(Vector3(0,.986,-8.03)):wrist=mesh
		if mesh.position.is_equal_approx(Vector3(0,0,-8.45)):pedestal=mesh
	var inserts_present: bool=inserts.has(-1) and inserts.has(0) and inserts.has(1)
	check("central and wing working inserts are present",inserts_present)
	for side in inserts:
		var mesh: MeshInstance3D=inserts[side];var faces:=triangles(mesh)
		var bounds: AABB=mesh.transform*mesh.mesh.get_aabb()
		var seated: bool=closed_single_shell(faces) and bounds.size.y<=.05 and mesh.material_override is ShaderMaterial and mesh.get_meta("cockpit_finish",false)
		var samples: Array=[]
		for u in [.08,.5,.92]:
			for v in [.08,.5,.92]:
				var x: float=lerpf(bounds.position.x,bounds.end.x,u);var z: float=lerpf(bounds.position.z,bounds.end.z,v)
				var pad:=bearing_interval(faces,x,z);var body:=bearing_interval(bridge,x,z)
				var embed: float=body.y-pad.x;var edge: float=pad.y-body.y
				seated=seated and is_finite(pad.x) and is_finite(body.y) and embed>=-.001 and embed<=.02 and edge>=.025 and edge<=.045
				samples.append({"x":x,"z":z,"embed":embed,"exposed_edge":edge})
		check(str(mesh.name)+" is thin and seated on the actual common shell",seated)
		insert_contacts.append({"name":str(mesh.name),"thickness":bounds.size.y,"samples":samples})
	var wrist_supported: bool=wrist!=null and inserts.has(0)
	if wrist_supported:
		var wrist_faces:=triangles(wrist);var center_faces:=triangles(inserts[0])
		for x in [-.28,0.0,.28]:
			var base:=bearing_interval(wrist_faces,x,-8.03);var pad:=bearing_interval(center_faces,x,-8.03)
			wrist_supported=wrist_supported and is_finite(base.x) and is_finite(pad.y) and pad.y>=base.x and pad.y<=base.x+.005
	check("unchanged guarded switch base seats into the central working insert",wrist_supported)
	var pedestal_supported: bool=pedestal!=null
	if pedestal_supported:
		var pedestal_faces:=triangles(pedestal)
		for x in [-.45,0.0,.45]:
			var base:=bearing_interval(pedestal_faces,x,-8.43);var body:=bearing_interval(bridge,x,-8.43)
			pedestal_supported=pedestal_supported and is_finite(base.y) and is_finite(body.x) and base.y>=body.x and base.y<body.y
	check("common shell bears into the existing central pedestal",pedestal_supported)
	var contacts:=true
	for side in [-1,1]:
		var shoulder: MeshInstance3D=parts.ConsoleReturnLeft if side<0 else parts.ConsoleReturnRight
		var f:=triangles(shoulder)
		# At the front, the return shares the wing volume; aft, it shares the side cabinet.
		var front=first_hit(f,Vector3(side*1.78,1.2,-7.69),Vector3(side*1.78,.5,-7.69))
		var rear=first_hit(f,Vector3(side*2.03,1.2,-7.40),Vector3(side*2.03,.5,-7.40))
		contacts=contacts and front is Vector3 and rear is Vector3
	check("formed returns bear into both front wings and side cabinets",contacts)
	var cushions_supported:=true;var cushion_samples:=0
	for mesh in c.find_children("*","MeshInstance3D",true,false):
		if mesh.get_meta("seat_surface","")!="fabric" or mesh.position.y<.7:continue
		var bounds: AABB=mesh.transform*mesh.mesh.get_aabb()
		for dx in [-.12,0.0,.12]:
			var a:=Vector3(dx,mesh.position.y,-7.4);var b:=Vector3(dx,mesh.position.y,-6.6)
			var hit=first_hit(shell,a,b);cushion_samples+=1
			cushions_supported=cushions_supported and hit is Vector3
			if hit is Vector3:
				# Small embed seats the upholstery; a positive gap would leave it floating.
				var gap: float=hit.z-bounds.end.z
				cushions_supported=cushions_supported and gap<=.002 and gap>=-.065
	check("back and head cushions seat against their actual shaped shell",cushions_supported and cushion_samples>=12,"samples="+str(cushion_samples))
	check("new structure keeps modest geometry cost",triangle_count<3500,"triangles="+str(triangle_count))
	check("inspection leaves mission and isolated disk save unchanged",state==JSON.stringify(g.mission.data) and saved==FileAccess.get_sha256(g.mission.path))
	FileAccess.open(t.output_dir.path_join("cockpit-form.json"),FileAccess.WRITE).store_string(JSON.stringify({"parts":evidence,"insert_contacts":insert_contacts,"new_structure_triangles":triangle_count,"gpu_validation":false}))
