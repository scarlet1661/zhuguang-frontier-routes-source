extends RefCounted
## Inner pressure returns join installed linings to their real window and door boundaries.
## These are visible cabin skins only; the existing glass, collision and door motion stay intact.
const Entry=preload("res://src/entry_transition.gd")

static func apply(s: Node3D, material: ShaderMaterial) -> void:
	var windshield: MeshInstance3D=s.get_node_or_null("CanopyWindshield")
	var starboard: MeshInstance3D=s.get_node_or_null("CanopyStarboard")
	var port: MeshInstance3D=s.get_node_or_null("CanopyPort")
	if windshield==null or starboard==null or port==null:
		push_error("Cockpit inner returns require the installed canopy apertures")
		return
	var front: Array=aperture_edge(windshield,true)
	var rear: Array=aperture_edge(windshield,false)
	front.sort_custom(func(a,b):return a.x<b.x)
	rear.sort_custom(func(a,b):return a.x<b.x)
	var floor_y:=-.012
	# The forward deck ends 0.4 m before the windscreen station. Close only that recess.
	var deck:=begin()
	face(deck,[Vector3(-2.30,floor_y,front[0].z),Vector3(2.30,floor_y,front[1].z),Vector3(2.30,floor_y,-8.8),Vector3(-2.30,floor_y,-8.8)],Vector3.UP)
	finish(s,deck,material,"CockpitForwardDeckReturn","forward_deck")
	var sill:=begin();var lower_front: Array=[];var front_folds: Array=[]
	# Unbroken lower side skin: furniture no longer stands in for the pressure boundary.
	for side in [-1,1]:
		var pane: MeshInstance3D=port if side<0 else starboard
		var edge_front: Array=aperture_edge(pane,true);var edge_rear: Array=aperture_edge(pane,false)
		edge_front.sort_custom(func(a,b):return a.y<b.y);edge_rear.sort_custom(func(a,b):return a.y<b.y)
		var low_front: Vector3=edge_front[0];var low_rear: Vector3=edge_rear[0]
		lower_front.append(low_front)
		# Two intersecting planes give a deliberate low chine, not a diagonal in a warped quad.
		# Upper skin: |x|=window_x(z)-.15*(window_y(z)-y); foot panel: |x|=2.30+.70*(y-floor_y).
		var fold_front:=Vector3(low_front.x,(absf(low_front.x)-2.30-.15*low_front.y+.70*floor_y)/.55,low_front.z)
		var fold_rear:=Vector3(low_rear.x,(absf(low_rear.x)-2.30-.15*low_rear.y+.70*floor_y)/.55,low_rear.z)
		fold_front.x=side*(2.30+.70*(fold_front.y-floor_y));fold_rear.x=side*(2.30+.70*(fold_rear.y-floor_y))
		front_folds.append(fold_front)
		face(sill,[Vector3(side*2.30,floor_y,low_front.z),Vector3(side*2.30,floor_y,low_rear.z),fold_rear,fold_front],Vector3(-side,0,0))
		face(sill,[fold_front,fold_rear,low_rear,low_front],Vector3(-side,0,0))
		face(sill,[Vector3(side*2.30,floor_y,-7.55),Vector3(side*2.30,floor_y,-4.60),Vector3(side*2.25,1.045,-4.60),Vector3(side*2.25,1.045,-7.55)],Vector3(-side,0,0))
		# Follow the v69 lining's actual front profile; the other edge lands on the canopy frame.
		var boundary: Array=[Vector3(side*2.30,floor_y,-7.55),Vector3(side*lerpf(2.30,2.25,(fold_rear.y-floor_y)/(1.045-floor_y)),fold_rear.y,-7.55),Vector3(side*2.25,1.045,-7.55),Vector3(side*2.075,1.045,-7.55),Vector3(side*2.075,1.11,-7.55),Vector3(side*2.212,1.27,-7.55),Vector3(side*2.212,1.87,-7.40),Vector3(side*1.99,2.19,-7.13),Vector3(side*1.66,2.4255,-7.05)]
		var mapped: Array=[]
		for p in boundary:
			if p.y<=fold_rear.y:
				mapped.append(Vector3(side*(2.30+.70*(p.y-floor_y)),p.y,low_rear.z))
			elif p.y<=low_rear.y:
				mapped.append(Vector3(low_rear.x-side*.15*(low_rear.y-p.y),p.y,low_rear.z))
			else:mapped.append(low_rear.lerp(edge_rear[1],(p.y-low_rear.y)/(2.4255-low_rear.y)))
		var cheeks:=begin()
		for i in range(boundary.size()-1):
			if absf(boundary[i].y-1.27)<.0001:
				# The broad reveal is planar. Narrow side/top folds meet the existing wall cove.
				var corner: Vector3=boundary[i]+Vector3(side*.15*(boundary[i+1].y-boundary[i].y),boundary[i+1].y-boundary[i].y,0)
				face(cheeks,[boundary[i],mapped[i],mapped[i+1],corner],Vector3(-side,0,0))
				face(cheeks,[boundary[i],corner,boundary[i+1]],Vector3(-side,0,0))
				face(cheeks,[corner,mapped[i+1],boundary[i+1]],Vector3.DOWN)
			else:face(cheeks,[boundary[i],mapped[i],mapped[i+1],boundary[i+1]],Vector3(-side,0,0))
		# Close only the aperture-end wedge; keep the established broad cheek triangles intact.
		for i in range(boundary.size()-1):
			if boundary[i].y<low_rear.y and boundary[i+1].y>low_rear.y:
				face(cheeks,[mapped[i],low_rear,mapped[i+1]],Vector3.FORWARD)
		for i in boundary.size():
			if absf(boundary[i].y-1.27)<.0001:
				corner_lap(cheeks,mapped[i],low_rear,boundary[i]-mapped[i],side)
				break
		finish(s,cheeks,material,"CockpitWindowReturnLeft" if side<0 else "CockpitWindowReturnRight","window_side_return")
	# A low breast panel meets the original forward frame, entirely below the glazing.
	face(sill,[Vector3(-2.30,floor_y,front[0].z),Vector3(2.30,floor_y,front[1].z),front_folds[1],lower_front[1],front[1],front[0],lower_front[0],front_folds[0]],Vector3.BACK)
	finish(s,sill,material,"CockpitLowerPressureSkin","lower_pressure_skin")
	var brow:=begin()
	face(brow,[rear[0],rear[1],Vector3(1.10,2.4255,-7.47),Vector3(-1.10,2.4255,-7.47)],Vector3.DOWN)
	for side in [-1,1]:
		var window_corner: Vector3=rear[0] if side<0 else rear[1]
		face(brow,[window_corner,Vector3(side*1.66,2.4255,-7.05),Vector3(side*1.10,2.4255,-7.47)],Vector3.DOWN)
	finish(s,brow,material,"CockpitUpperWindowReturn","window_top_return")
	# Short rear collar ends inside the static pocket/header, ahead of the leaf envelope.
	var profile: Array=[Vector2(2.30,floor_y),Vector2(2.25,1.045),Vector2(2.075,1.045),Vector2(2.075,1.11),Vector2(2.212,1.27),Vector2(2.212,1.87),Vector2(1.99,2.19),Vector2(1.64,2.4255)]
	var loop: Array=[]
	for p in profile:loop.append(Vector3(p.x,p.y,-4.60))
	for i in range(profile.size()-1,-1,-1):loop.append(Vector3(-profile[i].x,profile[i].y,-4.60))
	var collar:=begin()
	for i in loop.size():
		var j: int=(i+1)%loop.size();var a: Vector3=loop[i];var b: Vector3=loop[j]
		var c:=Vector3(b.x,b.y+.0745*clampf((b.y-1.87)/.5555,0,1),-4.50)
		var d:=Vector3(a.x,a.y+.0745*clampf((a.y-1.87)/.5555,0,1),-4.50)
		face(collar,[a,b,c,d],Vector3(-((a+b)*.5).x,1.3-((a+b)*.5).y,0))
	# The 60 mm center seam is backed 32.5 mm above the headliner undersides.
	# Close its aft end vertically so the raised backing also meets this rear collar.
	face(collar,[Vector3(-.03,2.4255,-4.60),Vector3(.03,2.4255,-4.60),Vector3(.03,2.46,-4.60),Vector3(-.03,2.46,-4.60)],Vector3.FORWARD)
	finish(s,collar,material,"CockpitRearPressureReturn","rear_static_return")

static func corner_lap(st: SurfaceTool, start: Vector3, end: Vector3, direction: Vector3, side: int) -> void:
	# A closed edge fold seats in the existing return and clears the formed shell's inner thickness.
	var run: Vector3=direction*(.020/direction.z)
	var inward: Vector3=run.cross(end-start).normalized()
	if inward.x*side>0:inward=-inward
	var rings: Array=[];var center:=Vector3.ZERO
	for seat in [start,end]:
		var ring: Array=[seat-inward*.001,seat+run-inward*.001,seat+run+inward*.016,seat+inward*.016]
		rings.append(ring)
		for p in ring:center+=p*.125
	face(st,rings[0].duplicate(),start-end);face(st,rings[1].duplicate(),end-start)
	for i in 4:
		var j: int=(i+1)%4
		var quad: Array=[rings[0][i],rings[0][j],rings[1][j],rings[1][i]]
		face(st,quad,(quad[0]+quad[1]+quad[2]+quad[3])*.25-center)

static func aperture_edge(pane: MeshInstance3D, front: bool) -> Array:
	var points: Array=pane.get_meta("aperture")
	var z: float=points[0].z
	for p in points:z=minf(z,p.z) if front else maxf(z,p.z)
	var edge: Array=[]
	for p in points:
		if absf(p.z-z)<.0001:edge.append(p)
	return edge

static func begin() -> SurfaceTool:
	var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
	return st

static func face(st: SurfaceTool, points: Array, inward: Vector3) -> void:
	var n:=Vector3.ZERO
	for i in range(1,points.size()-1):n+=(points[i]-points[0]).cross(points[i+1]-points[0])
	if n.dot(inward)<0:points.reverse()
	for i in range(1,points.size()-1):
		var normal: Vector3=(points[i]-points[0]).cross(points[i+1]-points[0]).normalized()
		if normal.length_squared()<.5:continue
		for j in [0,i+1,i]:
			var p: Vector3=points[j]
			var uv:=Vector2(p.x,p.z) if absf(normal.y)>.7 else (Vector2(p.z,p.y) if absf(normal.x)>.7 else Vector2(p.x,p.y))
			st.set_normal(normal);st.set_uv(uv);st.add_vertex(p)

static func finish(s: Node3D, st: SurfaceTool, material: ShaderMaterial, id: String, role: String) -> void:
	st.generate_tangents()
	var mesh:=MeshInstance3D.new();mesh.name=id;mesh.mesh=st.commit();mesh.layers=1
	mesh.set_meta("interior_envelope",true);mesh.set_meta("enclosure_role",role)
	s.add_child(mesh);Entry.assign(mesh,material)
