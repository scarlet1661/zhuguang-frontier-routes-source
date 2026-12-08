extends RefCounted
## Continuous pressure lining behind the modular cabin panels. The exterior envelope,
## equipment, colliders and door opening remain independent and unchanged.
const Entry=preload("res://src/entry_transition.gd")
const Finish=preload("res://src/ship_finish.gd")

static func apply(s: Node3D) -> void:
	var material: ShaderMaterial=Entry.coating(s.materials.cabin_slate,"47575e",.68)
	var shader:=Shader.new()
	shader.code=Finish.code().replace("render_mode diffuse_burley, specular_schlick_ggx;","render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;")
	material.shader=shader
	var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var front:=-4.28;var aft:=9.82;var x:=3.32;var roof_x:=2.72
	var bottom:=-.08;var shoulder:=2.60;var top:=2.98
	for side in [-1,1]:
		# Preserve the only side opening; the existing airlock return begins at x=3.35.
		var spans: Array=[[front,aft]] if side<0 else [[front,-1.12],[1.12,aft]]
		for span in spans:
			face(st,[Vector3(side*x,bottom,span[0]),Vector3(side*x,bottom,span[1]),Vector3(side*x,shoulder,span[1]),Vector3(side*x,shoulder,span[0])],Vector3(-side,0,0))
			face(st,[Vector3(side*x,shoulder,span[0]),Vector3(side*x,shoulder,span[1]),Vector3(side*roof_x,top,span[1]),Vector3(side*roof_x,top,span[0])],Vector3(-side,-1,0))
	# Lift the airlock header to the existing 2.76m jamb; never cover the door aperture.
	face(st,[Vector3(x,2.76,-1.12),Vector3(x,2.76,1.12),Vector3(roof_x,top,1.12),Vector3(roof_x,top,-1.12)],Vector3(-1,-1,0))
	for z in [-1.12,1.12]:
		face(st,[Vector3(x,shoulder,z),Vector3(x,2.76,z),Vector3(roof_x,top,z)],Vector3(0,0,-signf(z)))
	face(st,[Vector3(-roof_x,top,front),Vector3(roof_x,top,front),Vector3(roof_x,top,aft),Vector3(-roof_x,top,aft)],Vector3.DOWN)
	# One full aft liner closes the upper bulkhead and both sloping roof corners.
	face(st,[Vector3(-x,bottom,aft),Vector3(x,bottom,aft),Vector3(x,shoulder,aft),Vector3(roof_x,top,aft),Vector3(-roof_x,top,aft),Vector3(-x,shoulder,aft)],Vector3.FORWARD)
	# The forward pressure frame already closes the lower wall; leave its passage clear.
	face(st,[Vector3(-x,2.64,front),Vector3(x,2.64,front),Vector3(roof_x,top,front),Vector3(-roof_x,top,front)],Vector3.BACK)
	st.generate_tangents()
	var liner:=MeshInstance3D.new();liner.name="ContinuousPressureLiner";liner.mesh=st.commit()
	liner.layers=1;liner.set_meta("pressure_liner",true)
	s.add_child(liner);Entry.assign(liner,material)
	preload("res://src/interior_envelope.gd").apply(s,material)

static func face(st: SurfaceTool, points: Array, inward: Vector3) -> void:
	if (points[1]-points[0]).cross(points[2]-points[0]).dot(inward)<0:points.reverse()
	for i in range(1,points.size()-1):
		var n: Vector3=(points[i]-points[0]).cross(points[i+1]-points[0]).normalized()
		for j in [0,i+1,i]:
			var p: Vector3=points[j]
			var uv:=Vector2(p.x,p.z) if absf(n.y)>.7 else (Vector2(p.z,p.y) if absf(n.x)>.7 else Vector2(p.x,p.y))
			st.set_normal(n);st.set_uv(uv);st.add_vertex(p)
