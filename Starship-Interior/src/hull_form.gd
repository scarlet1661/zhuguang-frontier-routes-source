extends RefCounted
## Geometric edge breaks for the load-bearing shell, shared by backing and finish.
## Window and boarding boundaries remain at their authored coordinates.
var faces: Array = []
var edges: Dictionary = {}
var corners: Dictionary = {}
var lookup: Dictionary = {}

func point_key(p: Vector3) -> String:
	return "%.4f,%.4f,%.4f" % [p.x,p.y,p.z]

func edge_key(a: Vector3, b: Vector3) -> String:
	var ka:=point_key(a);var kb:=point_key(b)
	return ka+"/"+kb if ka<kb else kb+"/"+ka

func face_key(q: Array) -> String:
	var keys: Array=[]
	for p in q: keys.append(point_key(p))
	keys.sort()
	return ";".join(keys)

func add(q: Array, material: String, fixed: bool=false, coat: String="blue") -> void:
	var id:=faces.size()
	var n: Vector3=((q[1]-q[0]).cross(q[3]-q[0])+(q[2]-q[3]).cross(q[2]-q[1])).normalized()
	faces.append({"q":q,"material":material,"coat":coat,"fixed":fixed,"normal":n,"inset":[],"widths":[0.0,0.0,0.0,0.0]})
	for i in 4:
		var key:=edge_key(q[i],q[(i+1)%4])
		if not edges.has(key): edges[key]=[]
		edges[key].append(Vector2i(id,i))

func build(s: Node3D, finish: RefCounted) -> void:
	# A fixed pane fixes its corner vertices in every incident face, not just the
	# bevel width across its own edges. Otherwise adjacent folds cut behind the pane
	# and expose the pressure lining through a crossed, non-planar corner closure.
	var window_corners: Dictionary={}
	for f in faces:
		if f.material=="window":
			for p in f.q:window_corners[point_key(p)]=true
	for pair in edges.values():
		if pair.size()!=2: continue # Door, nose cap and aft cap are intentional boundaries.
		var a: Dictionary=faces[pair[0].x];var b: Dictionary=faces[pair[1].x]
		if a.fixed or b.fixed: continue
		var mid: Vector3=(a.q[pair[0].y]+a.q[(pair[0].y+1)%4])*.5
		var bend:=acos(clampf(a.normal.dot(b.normal),-1,1))
		# Small edge breaks above occupied rooms; broad forged shoulders outside them.
		var width:=lerpf(.025,.36,smoothstep(1.5,5.0,mid.z))*smoothstep(.04,.55,bend)
		# One planar 70 mm edge break in the command transition; no rounded subdivision.
		# Authored window edges remain fixed via the guard above.
		if mid.z< -1.12:width=.07*smoothstep(.04,.55,bend)
		# Broad shoulders turn gradually in plan as well as across the roof.
		if absf(a.q[pair[0].y].z-a.q[(pair[0].y+1)%4].z)<.01 and mid.z>3:
			width=minf(.60,width*1.65)
		a.widths[pair[0].y]=width;b.widths[pair[1].y]=width
	for f in faces:
		var q: Array=f.q
		for i in 4:
			var prev: Vector3=q[(i+3)%4]-q[i];var next: Vector3=q[(i+1)%4]-q[i]
			var across_next:=width_at(f.widths[i],q[i],q[(i+1)%4])
			var across_prev:=width_at(f.widths[(i+3)%4],q[i],q[(i+3)%4])
			var p: Vector3=q[i]+prev.normalized()*minf(across_next,prev.length()*.22)+next.normalized()*minf(across_prev,next.length()*.22)
			if window_corners.has(point_key(q[i])):p=q[i]
			f.inset.append(p)
			var key:=point_key(q[i])
			if not corners.has(key): corners[key]={"points":[],"normal":Vector3.ZERO,"coats":[]}
			var item: Dictionary=corners[key]
			if not item.points.has(p): item.points.append(p)
			item.normal+=f.normal
			if not item.coats.has(f.coat):item.coats.append(f.coat)
		lookup[face_key(q)]=f.inset
		# Canopy glass is seated inside its formed reveal, not a full pane behind paint.
		if f.material!="window":
			var backing: MeshInstance3D=s.quad(f.inset,f.material)
			backing.set_meta("pressure_shell_surface",true)
	# Edge strips and corner closures meet the same inset vertices exactly.
	for pair in edges.values():
		if pair.size()!=2: continue
		var a: Dictionary=faces[pair[0].x];var b: Dictionary=faces[pair[1].x]
		var i: int=pair[0].y;var j: int=pair[1].y
		var points: Array=[a.inset[i],a.inset[(i+1)%4]]
		if a.q[i].is_equal_approx(b.q[j]): points.append_array([b.inset[(j+1)%4],b.inset[j]])
		else: points.append_array([b.inset[j],b.inset[(j+1)%4]])
		var coat: String=a.coat if a.coat==b.coat else "blue"
		if (points[0].z+points[1].z)*.5< -1.12 and a.coat!=b.coat and "chalk" in [a.coat,b.coat]:coat="transition"
		paint_join(finish,points,a.normal+b.normal,coat)
	for corner in corners.values():
		if corner.points.size()<3: continue
		var center:=Vector3.ZERO
		for p in corner.points: center+=p
		center/=corner.points.size()
		var n: Vector3=corner.normal.normalized()
		var u: Vector3=(corner.points[0]-center).normalized();var v:=n.cross(u)
		corner.points.sort_custom(func(a: Vector3,b: Vector3): return atan2((a-center).dot(v),(a-center).dot(u))<atan2((b-center).dot(v),(b-center).dot(u)))
		var coat: String="blue"
		if center.z< -1.12 and "chalk" in corner.coats:
			coat="chalk" if corner.coats.size()==1 else "transition"
		paint_join(finish,corner.points,n,coat)
	s.set_meta("formed_shell",true)

func paint_join(finish: RefCounted, points: Array, outward: Vector3, coat: String="blue") -> void:
	# Area-weighted polygon normal also works when the first triangle collapses at
	# a fixed window boundary. It uses the exact triangulation emitted below.
	var n:=Vector3.ZERO;var center:=Vector3.ZERO
	for p in points:center+=p
	center/=points.size()
	for i in range(1,points.size()-1):n+=(points[i]-points[0]).cross(points[i+1]-points[0])
	if n.length_squared()<.000000000001:return
	if n.dot(outward)<0: points.reverse()
	var uv: Array=[]
	for p in points: uv.append(Vector2(p.x+p.z,p.y+p.z*.2))
	finish.polygon(points,uv,coat,.04)
	# Inset backing quads stop at the bevel. An outward-only join otherwise leaves
	# a real see-through slit from the cabin along every affected edge/corner.
	var inside: String=("inner_hull" if coat=="chalk" else "inner_navy") if center.z< -4.35 else "inner_shell"
	for i in range(1,points.size()-1):
		finish.triangle([points[0],points[i+1],points[i]],[uv[0],uv[i+1],uv[i]],inside,0)

func inset(q: Array) -> Array:
	return lookup.get(face_key(q),q)

func width_at(width: float, at: Vector3, other: Vector3) -> float:
	# Both incident faces sample the same endpoint, so the flat longitudinal fold
	# narrows from 70 to 25 mm over the existing command-to-cargo panel, not at a collar.
	if absf(at.z-other.z)>.1 and (at.z+other.z)*.5< -1.12:
		return width*lerpf(1.0,.025/.07,clampf((at.z+4.35)/3.24,0,1))
	return width

func boundary_loop(ring: Array) -> Array:
	# Walk the actual formed face ends. Each original corner now has two endpoints
	# joined by a planar fold; retaining the old 8-point cap would overhang that fold.
	var result: Array=[]
	for i in ring.size():
		var a: Vector3=ring[i];var b: Vector3=ring[(i+1)%ring.size()]
		var pair: Array=edges.get(edge_key(a,b),[])
		if pair.size()!=1:
			push_error("Formed bow boundary must have one incident face per rim edge")
		assert(pair.size()==1)
		if pair.size()!=1:return []
		var f: Dictionary=faces[pair[0].x]
		var k: int=pair[0].y
		var ends: Array=[f.inset[k],f.inset[(k+1)%4]]
		if not f.q[k].is_equal_approx(a):ends.reverse()
		for p in ends:
			if result.is_empty() or not result.back().is_equal_approx(p):result.append(p)
	if result.size()>1 and result.front().is_equal_approx(result.back()):result.pop_back()
	return result
