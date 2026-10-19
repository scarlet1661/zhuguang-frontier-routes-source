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
	FileAccess.open(t.output_dir.path_join("cockpit-form.json"),FileAccess.WRITE).store_string(JSON.stringify({"parts":evidence,"new_structure_triangles":triangle_count,"gpu_validation":false}))
