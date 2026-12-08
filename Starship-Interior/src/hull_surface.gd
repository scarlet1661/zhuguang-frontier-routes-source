extends RefCounted
## Replaceable armor follows the pressure hull, including its original triangle diagonal.
## Geometry is batched by finish: small seams/bolts do not add hundreds of draw calls.
var streams: Dictionary = {}
var finishes: Dictionary = {}
var ship: Node3D
var plate_count := 0
var integrated_shell := false
var form: RefCounted
var corner_planes: Array=[] # Plate-local height ceilings in (u, v, height), never shared with glazing.
const CanopyFinish=preload("res://src/canopy_finish.gd")

func integrate() -> void:
	integrated_shell=true
	# Tight, painted joints sit on a continuous structural shell; no exposed black moat.
	finishes.gasket.albedo_color=Color("35464e")
	finishes.edge.albedo_color=Color("536168")
	finishes.edge.metallic=.35
	finishes.edge.roughness=.68
	# One restrained exterior palette; non-integrated cabin/airlock materials keep their finish.
	for entry in [["blue","56656a",.65],["blue_dark","46575e",.68],["chalk","78888a",.72],["orange","926b46",.67]]:
		finishes[entry[0]].set_shader_parameter("paint",Color(entry[1]))
		finishes[entry[0]].set_shader_parameter("base_roughness",entry[2])
		finishes[entry[0]].set_shader_parameter("exterior_finish",true)
	# A narrow pressed fold bridges adjacent paint families without a dark collar.
	finishes["transition"]=finishes.blue.duplicate()
	finishes.transition.set_shader_parameter("paint",Color("56656a").lerp(Color("78888a"),.5))
	finishes.transition.set_shader_parameter("base_roughness",.685)
	finishes.steel.albedo_color=Color("687579")
	finishes.steel.metallic=.78
	finishes.steel.roughness=.58
	# The recessed face is painted structure; only the thin bonded joint is elastomer.
	finishes["canopy_inner"]=finishes.blue_dark.duplicate()
	finishes.canopy_inner.set_shader_parameter("paint",Color("405056"))
	finishes.canopy_inner.set_shader_parameter("base_roughness",.72)
	finishes["canopy_seal"]=finishes.rubber.duplicate()
	finishes.canopy_seal.albedo_color=Color("202e32")
	finishes.canopy_seal.metallic=0.0
	finishes.canopy_seal.roughness=.84
	# Bevel backing follows the adjacent original interior panel instead of tracing
	# every light cheek panel with the darker canopy-frame colour.
	finishes["inner_hull"]=ship.materials.hull.duplicate()
	finishes["inner_navy"]=ship.materials.navy.duplicate()
	finishes["inner_shell"]=ship.materials.shell_backing.duplicate()

const COATING = """
shader_type spatial;
uniform vec4 paint : source_color = vec4(.3,.4,.45,1.0);
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rough_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D paint_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float base_roughness = .72;
uniform bool exterior_finish = false;
float hash21(vec2 p) { return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
float noise2(vec2 p) {
 vec2 i=floor(p); vec2 f=fract(p); f=f*f*(3.0-2.0*f);
 return mix(mix(hash21(i),hash21(i+vec2(1,0)),f.x),
 mix(hash21(i+vec2(0,1)),hash21(i+vec2(1,1)),f.x),f.y);
}
void fragment() {
 float mottling=noise2(UV*4.5);
 float micro=texture(rough_tex,UV*.65).r;
 float scuff=COLOR.r*smoothstep(.5,.83,noise2(UV*40.0));
 float patina=dot(texture(paint_tex,UV*.65).rgb,vec3(.2126,.7152,.0722));
 float grime=smoothstep(.45,.85,noise2(UV*8.0))*smoothstep(.35,.8,micro);
 vec3 coat=paint.rgb*COLOR.g*(.91+.12*mottling)*(.88+patina*.85);
 ALBEDO=mix(coat,vec3(.24,.28,.29),scuff*.28)*(1.0-grime*.16);
 METALLIC=mix(.0,.85,scuff);
 ROUGHNESS=clamp(base_roughness+(micro-.5)*.22-scuff*.14,.35,.82);
 NORMAL_MAP=texture(normal_tex,UV*.65).rgb;
 NORMAL_MAP_DEPTH=.16;
 if (exterior_finish) {
  // Paint stays dielectric; only sparse exposed edge chips reveal the underlying alloy.
  float exposed=smoothstep(.12,.22,scuff);
  coat=paint.rgb*COLOR.g*(.97+.06*mottling)*(.97+.06*patina);
  ALBEDO=mix(coat,vec3(.28,.31,.32),exposed*.75)*(1.0-grime*.07);
  METALLIC=mix(.02,.78,exposed);
  ROUGHNESS=clamp(base_roughness+(micro-.5)*.12-exposed*.16,.42,.80);
  NORMAL_MAP_DEPTH=.075;
 }
}
"""

func _init(s: Node3D) -> void:
	ship=s
	var shader:=Shader.new()
	shader.code=COATING
	for entry in [["blue","53656c",.52],["blue_dark","3e515a",.58],["chalk","a4aaa4",.62],["orange","a06a3c",.57]]:
		var mat:=ShaderMaterial.new()
		mat.shader=shader
		mat.set_shader_parameter("paint",Color(entry[1]))
		mat.set_shader_parameter("base_roughness",entry[2])
		mat.set_shader_parameter("normal_tex",s.materials.hull.normal_texture)
		mat.set_shader_parameter("rough_tex",s.materials.navy.roughness_texture)
		mat.set_shader_parameter("paint_tex",s.materials.navy.albedo_texture)
		finishes[entry[0]]=mat
	for entry in [["gasket","111a21",.1,.9],["edge","485459",.65,.6],["steel","7d8989",.8,.48],["rubber","18262c",.12,.87],["mark","c9c6ad",.12,.85],["caution","bf8745",.12,.83]]:
		var mat:=StandardMaterial3D.new()
		mat.albedo_color=Color(entry[1])
		mat.metallic=entry[2]
		mat.roughness=entry[3]
		finishes[entry[0]]=mat

func stream(key: String) -> SurfaceTool:
	if not streams.has(key):
		var st:=SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		streams[key]=st
	return streams[key]

func triangle(points: Array, uvs: Array, mat: String, wear: float=0, shade: float=1) -> void:
	var st:=stream(mat)
	var normal: Vector3=(points[1]-points[0]).cross(points[2]-points[0]).normalized()
	if normal.length_squared()<.5: return
	for i in [0,2,1]:
		st.set_normal(normal)
		st.set_uv(uvs[i])
		st.set_color(Color(wear,shade,0,1))
		st.add_vertex(points[i])

func polygon(points: Array, uvs: Array, mat: String, wear: float=0, shade: float=1) -> void:
	for i in range(1,points.size()-1):
		triangle([points[0],points[i],points[i+1]],[uvs[0],uvs[i],uvs[i+1]],mat,wear,shade)

func normal(q: Array, p: Vector2) -> Vector3:
	if p.x>=p.y: return (q[1]-q[0]).cross(q[2]-q[1]).normalized()
	return (q[2]-q[3]).cross(q[3]-q[0]).normalized()

func surface(q: Array, p: Vector2, height: float, start_height: float=-1.0) -> Vector3:
	var base: Vector3
	if p.x>=p.y: base=q[0]+(q[1]-q[0])*p.x+(q[2]-q[1])*p.y
	else: base=q[0]+(q[2]-q[3])*p.x+(q[3]-q[0])*p.y
	# A shared offset normal avoids cracks at a warped quad's diagonal.
	var n: Vector3=((q[1]-q[0]).cross(q[3]-q[0])+(q[2]-q[3]).cross(q[2]-q[1])).normalized()
	if start_height<0: return base+n*height*(.24 if integrated_shell else 1.0)
	var lift:=height if start_height<0 or start_height==height else lerpf(start_height,height,p.y)
	return base+n*lift*(.24 if integrated_shell else 1.0)

func uv_scale(q: Array) -> Vector2:
	return Vector2((q[0].distance_to(q[1])+q[3].distance_to(q[2]))*.5,(q[0].distance_to(q[3])+q[1].distance_to(q[2]))*.5)

func outline(rect: Rect2, cut: Vector2) -> Array:
	var a:=rect.position
	var b:=rect.end
	return [Vector2(a.x+cut.x,a.y),Vector2(b.x-cut.x,a.y),Vector2(b.x,a.y+cut.y),Vector2(b.x,b.y-cut.y),Vector2(b.x-cut.x,b.y),Vector2(a.x+cut.x,b.y),Vector2(a.x,b.y-cut.y),Vector2(a.x,a.y+cut.y)]

func clipped(poly: Array, positive: bool) -> Array:
	var result: Array=[]
	for i in poly.size():
		var a: Vector2=poly[i]
		var b: Vector2=poly[(i+1)%poly.size()]
		var da: float=(a.x-a.y)*(1 if positive else -1)
		var db: float=(b.x-b.y)*(1 if positive else -1)
		if da>=0: result.append(a)
		if (da>0 and db<0) or (da<0 and db>0): result.append(a.lerp(b,da/(da-db)))
	return result

func skin(q: Array, poly: Array, height: float, mat: String, wear: float=0, shade: float=1, start_height: float=-1.0) -> void:
	var scale_uv:=uv_scale(q)
	for side in [true,false]:
		var part:=clipped(poly,side)
		if part.size()<3: continue
		var pts: Array=[]
		var uv: Array=[]
		if not corner_planes.is_empty():
			var profile: Array=[]
			for p in part:profile.append(Vector3(p.x,p.y,height if start_height<0 else lerpf(start_height,height,p.y)))
			corner_patch(q,profile,mat,wear,shade)
			continue
		for p in part:
			pts.append(surface(q,p,height,start_height))
			uv.append(p*scale_uv)
		polygon(pts,uv,mat,wear,shade)

func rim(q: Array, lower: Array, upper: Array, low: float, high: float, mat: String, wear: float, low_start: float=-1.0, high_start: float=-1.0) -> void:
	if not corner_planes.is_empty():
		var lows: Array=[];var highs: Array=[]
		for p in lower:lows.append(low if low_start<0 else lerpf(low_start,low,p.y))
		for p in upper:highs.append(high if high_start<0 else lerpf(high_start,high,p.y))
		lap_band(q,lower,upper,lows,highs,mat,wear)
		return
	var scale_uv:=uv_scale(q)
	for i in lower.size():
		var j: int=(i+1)%lower.size()
		var pts: Array=[surface(q,lower[i],low,low_start),surface(q,lower[j],low,low_start),surface(q,upper[j],high,high_start),surface(q,upper[i],high,high_start)]
		polygon(pts,[lower[i]*scale_uv,lower[j]*scale_uv,upper[j]*scale_uv,upper[i]*scale_uv],mat,wear)

func bolt(q: Array, at: Vector2, height: float) -> void:
	var n:=normal(q,at)
	var u: Vector3=(q[1]-q[0]).normalized()
	var v:=n.cross(u).normalized()
	var center:=surface(q,at,height)
	var pts: Array=[]
	var uv: Array=[]
	for i in 6:
		var a: float=i*TAU/6
		pts.append(center+(u*cos(a)+v*sin(a))*.025)
		uv.append(Vector2(cos(a),sin(a))*.025)
	polygon(pts,uv,"steel")
	polygon([center-u*.014-v*.004+n*.001,center+u*.014-v*.004+n*.001,center+u*.014+v*.004+n*.001,center-u*.014+v*.004+n*.001],[Vector2.ZERO,Vector2.RIGHT,Vector2.ONE,Vector2.DOWN],"gasket")

func plate(q: Array, area: Rect2, mat: String, height: float=.075, bolts: bool=true, start_height: float=-1.0, window_edge: int=-1, corner_returns: Array=[]) -> void:
	# A long command skin can meet the low window surround and taller cargo skin without a step.
	assert(start_height<0 or not bolts)
	assert(window_edge<0 or (integrated_shell and not bolts))
	assert(corner_returns.is_empty() or (integrated_shell and not bolts))
	assert(corner_planes.is_empty())
	var start:=height if start_height<0 else start_height
	var size_uv:=uv_scale(q)
	var center:=Vector3.ZERO
	for point in q:center+=point*.25
	var pressed_front:=integrated_shell and center.z< -1.11 and not bolts and area.size.y>.95 and mat in ["blue","blue_dark","chalk"]
	# Long forward skins use fine bonded joints; removable service covers retain their clearance.
	var gap:=Vector2.ONE*(.0015 if pressed_front else (.004 if integrated_shell else .025))/size_uv
	var rect:=Rect2(area.position+gap,area.size-gap*2)
	var bevel:=Vector2.ONE*(.004 if pressed_front else (.006 if integrated_shell else .022))/size_uv
	var cut:=Vector2.ONE*(.006 if pressed_front else (.018 if integrated_shell else .105))/size_uv
	cut.x=minf(cut.x,rect.size.x*.2)
	cut.y=minf(cut.y,rect.size.y*.2)
	var outer:=outline(rect,cut)
	var inner_rect:=Rect2(rect.position+bevel,rect.size-bevel*2)
	# A 28 mm flat pressed return replaces the abrupt thick lip beside a side window.
	# 0/1 are low/high u, 2/3 are forward/aft v; all other edges keep their old bevel.
	if window_edge>=0:
		var extra: Vector2=Vector2.ONE*.028/size_uv-bevel
		if window_edge==0:inner_rect.position.x+=extra.x;inner_rect.size.x-=extra.x
		elif window_edge==1:inner_rect.size.x-=extra.x
		elif window_edge==2:inner_rect.position.y+=extra.y;inner_rect.size.y-=extra.y
		else:inner_rect.size.y-=extra.y
	var inner:=outline(inner_rect,cut*.8)
	var seat:=outline(Rect2(rect.position-gap*.45,rect.size+gap*.9),cut)
	skin(q,seat,.012,"gasket")
	var corners: Array=corner_returns.duplicate()
	if window_edge>=0:
		for c in [[0,3],[1,2],[0,1],[3,2]][window_edge]:
			if not c in corners:corners.append(c)
	# A flat triangular relief around each window junction, about 90 mm along either
	# panel axis. min(original height, plane) keeps the rest of the long panel intact.
	for c in corners:
		var at: Vector2=[area.position,Vector2(area.end.x,area.position.y),area.end,Vector2(area.position.x,area.end.y)][c]
		var slope: float=maxf(0,lerpf(start,height,at.y)-.014)/.090
		var a: float=(1.0 if c in [0,3] else -1.0)*size_uv.x*slope
		var b: float=(1.0 if c in [0,1] else -1.0)*size_uv.y*slope
		corner_planes.append(Vector3(a,b,.014-a*at.x-b*at.y))
	# Handling wear belongs to removable service covers; formed skin keeps its paint.
	var edge_wear: float=(.30 if bolts else .06) if integrated_shell else 1.0
	if window_edge>=0:
		var lows: Array=[];var shoulders: Array=[];var tops: Array=[]
		for i in outer.size():
			var at: Vector2=outer[i]
			var distance: float
			if window_edge==0:distance=(at.x-rect.position.x)*size_uv.x
			elif window_edge==1:distance=(rect.end.x-at.x)*size_uv.x
			elif window_edge==2:distance=(at.y-rect.position.y)*size_uv.y
			else:distance=(rect.end.y-at.y)*size_uv.y
			lows.append(.012) # Contact the existing gasket instead of leaving an under-edge slit.
			shoulders.append(lerpf(.014,lerpf(start,height,at.y)-.022,clampf(distance/.028,0,1)))
			tops.append(lerpf(start,height,inner[i].y))
		lap_band(q,outer,outer,lows,shoulders,mat,edge_wear)
		lap_band(q,outer,inner,shoulders,tops,mat,edge_wear)
		skin(q,inner,height,mat,0,1.0,start)
	elif start_height<0:
		rim(q,outer,outer,.014,height-.022,"edge",0)
		rim(q,outer,inner,height-.022,height,mat,edge_wear)
		skin(q,inner,height,mat,0,1.0 if integrated_shell else .96+float(plate_count%5)*.018)
	else:
		rim(q,outer,outer,.014,height-.022,"edge",0,.014,start-.022)
		rim(q,outer,inner,height-.022,height,mat,edge_wear,start-.022,start)
		skin(q,inner,height,mat,0,1.0 if integrated_shell else .96+float(plate_count%5)*.018,start)
	plate_count+=1
	if bolts and rect.size.x*size_uv.x>.45 and rect.size.y*size_uv.y>.45:
		var inset:=Vector2(.105,.105)/size_uv
		for p in [rect.position+inset,rect.end-inset,Vector2(rect.end.x-inset.x,rect.position.y+inset.y),Vector2(rect.position.x+inset.x,rect.end.y-inset.y)]: bolt(q,p,height+.004)
	corner_planes.clear()

func corner_patch(q: Array, profile: Array, mat: String, wear: float, shade: float=1.0) -> void:
	# Preserve the original triangle edges; split where a ceiling crosses a triangle.
	# Each resulting face is planar, with no smoothing or separate corner cover.
	var scale_uv:=uv_scale(q)
	for i in range(1,profile.size()-1):
		var pieces: Array=[[profile[0],profile[i],profile[i+1]]]
		for plane in corner_planes:
			var next: Array=[]
			for piece in pieces:
				var below: Array=[];var above: Array=[]
				for j in piece.size():
					var a: Vector3=piece[j];var b: Vector3=piece[(j+1)%piece.size()]
					var da: float=a.z-(plane.x*a.x+plane.y*a.y+plane.z)
					var db: float=b.z-(plane.x*b.x+plane.y*b.y+plane.z)
					if da<=0:below.append(a)
					if da>=0:above.append(a)
					if da*db<0:
						var hit: Vector3=a.lerp(b,da/(da-db))
						below.append(hit);above.append(hit)
				if below.size()>=3:next.append(below)
				if above.size()>=3:
					for j in above.size():above[j].z=plane.x*above[j].x+plane.y*above[j].y+plane.z
					next.append(above)
			pieces=next
		for piece in pieces:
			var points: Array=[];var uvs: Array=[]
			for p in piece:
				var at:=Vector2(p.x,p.y)
				points.append(surface(q,at,p.z));uvs.append(at*scale_uv)
			polygon(points,uvs,mat,wear,shade)

func lap_band(q: Array, lower: Array, upper: Array, low: Array, high: Array, mat: String, wear: float) -> void:
	# Split on the original quad diagonal before evaluating the per-vertex lift.
	# This keeps the pressed return on the same two planes as its adjoining skin.
	var scale_uv:=uv_scale(q)
	for i in lower.size():
		var j: int=(i+1)%lower.size()
		var band: Array=[Vector3(lower[i].x,lower[i].y,low[i]),Vector3(lower[j].x,lower[j].y,low[j]),Vector3(upper[j].x,upper[j].y,high[j]),Vector3(upper[i].x,upper[i].y,high[i])]
		for sign_side in [1.0,-1.0]:
			var part: Array=[]
			for k in band.size():
				var a: Vector3=band[k];var b: Vector3=band[(k+1)%band.size()]
				var da: float=(a.x-a.y)*sign_side;var db: float=(b.x-b.y)*sign_side
				if da>=0:part.append(a)
				if da*db<0:part.append(a.lerp(b,da/(da-db)))
			var points: Array=[];var uvs: Array=[]
			if not corner_planes.is_empty():
				corner_patch(q,part,mat,wear)
				continue
			for p in part:
				var at:=Vector2(p.x,p.y)
				points.append(surface(q,at,p.z));uvs.append(at*scale_uv)
			polygon(points,uvs,mat,wear)

func stripe(q: Array, area: Rect2, height: float, mat: String) -> void:
	skin(q,outline(area,Vector2.ZERO),height,mat)

func hatch(q: Array, area: Rect2, height: float, mat: String) -> void:
	plate(q,area,"rubber",height-.015,false)
	var pad:=Vector2(.055,.055)/uv_scale(q)
	plate(q,Rect2(area.position+pad,area.size-pad*2),mat,height+.028)
	var dim:=uv_scale(q)
	# Paired recessed closure handles, and small hinge blocks on the opposite edge.
	for t in [.27,.73]:
		var at: Vector2=area.position+area.size*Vector2(.85,t)
		stripe(q,Rect2(at-Vector2(.045,.08)/dim,Vector2(.09,.16)/dim),height+.03,"gasket")
		stripe(q,Rect2(at-Vector2(.018,.052)/dim,Vector2(.036,.104)/dim),height+.034,"steel")
		at=area.position+area.size*Vector2(.1,t)
		stripe(q,Rect2(at-Vector2(.04,.09)/dim,Vector2(.08,.18)/dim),height+.04,"edge")

func radiator(q: Array, area: Rect2) -> void:
	# The shoulder folds into the heat exchanger; no separate raised cassette plate.
	var outer: Array=outline(Rect2(area.position-Vector2(.12,.035),area.size+Vector2(.24,.07)),Vector2(.06,.025))
	var inner: Array=outline(area,Vector2(.035,.03))
	formed_band(q,outer,inner,.045,.32,"transition",.025)
	skin(q,inner,.32,"blue_dark")
	var bed:=Rect2(area.position+Vector2(.035,.035),area.size-Vector2(.07,.07))
	var bed_outline: Array=outline(bed,Vector2(.018,.018))
	formed_band(q,bed_outline,bed_outline,.32,.335,"rubber",0)
	skin(q,bed_outline,.335,"rubber")
	for i in 6:
		var at: Vector2=bed.position+Vector2(.018,bed.size.y*(i+.18)/6)
		var r:=Rect2(at,Vector2(bed.size.x-.036,bed.size.y*.53/6))
		# Each blade has its own slope and closed walls seated on the cassette bed.
		var perimeter: Array=outline(r,Vector2(.006,.006));var low: Array=[];var high: Array=[]
		for p in perimeter:low.append(.335);high.append(lerpf(.36,.54,(p.y-r.position.y)/r.size.y))
		lap_band(q,perimeter,perimeter,low,high,"edge",.035)
		vane_skin(q,perimeter,r,"edge")
		var lip: Array=outline(Rect2(at+Vector2(.007,r.size.y-.006),Vector2(r.size.x-.014,.004)),Vector2.ZERO)
		vane_skin(q,lip,r,"steel",.005)
	for edge_u in [bed.position.x+.002,bed.end.x-.014]:
		var border: Array=outline(Rect2(Vector2(edge_u,bed.position.y),Vector2(.012,bed.size.y)),Vector2.ZERO)
		formed_band(q,border,border,.335,.56,"blue_dark",0)
		skin(q,border,.56,"blue_dark")
	var probes: Array=ship.get_meta("radiator_seams",[])
	probes.append({"q":q,"area":area});ship.set_meta("radiator_seams",probes)

func formed_band(q: Array, outer: Array, inner: Array, low: float, high: float, mat: String, wear: float) -> void:
	# Raised returns on warped shoulders must share the skin's diagonal segmentation.
	var lows: Array=[];var highs: Array=[]
	for p in outer:lows.append(low);highs.append(high)
	lap_band(q,outer,inner,lows,highs,mat,wear)

func vane_skin(q: Array, perimeter: Array, area: Rect2, mat: String, offset: float=0) -> void:
	for side in [true,false]:
		var profile: Array=[]
		for p in clipped(perimeter,side):profile.append(Vector3(p.x,p.y,lerpf(.36,.54,(p.y-area.position.y)/area.size.y)+offset))
		corner_patch(q,profile,mat,.035)

func maneuver_bank(at: Vector3, outward: Vector3) -> void:
	var n:=outward.normalized();var u:=Vector3.UP;var v:=n.cross(u).normalized()
	var q: Array=[at-u*.39-v*.60,at+u*.39-v*.60,at+u*.39+v*.60,at-u*.39+v*.60]
	if (q[1]-q[0]).cross(q[2]-q[0]).dot(n)<0:q.reverse()
	# A broad painted socket swells out of the skin and turns into the metal nozzle bed.
	# Port centres/radii stay fixed; only the surrounding seat is re-formed.
	var outer: Array=outline(Rect2(-.10,-.28,1.15,1.56),Vector2(.15,.22))
	var inner: Array=outline(Rect2(0,0,1,1),Vector2(.10,.12))
	seated_jet_return(q,outer,inner,at,n)
	skin(q,inner,.20,"blue_dark")
	for offset in [Vector2(-.18,-.30),Vector2(.18,0),Vector2(-.18,.30)]:
		var center: Vector3=at+u*offset.x+v*offset.y
		for i in 16:
			var a: Vector3=u*cos(i*TAU/16)+v*sin(i*TAU/16)
			var b: Vector3=u*cos((i+1)*TAU/16)+v*sin((i+1)*TAU/16)
			var wall: Array=[center+a*.17+n*.048,center+b*.17+n*.048,center+b*.17+n*.11,center+a*.17+n*.11]
			if (wall[1]-wall[0]).cross(wall[2]-wall[0]).dot(a+b)<0:wall.reverse()
			polygon(wall,[Vector2.ZERO,Vector2.RIGHT,Vector2.ONE,Vector2.DOWN],"edge",.035)
			for ring in [[.17,.125,.11,.11,"steel"],[.125,.075,.11,.052,"edge"]]:
				var points: Array=[center+a*ring[0]+n*ring[2],center+b*ring[0]+n*ring[2],center+b*ring[1]+n*ring[3],center+a*ring[1]+n*ring[3]]
				if (points[1]-points[0]).cross(points[2]-points[0]).dot(n)<0:points.reverse()
				polygon(points,[Vector2.ZERO,Vector2.RIGHT,Vector2.ONE,Vector2.DOWN],ring[4],.035)
			var disk: Array=[center+n*.051,center+a*.075+n*.051,center+b*.075+n*.051]
			if (disk[1]-disk[0]).cross(disk[2]-disk[0]).dot(n)<0:disk.reverse()
			polygon(disk,[Vector2.ZERO,Vector2.RIGHT,Vector2.ONE],"gasket")
	ship.set_meta("maneuver_ports",int(ship.get_meta("maneuver_ports",0))+3)

func seated_jet_return(q: Array, outer: Array, inner: Array, at: Vector3, n: Vector3) -> void:
	# The socket crosses a real hull bend. A tangent-plane skirt floats off that bend;
	# sample the installed shell. Its bevels and recessed joints need a 75 mm buried
	# mounting lap so interpolated edges cannot bridge a narrow recess and float.
	var support: Array=[]
	for mesh in ship.find_children("*","MeshInstance3D",true,false):
		if mesh.get_parent().name!="HullArmor" and not mesh.get_meta("pressure_shell_surface",false):continue
		var vertices: PackedVector3Array=mesh.mesh.get_faces()
		var frame: Transform3D=ship.global_transform.affine_inverse()*mesh.global_transform
		for i in range(0,vertices.size(),3):
			var a: Vector3=frame*vertices[i];var b: Vector3=frame*vertices[i+1];var c: Vector3=frame*vertices[i+2]
			if maxf(a.z,maxf(b.z,c.z))<at.z-1.2 or minf(a.z,minf(b.z,c.z))>at.z+1.2:continue
			if maxf(a.y,maxf(b.y,c.y))<at.y-.6 or minf(a.y,minf(b.y,c.y))>at.y+.6:continue
			if -(b-a).cross(c-a).normalized().dot(n)<.15:continue
			support.append([a,b,c])
	var roots: Array=[];var lips: Array=[]
	for i in outer.size():
		for step in 8:
			var fraction:=float(step)/8
			var uv: Vector2=outer[i].lerp(outer[(i+1)%outer.size()],fraction)
			var point:=surface(q,uv,-.025)
			var origin:=point+n*.35;var closest:=INF;var seat:=point
			for face in support:
				var hit=Geometry3D.segment_intersects_triangle(origin,point-n*1.5,face[0],face[1],face[2])
				if hit is Vector3 and origin.distance_to(hit)<closest:
					closest=origin.distance_to(hit);seat=hit-n*.075
			assert(is_finite(closest),"Jet socket must meet the installed hull: "+str(at)+" / "+str(point)+" / faces "+str(support.size()))
			roots.append(seat)
			lips.append(surface(q,inner[i].lerp(inner[(i+1)%inner.size()],fraction),.20))
	for i in roots.size():
		var next: int=(i+1)%roots.size()
		var points: Array=[roots[i],roots[next],lips[next],lips[i]]
		if (points[1]-points[0]).cross(points[2]-points[0]).dot(n)<0:points.reverse()
		polygon(points,[Vector2.ZERO,Vector2.RIGHT,Vector2.ONE,Vector2.DOWN],"blue",.025)
	var seats: Array=ship.get_meta("jet_socket_seats",[])
	seats.append({"roots":roots,"normal":n,"center":at})
	ship.set_meta("jet_socket_seats",seats)

func marking(q: Array, at: Vector2, text: String, height: float=.085) -> void:
	var n:=normal(q,at)
	var right: Vector3=(q[3]-q[0]).normalized()
	if absf(right.y)>.75: right=(q[1]-q[0]).normalized()
	var up:=n.cross(right).normalized()
	right=up.cross(n).normalized()
	if up.y<-.1:
		up=-up
		right=-right
	var label: Label3D=ship.sign_text(text,surface(q,at,height+.004),32,Color("b5beb8"),0)
	label.basis=Basis(right,up,n)
	label.pixel_size=.003

func cooling_cover(q: Array, area: Rect2) -> void:
	hatch(q,area,.105,"blue_dark")
	var band:=Rect2(area.position+area.size*Vector2(.15,.23),area.size*Vector2(.6,.55))
	stripe(q,band,.139,"rubber")
	for i in 9:
		var at: Vector2=band.position+Vector2(0,band.size.y*(i+.1)/9)
		stripe(q,Rect2(at,Vector2(band.size.x,band.size.y*.3/9)),.146,"edge")

func main_shell(rings: Array) -> void:
	if integrated_shell: roof_field(rings)
	for j in range(rings.size()-1):
		for i in 8:
			if j==1 and i==2: continue # Never cover the starboard boarding aperture.
			var q: Array=[rings[j][i],rings[j][(i+1)%8],rings[j+1][(i+1)%8],rings[j+1][i]]
			if form: q=form.inset(q)
			if integrated_shell and i==4:
				continuous_roof(q,j)
				continue
			if i==4:
				# Narrow utility chase between independently removable port / starboard cassettes.
				for a in [Rect2(0,0,.425,1),Rect2(.575,0,.425,1)]:
					plate(q,a,"blue",.085)
					if j==2 or j==5:
						cooling_cover(q,Rect2(a.position+Vector2(.075,.19),Vector2(.27,.59)))
					elif j in [3,4]:
						var cover:=Rect2(a.position+Vector2(.065,.13),Vector2(.29,.73))
						hatch(q,cover,.105,"blue_dark")
						# Recessed stiffening beads belong to the cargo access cover, not extra roof boxes.
						for u in [.10,.19]:
							stripe(q,Rect2(a.position+Vector2(u,.27),Vector2(.014,.46)),.138,"gasket")
							stripe(q,Rect2(a.position+Vector2(u+.004,.27),Vector2(.006,.46)),.142,"edge")
				plate(q,Rect2(.425,0,.15,1),"blue_dark",.04,false)
				if j>=2:
					stripe(q,Rect2(.488,.09,.024,.82),.046,"edge")
					for v in [.13,.82]: stripe(q,Rect2(.438,v,.124,.024),.052,"steel")
				if j==0:
					hatch(q,Rect2(.18,.35,.29,.52),.105,"chalk")
					marking(q,Vector2(.32,.6),"ECS / 01",.14)
				if j==3: marking(q,Vector2(.3,.5),"K–01\nACCESS",.14)
			elif i in [3,5]:
				if j in [3,4]:
					# A framed cooling cassette replaces the former bars drawn on a flat white slab.
					if integrated_shell:
						# The cooler is seated above one continuous shoulder, not four applique strips.
						plate(q,Rect2(0,0,1,1),"chalk",.055,false)
					else:
						plate(q,Rect2(0,0,.18,1),"chalk",.09)
						plate(q,Rect2(.82,0,.18,1),"chalk",.09)
						plate(q,Rect2(.18,0,.64,.15),"chalk",.09,false)
						plate(q,Rect2(.18,.85,.64,.15),"chalk",.09,false)
					radiator(q,Rect2(.20,.06,.60,.88))
				else:
					if integrated_shell: plate(q,Rect2(0,0,1,1),"chalk",.085,false)
					else:
						for v in [0.0,.5]: plate(q,Rect2(0,v,1,.5),"chalk",.085)
					if j==5: hatch(q,Rect2(.19,.13,.62,.74),.12,"blue_dark")
			elif i in [2,6]:
				if integrated_shell:
					main_side(q,i,j)
					continue
				elif j in [0,2,5]: plate(q,Rect2(0,0,1,1),"blue_dark",.065)
				else:
					for v in [0.0,.5]: plate(q,Rect2(0,v,1,.5),"blue_dark",.065)
				if j in [0,2,5]:
					hatch(q,Rect2(.18,.16,.64,.68),.085,"blue")
					marking(q,Vector2(.48,.5),"AUX / 0"+str(j+1),.13)
				if j in [3,4]: stripe(q,Rect2(.30 if i==2 else .58,.08,.12,.84),.07,"caution")
			else:
				plate(q,Rect2(0,0,1,1),"blue_dark",.045,false)

func continuous_roof(q: Array, _segment: int) -> void:
	# Quiet backing remains watertight beneath the long formed roof field.
	plate(q,Rect2(0,0,1,1),"blue",.085,false)

func roof_field(rings: Array) -> void:
	# Shared cross-sections give adjacent roof spans identical vertices, not separate tiles.
	# Broad folded lands flank a shallow service channel; bow/stern fade into the old skin.
	var sections: Array=[]
	var shape: Array=[Vector2(-.82,.025),Vector2(-.64,.145),Vector2(-.22,.145),Vector2(-.16,.078),Vector2(.16,.078),Vector2(.22,.145),Vector2(.64,.145),Vector2(.82,.025)]
	for j in rings.size():
		var row: Array=[]
		var strength:=0.0 if j in [0,rings.size()-1] else (0.60 if j in [1,rings.size()-2] else 1.0)
		for point in shape:
			var width: float=rings[j][4].x
			row.append(Vector3(width*point.x,rings[j][4].y+lerpf(.025,point.y,strength),rings[j][4].z))
		sections.append(row)
	for j in range(sections.size()-1):
		for k in range(shape.size()-1):
			var points: Array=[sections[j][k],sections[j][k+1],sections[j+1][k+1],sections[j+1][k]]
			if (points[1]-points[0]).cross(points[2]-points[0]).y<0:points.reverse()
			polygon(points,[Vector2.ZERO,Vector2.RIGHT,Vector2.ONE,Vector2.DOWN],"blue_dark" if k==3 else "blue",.025 if k in [0,2,4,6] else 0)
	# The thin perimeter returns are closed down to the backing, including both ends.
	for j in range(sections.size()-1):
		for k in [0,shape.size()-1]:
			var a: Vector3=sections[j][k];var b: Vector3=sections[j+1][k]
			var wall: Array=[a,b,b-Vector3.UP*.012,a-Vector3.UP*.012]
			if k==0:wall.reverse()
			polygon(wall,[Vector2.ZERO,Vector2.RIGHT,Vector2.ONE,Vector2.DOWN],"blue",.02)
	for j in [0,sections.size()-1]:
		for k in range(shape.size()-1):
			var a: Vector3=sections[j][k];var b: Vector3=sections[j][k+1]
			var wall: Array=[a,b,b-Vector3.UP*.035,a-Vector3.UP*.035]
			if j>0:wall.reverse()
			polygon(wall,[Vector2.ZERO,Vector2.RIGHT,Vector2.ONE,Vector2.DOWN],"blue",.02)
	ship.set_meta("roof_field_sections",sections)

func main_side(q: Array, side: int, segment: int) -> void:
	side_sill(q,side,.065)
	if segment==1:return # Boarding bay / opposite quiet wall keep their existing envelope.
	# One broad service press per structural span, with an angled painted return.
	# Mirror the vertical coordinates rather than moving the airlock or the lower chine.
	var lower:=.34 if side==2 else .08
	var outer: Array=outline(Rect2(lower,.035,.58,.93),Vector2(.075,.065))
	var inner: Array=outline(Rect2(lower+.065,.11,.45,.78),Vector2(.035,.07))
	formed_band(q,outer,inner,.055,.29,"blue",.025)
	skin(q,inner,.29,"blue_dark" if segment in [3,4] else "blue")
	if segment in [0,2,5]:
		# A paired recessed latch marks a usable panel; no cover stacked over the press.
		var dim:=uv_scale(q)
		for v in [.27,.73]:
			stripe(q,Rect2(Vector2(.59 if side==2 else .41,v)-Vector2(.025,.055)/dim,Vector2(.05,.11)/dim),.295,"gasket")
		marking(q,Vector2(.64 if side==2 else .36,.5),"AUX / 0"+str(segment+1),.30)
	if segment in [3,4]:stripe(q,Rect2(.22 if side==2 else .725,.08,.055,.84),.07,"caution")

func cockpit(rings: Array) -> void:
	for j in range(rings.size()-1):
		for i in 8:
			var q: Array=[rings[j][i],rings[j][(i+1)%8],rings[j+1][(i+1)%8],rings[j+1][i]]
			if j==1 and i in [3,4,5]:
				canopy_return(q,i==4,"blue" if i==4 else "chalk")
				continue # A single recessed pane meets the formed frame and bonded seal.
			if form: q=form.inset(q)
			if i==4:
				if integrated_shell: plate(q,Rect2(0,0,1,1),"blue",.085 if j==2 else .045,false,.045,-1,[3,2] if j==0 else [0,1])
				else:
					for u in [0.0,.5]: plate(q,Rect2(u,0,.5,1),"blue",.045)
				# The brow continues directly into the roof without an extra applique hatch.
			elif i in [2,3,5,6]:
				if i in [2,6]: side_sill(q,i,.065 if integrated_shell and j==2 else .04,.04 if integrated_shell else -1.0,(1 if i==2 else 0) if integrated_shell and j==1 else -1,[(2 if i==2 else 3) if j==0 else (1 if i==2 else 0)] if integrated_shell and j!=1 else [])
				else: plate(q,Rect2(0,0,1,1),"chalk" if i in [3,5] else "blue_dark",.085 if integrated_shell and j==2 else .04,not integrated_shell,.04 if integrated_shell else -1.0,(3 if j==0 else 2) if integrated_shell else -1)
				# No bright paired cheek patches: the bow belongs to the same painted shell.
			else: plate(q,Rect2(0,0,1,1),"blue_dark",.045 if integrated_shell and j==2 else .04,false,.04 if integrated_shell else -1.0)

func side_sill(q: Array, face_index: int, height: float, start_height: float=-1.0, window_edge: int=-1, corner_returns: Array=[]) -> void:
	# One continuous paint hierarchy across command and cargo sides; all panels stay flush.
	# q.x runs upward on starboard but downward on port, so mirror the lower sill.
	var upper:=Rect2(.30,0,.70,1) if face_index==2 else Rect2(0,0,.70,1)
	var sill:=Rect2(0,0,.30,1) if face_index==2 else Rect2(.70,0,.30,1)
	plate(q,upper,"blue",height,false,start_height,window_edge,corner_returns)
	plate(q,sill,"blue_dark",height,false,start_height)

func canopy_band(q: Array, lower: Array, upper: Array, low: float, high: float, mat: String, wear: float) -> void:
	# Split on the shell diagonal before lifting the reveal. Otherwise a band across
	# a warped side pane can bridge the two planes and leave a slit at the seal.
	var k:=.24 if integrated_shell else 1.0
	for i in lower.size():
		var j: int=(i+1)%lower.size()
		var quad: Array=[Vector3(lower[i].x,lower[i].y,low),Vector3(lower[j].x,lower[j].y,low),Vector3(upper[j].x,upper[j].y,high),Vector3(upper[i].x,upper[i].y,high)]
		for side in [1.0,-1.0]:
			var part: Array=[]
			for n in quad.size():
				var a: Vector3=quad[n];var b: Vector3=quad[(n+1)%quad.size()]
				var da: float=(a.x-a.y)*side;var db: float=(b.x-b.y)*side
				if da>=0:part.append(a)
				if da*db<0:part.append(a.lerp(b,da/(da-db)))
			var pts: Array=[];var uv: Array=[]
			for p in part:
				var at:=Vector2(p.x,p.y)
				pts.append(surface(q,at,p.z/k));uv.append(at*uv_scale(q))
			polygon(pts,uv,mat,wear)
			# The pressed frame also needs an inward-facing lining after removing the
			# old full-window quad. Reverse faces share positions but face the cabin.
			for k_index in range(1,pts.size()-1):
				triangle([pts[0],pts[k_index+1],pts[k_index]],[uv[0],uv[k_index+1],uv[k_index]],"canopy_seal" if mat=="canopy_seal" else "canopy_inner",0)

func canopy_return(q: Array, front: bool, coat: String) -> void:
	# Shared boundary stays on the authored shell. A shallow pressed lip turns inward
	# to a bonded seal and a single recessed pane; no overlapping full-size glazing.
	var dim:=uv_scale(q)
	var w:=Vector2(.085,.105)/dim
	var seal:=Vector2.ONE*.018/dim
	var corner:=Vector2.ONE*.045/dim
	var outer:=outline(Rect2(0,0,1,1),Vector2.ZERO)
	var lip:=outline(Rect2(w,Vector2.ONE-w*2),corner)
	var seat:=outline(Rect2(w+seal,Vector2.ONE-(w+seal)*2),corner*.8)
	# surface() scales offsets by .24 on integrated shells; these are physical metres.
	var k:=.24 if integrated_shell else 1.0
	canopy_band(q,outer,lip,0,.010,coat,.035)
	canopy_band(q,lip,seat,.010,-.022,"blue_dark",.02)
	var clear:=outline(Rect2(w+seal*2,Vector2.ONE-(w+seal*2)*2),corner*.7)
	canopy_band(q,seat,clear,-.022,-.026,"canopy_seal",0)
	# Keep the same diagonal interpolation as the shell, including warped side panes.
	var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for side in [true,false]:
		var part:=clipped(clear,side)
		for i in range(1,part.size()-1):
			var points: Array=[surface(q,part[0],-.026/k),surface(q,part[i],-.026/k),surface(q,part[i+1],-.026/k)]
			var n: Vector3=(points[1]-points[0]).cross(points[2]-points[0]).normalized()
			if n.length_squared()<.5:continue
			for j in [0,2,1]:
				var optical_uv: Vector2=part[0] if j==0 else (part[i] if j==1 else part[i+1])
				st.set_normal(n);st.set_uv(optical_uv);st.add_vertex(points[j])
	st.generate_tangents()
	var pane:=MeshInstance3D.new();pane.mesh=st.commit();pane.material_override=CanopyFinish.material(dim)
	pane.name="CanopyWindshield" if front else ("CanopyStarboard" if q[0].x>0 else "CanopyPort")
	pane.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	pane.set_meta("canopy_glass",true);pane.set_meta("aperture",q)
	ship.add_child(pane)
	if front:
		# Retain the two original slender bonded ribs, with ends buried under the seal.
		for u in [.28,.72]:
			var half_width: Vector3=(q[1]-q[0]).normalized()*.0225
			var a:=surface(q,Vector2(u,w.y+seal.y*.45),-.020/k)
			var b:=surface(q,Vector2(u,1-w.y-seal.y*.45),-.020/k)
			var cap: Array=[a-half_width,a+half_width,b+half_width,b-half_width]
			var n: Vector3=(q[1]-q[0]).cross(q[2]-q[0]).normalized()
			var base: Array=[]
			# Cross the glazing plane by 4mm: no coplanar opaque back / alpha glass.
			for p in cap:base.append(p-n*.010)
			var uv: Array=[Vector2.ZERO,Vector2.RIGHT,Vector2.ONE,Vector2.DOWN]
			polygon(cap,uv,"blue_dark")
			for i in 4:
				var j: int=(i+1)%4
				polygon([cap[i],base[i],base[j],cap[j]],uv,"blue_dark")
			base.reverse();polygon(base,uv,"canopy_inner")

func bow_cap(ring: Array) -> void:
	# The pressed cap seats on the formed rim, including both ends of every side fold.
	# One flat centre and one shallow perimeter bevel; no applique or rounded subdivision.
	if integrated_shell and form:
		var formed: Array=form.boundary_loop(ring)
		if formed.size()<8:
			push_error("Invalid formed bow rim; preserving the closed original cap")
		assert(formed.size()>=8)
		if formed.size()>=8:ring=formed
	var inner: Array=[]
	var center:=Vector3.ZERO
	for p in ring: center+=p
	center/=ring.size()
	for p in ring: inner.append(center+(p-center)*.94+Vector3.FORWARD*.028)
	for i in ring.size():
		var j: int=(i+1)%ring.size()
		var q: Array=[ring[i],ring[j],inner[j],inner[i]]
		if (q[1]-q[0]).cross(q[2]-q[0]).z>0: q.reverse()
		var uv: Array=[]
		for p in q: uv.append(Vector2(p.x,p.y))
		polygon(q,uv,"blue",.08)
	inner.reverse()
	var uv: Array=[]
	for p in inner: uv.append(Vector2(p.x,p.y))
	polygon(inner,uv,"blue")

func stern(ring: Array) -> void:
	# Coat the entire shaped aft pressure bulkhead; avoid a black rectangular end-wall.
	var uv: Array=[]
	for p in ring:uv.append(Vector2(p.x,p.y))
	polygon(ring,uv,"blue_dark")
	# An accessible aft utilities panel sits between the two propulsion modules.
	var q: Array=[Vector3(-2.1,-.12,11.105),Vector3(2.1,-.12,11.105),Vector3(1.85,2.15,11.105),Vector3(-1.85,2.15,11.105)]
	plate(q,Rect2(0,0,1,1),"blue_dark",.055)
	hatch(q,Rect2(.18,.14,.64,.71),.08,"blue")
	marking(q,Vector2(.5,.55),"KESTREL  /  K–01\nPOWER & THERMAL",.12)
	for u in [.05,.87]:
		stripe(q,Rect2(u,.19,.08,.62),.065,"rubber")
		for i in 9: stripe(q,Rect2(u,.21+i*.064,.08,.022),.07,"edge")
	for u in [.21,.74]: stripe(q,Rect2(u,.22,.05,.12),.112,"caution")

func finish() -> Node3D:
	var assembly:=Node3D.new()
	assembly.name="HullArmor"
	assembly.set_meta("replaceable_plates",plate_count)
	assembly.set_meta("integrated_shell",integrated_shell)
	ship.add_child(assembly)
	for key in streams:
		var st: SurfaceTool=streams[key]
		st.generate_tangents()
		var item:=MeshInstance3D.new()
		item.name="Finish_"+key
		item.mesh=st.commit()
		item.material_override=finishes[key]
		if integrated_shell: map_exterior_uv(item)
		assembly.add_child(item)
	return assembly

static func map_exterior_uv(item: MeshInstance3D, frame: Transform3D=Transform3D.IDENTITY, cylinder_center: Vector3=Vector3.ZERO) -> void:
	# Shared metre-scale projections replace per-panel UV resets. Engine parts pass their
	# transform to the ship frame, so scaled nacelles have the same grain/wear scale.
	# Choose one projection per triangle, avoiding interpolated axis changes on curved strips.
	var cylindrical: bool=cylinder_center!=Vector3.ZERO
	var rebuilt: ArrayMesh=null
	for index in item.mesh.get_surface_count():
		var arrays: Array=item.mesh.surface_get_arrays(index)
		var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
		var normals: PackedVector3Array=arrays[Mesh.ARRAY_NORMAL]
		var colors=arrays[Mesh.ARRAY_COLOR]
		var indices=arrays[Mesh.ARRAY_INDEX]
		var indexed: bool=indices!=null and indices.size()>0
		var count: int=indices.size() if indexed else vertices.size()
		var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for i in range(0,count,3):
			var ids: Array=[indices[i],indices[i+1],indices[i+2]] if indexed else [i,i+1,i+2]
			var a: Vector3=frame*vertices[ids[0]];var b: Vector3=frame*vertices[ids[1]];var c: Vector3=frame*vertices[ids[2]]
			var n: Vector3=(b-a).cross(c-a).abs()
			var angles: Array=[]
			if cylindrical:
				for id in ids:
					var p: Vector3=frame*vertices[id]-cylinder_center
					angles.append(atan2(p.y,p.x*signf(cylinder_center.x)))
				# Put the one unwrap seam on the buried inboard side, never at quarter turns.
				if angles.max()-angles.min()>PI:
					for j in 3:
						if angles[j]<0:angles[j]+=TAU
			var corner:=0
			for id in ids:
				var p: Vector3=frame*vertices[id]
				var uv:=Vector2(p.x,p.z) if n.y>=n.x and n.y>=n.z else (Vector2(p.z,p.y) if n.x>=n.z else Vector2(p.x,p.y))
				if cylindrical:
					# One reference circumference keeps the tapered cowl's longitudinal grain straight.
					uv=Vector2((angles[corner]+PI)*1.40,p.z)
				st.set_normal(normals[id]);st.set_uv(uv)
				st.set_color(colors[id] if colors!=null and colors.size()>0 else Color(0,1,0,1))
				st.add_vertex(vertices[id])
				corner+=1
		st.generate_tangents();rebuilt=st.commit(rebuilt)
	item.mesh=rebuilt
	item.set_meta("finish_domain","ship_metres")
	item.set_meta("finish_projection","cylinder" if cylindrical else "planes")
