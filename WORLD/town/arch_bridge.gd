class_name ArchBridge
extends Node3D
## Pont routier en béton à arches (image de référence : pont de la Luhoma). Origine = milieu du tablier (dessus),
## axe X le long du pont. Maillage procédural (tympans, intrados, piles avec avant-becs), garde-corps, collisions.

var length: float = 60.0
var width: float = 9.5
var arches: int = 3
var pier_w: float = 2.6
var rise: float = 5.0

## depth = hauteur entre le dessus du tablier et le lit de la rivière.
func build(depth: float) -> void:
	var conc: StandardMaterial3D = TownMaterials.tri("concrete_wall_008", 3.0, Color(0.95, 0.98, 1.08))
	var dark: StandardMaterial3D = TownMaterials.tri("concrete_wall_006", 3.0, Color(1.15, 1.18, 1.25))
	var deck_t: float = 0.9
	var hw: float = width * 0.5
	var span: float = (length - float(arches - 1) * pier_w) / float(arches)
	var crown: float = -deck_t - 0.5
	var spring: float = crown - rise
	var bed: float = -depth - 1.0
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in arches:
		var x0: float = -length * 0.5 + float(i) * (span + pier_w)
		var n: int = 16
		for k in n:
			var xa: float = x0 + span * float(k) / float(n)
			var xb: float = x0 + span * float(k + 1) / float(n)
			var ya: float = _arch_y(xa, x0, span, spring)
			var yb: float = _arch_y(xb, x0, span, spring)
			for side in [-1.0, 1.0]:
				var z: float = side * hw
				_quad(st, Vector3(xa, ya, z), Vector3(xb, yb, z), Vector3(xb, -deck_t, z), Vector3(xa, -deck_t, z), Vector3(0, 0, side))
			# intrados (dessous de l'arche), normale vers le bas
			_quad(st, Vector3(xa, ya, hw), Vector3(xb, yb, hw), Vector3(xb, yb, -hw), Vector3(xa, ya, -hw), Vector3(0, -1, 0))
	var mi: MeshInstance3D = MeshInstance3D.new()
	st.generate_normals()
	mi.mesh = st.commit()
	var c2: StandardMaterial3D = conc.duplicate()
	c2.cull_mode = BaseMaterial3D.CULL_DISABLED
	mi.material_override = c2
	add_child(mi)
	# tablier, corniches, garde-corps pleins avec chaperon
	TownMaterials.box(self, Vector3(length + 1.0, deck_t, width + 0.6), Transform3D(Basis(), Vector3(0, -deck_t * 0.5, 0)), conc)
	for side in [-1.0, 1.0]:
		TownMaterials.box(self, Vector3(length + 1.0, 1.0, 0.3), Transform3D(Basis(), Vector3(0, 0.5, side * (hw + 0.15))), conc)
		TownMaterials.box(self, Vector3(length + 1.2, 0.12, 0.45), Transform3D(Basis(), Vector3(0, 1.06, side * (hw + 0.15))), dark, false)
		TownMaterials.box(self, Vector3(length + 1.0, 0.25, 0.9), Transform3D(Basis(), Vector3(0, 0.12, side * (hw - 0.45))), dark, false)
	# piles avec avant-becs (amont/aval) et culées
	for i in arches - 1:
		var xp: float = -length * 0.5 + float(i + 1) * span + float(i) * pier_w + pier_w * 0.5
		var hgt: float = (spring + 0.3) - bed
		TownMaterials.box(self, Vector3(pier_w, hgt, width + 0.4), Transform3D(Basis(), Vector3(xp, bed + hgt * 0.5, 0)), dark)
		for side in [-1.0, 1.0]:
			var b: Basis = Basis(Vector3.UP, PI * 0.25)
			TownMaterials.box(self, Vector3(pier_w * 0.72, hgt - 1.0, pier_w * 0.72), Transform3D(b, Vector3(xp, bed + (hgt - 1.0) * 0.5, side * (hw + 0.2))), dark, false)
		TownMaterials.box(self, Vector3(pier_w + 0.3, 0.4, width + 0.8), Transform3D(Basis(), Vector3(xp, spring + 0.1, 0)), conc, false)
	for side in [-1.0, 1.0]:
		var xa2: float = side * (length * 0.5 + 1.5)
		TownMaterials.box(self, Vector3(4.0, depth + 2.0, width + 2.0), Transform3D(Basis(), Vector3(xa2, -(depth + 2.0) * 0.5 - 0.2, 0)), dark)
	# lampadaires simples aux deux bouts
	for sx in [-1.0, 1.0]:
		for sz in [-1.0, 1.0]:
			TownMaterials.box(self, Vector3(0.14, 6.0, 0.14), Transform3D(Basis(), Vector3(sx * (length * 0.5 - 2.0), 3.0, sz * (hw + 0.15))), TownMaterials.flat(Color(0.25, 0.26, 0.27), 0.5, 0.6), false)
			TownMaterials.box(self, Vector3(1.0, 0.1, 0.25), Transform3D(Basis(), Vector3(sx * (length * 0.5 - 2.0), 6.0, sz * (hw - 0.3))), TownMaterials.flat(Color(0.25, 0.26, 0.27), 0.5, 0.6), false)

func _arch_y(x: float, x0: float, span: float, spring: float) -> float:
	var u: float = (x - (x0 + span * 0.5)) / (span * 0.5)
	return spring + rise * sqrt(maxf(0.0, 1.0 - u * u))

func _quad(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, n: Vector3) -> void:
	var nn: Vector3 = (b - a).cross(c - a)
	if nn.dot(n) < 0.0:
		for v in [a, c, b, a, d, c]:
			st.add_vertex(v)
	else:
		for v in [a, b, c, a, c, d]:
			st.add_vertex(v)
