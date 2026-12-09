class_name TownProps
extends RefCounted
## Petits ouvrages du village et de la ville : clôtures en bois, murs de parcelle avec portail, poteaux et fils
## électriques, buts de football. Tout est posé sur le terrain via une fonction ground(x, z).

## Clôture en piquets et traverses le long d'une ligne brisée ; gaps = positions relatives (0..1) des passages.
static func fence(parent: Node3D, pts: PackedVector2Array, ground: Callable, gaps: Array = [], rng_seed: int = 1) -> void:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = rng_seed
	var wood: StandardMaterial3D = TownMaterials.tri("weathered_planks", 1.6, Color(1.35, 1.25, 1.1))
	var post_mesh: BoxMesh = BoxMesh.new()
	post_mesh.size = Vector3(0.11, 1.5, 0.11)
	var posts: Array[Transform3D] = []
	var rails: Array[Transform3D] = []
	var total: float = 0.0
	for i in pts.size() - 1:
		total += pts[i].distance_to(pts[i + 1])
	var acc: float = 0.0
	for i in pts.size() - 1:
		var a: Vector2 = pts[i]
		var b: Vector2 = pts[i + 1]
		var L: float = a.distance_to(b)
		var n: int = maxi(1, int(L / 1.9))
		var dir: Vector2 = (b - a) / L
		var yaw: float = atan2(dir.x, dir.y)
		for k in n + 1:
			var s: float = L * float(k) / float(n)
			var rel: float = (acc + s) / total
			var in_gap: bool = false
			for g in gaps:
				if absf(rel - float(g)) * total < 1.6:
					in_gap = true
			var p: Vector2 = a + dir * s
			var y: float = ground.call(p.x, p.y)
			if not in_gap:
				var tilt: Basis = Basis(Vector3(1, 0, 0), rng.randf_range(-0.06, 0.06)) * Basis(Vector3(0, 0, 1), rng.randf_range(-0.06, 0.06))
				posts.append(Transform3D(tilt * Basis(Vector3.UP, rng.randf_range(0, TAU)), Vector3(p.x, y + 0.55, p.y)))
			if k < n and not in_gap:
				var p2: Vector2 = a + dir * (s + L / float(n))
				var rel2: float = (acc + s + L / float(n)) / total
				var gap2: bool = false
				for g in gaps:
					if absf(rel2 - float(g)) * total < 1.6:
						gap2 = true
				if gap2:
					continue
				var y2: float = ground.call(p2.x, p2.y)
				var mid: Vector2 = (p + p2) * 0.5
				var seg: float = p.distance_to(p2)
				var pitch: float = atan2(y2 - y, seg)
				for hgt in [0.45, 0.95]:
					var bs: Basis = Basis(Vector3.UP, yaw) * Basis(Vector3(1, 0, 0), -pitch)
					rails.append(Transform3D(bs * Basis.from_scale(Vector3(1, 1, seg + 0.25)), Vector3(mid.x, (y + y2) * 0.5 + hgt + rng.randf_range(-0.04, 0.04), mid.y)))
		acc += L
	var rail_mesh: BoxMesh = BoxMesh.new()
	rail_mesh.size = Vector3(0.05, 0.09, 1.0)
	parent.add_child(_mm(post_mesh, posts, wood, "Piquets"))
	parent.add_child(_mm(rail_mesh, rails, wood, "Traverses"))

## Clôture de village en branches : palissade de perches fines serrées (hauteurs et inclinaisons irrégulières),
## liées par une perche horizontale. Plus juste qu'une clôture de planches pour les enclos de cases.
static func stick_fence(parent: Node3D, pts: PackedVector2Array, ground: Callable, rng_seed: int = 1) -> void:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = rng_seed
	var wood: StandardMaterial3D = TownMaterials.tri("rough_wood", 1.0, Color(0.62, 0.52, 0.42))
	var stick: CylinderMesh = CylinderMesh.new()
	stick.top_radius = 0.025
	stick.bottom_radius = 0.035
	stick.height = 1.0
	stick.radial_segments = 5
	stick.rings = 1
	var sticks: Array[Transform3D] = []
	var ties: Array[Transform3D] = []
	for i in pts.size() - 1:
		var a: Vector2 = pts[i]
		var b: Vector2 = pts[i + 1]
		var L: float = a.distance_to(b)
		var dir: Vector2 = (b - a) / L
		var yaw: float = atan2(dir.x, dir.y)
		var s: float = 0.0
		while s < L:
			var p: Vector2 = a + dir * s
			var h: float = rng.randf_range(1.15, 1.75)
			var tilt: Basis = Basis(Vector3(1, 0, 0), rng.randf_range(-0.09, 0.09)) * Basis(Vector3(0, 0, 1), rng.randf_range(-0.09, 0.09))
			sticks.append(Transform3D(tilt * Basis.from_scale(Vector3(1, h, 1)), Vector3(p.x, ground.call(p.x, p.y) + h * 0.5 - 0.1, p.y)))
			s += rng.randf_range(0.14, 0.3)
		var mid: Vector2 = (a + b) * 0.5
		var ya: float = ground.call(a.x, a.y)
		var yb: float = ground.call(b.x, b.y)
		var pitch: float = atan2(yb - ya, L)
		var bs: Basis = Basis(Vector3.UP, yaw) * Basis(Vector3(1, 0, 0), -pitch) * Basis(Vector3(1, 0, 0), PI * 0.5)
		ties.append(Transform3D(bs * Basis.from_scale(Vector3(1.2, L + 0.3, 1.2)), Vector3(mid.x, (ya + yb) * 0.5 + 0.8, mid.y)))
	parent.add_child(_mm(stick, sticks, wood, "Perches"))
	parent.add_child(_mm(stick, ties, wood, "Liens"))

## Mur de parcelle (brique, crépi, parpaing ou pierre de lave) de w x d centré en c, face avant vers +Z local (yaw), portail métallique.
static func parcel_wall(parent: Node3D, c: Vector2, yaw_deg: float, w: float, d: float, gate_off: float, kind: String, ground: Callable) -> void:
	var mat: StandardMaterial3D
	match kind:
		"brique":
			mat = TownMaterials.tri("large_red_bricks", 1.0, Color(0.92, 0.80, 0.72))
		"crepi":
			mat = TownMaterials.tri("plastered_wall_02", 2.5, Color(0.95, 0.85, 0.70))
		"lave":
			# pierres de lave sèches empilées (Goma) : roche grise assombrie
			mat = TownMaterials.tri("mossy_rock", 1.2, Color(0.36, 0.35, 0.34))
		_:
			mat = TownMaterials.tri("concrete_wall_006", 2.0, Color(0.85, 0.83, 0.80))
	var cap: StandardMaterial3D = TownMaterials.tri("concrete_wall_008", 2.0, Color(0.8, 0.78, 0.75))
	var gate: StandardMaterial3D = TownMaterials.tri("rusted_shutter", 1.5)
	var b: Basis = Basis(Vector3.UP, deg_to_rad(yaw_deg))
	var h: float = 2.1
	var gw: float = 3.2
	var hw: float = w * 0.5
	var hd: float = d * 0.5
	# 4 côtés : (centre local, longueur, axe x?) ; le côté avant (+Z) est coupé par le portail
	var sides: Array = []
	var left_len: float = (hw + gate_off) - gw * 0.5
	var right_len: float = (hw - gate_off) - gw * 0.5
	sides.append([Vector2(-hw + left_len * 0.5, hd), left_len, true])
	sides.append([Vector2(hw - right_len * 0.5, hd), right_len, true])
	sides.append([Vector2(0, -hd), w, true])
	sides.append([Vector2(-hw, 0), d, false])
	sides.append([Vector2(hw, 0), d, false])
	for sd in sides:
		var lc: Vector2 = sd[0]
		var ln: float = sd[1]
		if ln < 0.3:
			continue
		var wp: Vector3 = b * Vector3(lc.x, 0, lc.y)
		var gx: float = c.x + wp.x
		var gz: float = c.y + wp.z
		var ax: Vector3 = b * (Vector3(1, 0, 0) if sd[2] else Vector3(0, 0, 1))
		var y0: float = minf(ground.call(gx - ax.x * ln * 0.5, gz - ax.z * ln * 0.5), ground.call(gx + ax.x * ln * 0.5, gz + ax.z * ln * 0.5))
		var y1: float = maxf(ground.call(gx - ax.x * ln * 0.5, gz - ax.z * ln * 0.5), ground.call(gx + ax.x * ln * 0.5, gz + ax.z * ln * 0.5))
		var tot: float = (y1 - y0) + h + 0.4
		var size: Vector3 = Vector3(ln, tot, 0.22) if sd[2] else Vector3(0.22, tot, ln)
		TownMaterials.box(parent, size, Transform3D(b, Vector3(gx, y0 - 0.4 + tot * 0.5, gz)), mat)
		var csize: Vector3 = Vector3(ln + 0.06, 0.08, 0.3) if sd[2] else Vector3(0.3, 0.08, ln + 0.06)
		TownMaterials.box(parent, csize, Transform3D(b, Vector3(gx, y1 + h + 0.04, gz)), cap, false)
	# portail (deux battants, l'un entrouvert) et piliers
	var gp: Vector3 = b * Vector3(gate_off, 0, hd)
	var gy: float = ground.call(c.x + gp.x, c.y + gp.z)
	for s in [-1.0, 1.0]:
		var pp: Vector3 = b * Vector3(gate_off + s * (gw * 0.5 + 0.15), 0, hd)
		TownMaterials.box(parent, Vector3(0.4, h + 0.5, 0.4), Transform3D(b, Vector3(c.x + pp.x, gy + (h + 0.5) * 0.5 - 0.2, c.y + pp.z)), cap)
	var leaf: Vector3 = b * Vector3(gate_off - gw * 0.25, 0, hd)
	TownMaterials.box(parent, Vector3(gw * 0.5, h - 0.2, 0.06), Transform3D(b, Vector3(c.x + leaf.x, gy + (h - 0.2) * 0.5 + 0.05, c.y + leaf.z)), gate)
	var b2: Basis = b * Basis(Vector3.UP, deg_to_rad(-70.0))
	var hinge: Vector3 = b * Vector3(gate_off + gw * 0.5, 0, hd)
	var leaf2: Vector3 = hinge + b2 * Vector3(-gw * 0.25, 0, 0)
	TownMaterials.box(parent, Vector3(gw * 0.5, h - 0.2, 0.06), Transform3D(b2, Vector3(c.x + leaf2.x, gy + (h - 0.2) * 0.5 + 0.05, c.y + leaf2.z)), gate, false)

## Ligne électrique : poteaux en bois avec traverse, 3 fils avec flèche (chaînette approchée).
static func power_line(parent: Node3D, pts: Array, ground: Callable) -> void:
	var wood: StandardMaterial3D = TownMaterials.tri("rough_wood", 1.2, Color(0.55, 0.45, 0.35))
	var wire: StandardMaterial3D = TownMaterials.flat(Color(0.05, 0.05, 0.05), 0.6)
	var poles: Array[Transform3D] = []
	var arms: Array[Transform3D] = []
	var wires: Array[Transform3D] = []
	var tops: Array[Vector3] = []
	var yaws: Array[float] = []
	for i in pts.size():
		var p: Vector2 = Vector2(float(pts[i][0]), float(pts[i][1]))
		var q: Vector2 = Vector2(float(pts[mini(i + 1, pts.size() - 1)][0]), float(pts[mini(i + 1, pts.size() - 1)][1]))
		if i == pts.size() - 1:
			q = p + (p - Vector2(float(pts[i - 1][0]), float(pts[i - 1][1])))
		var yaw: float = atan2(q.x - p.x, q.y - p.y)
		var y: float = ground.call(p.x, p.y)
		poles.append(Transform3D(Basis(Vector3(0, 0, 1), randf_range(-0.03, 0.03)), Vector3(p.x, y + 4.0, p.y)))
		arms.append(Transform3D(Basis(Vector3.UP, yaw), Vector3(p.x, y + 8.4, p.y)))
		tops.append(Vector3(p.x, y + 8.5, p.y))
		yaws.append(yaw)
	for i in tops.size() - 1:
		var a: Vector3 = tops[i]
		var b: Vector3 = tops[i + 1]
		if Vector2(a.x, a.z).distance_to(Vector2(b.x, b.z)) > 80.0:
			continue
		for off in [-0.8, 0.0, 0.8]:
			var oa: Vector3 = Basis(Vector3.UP, yaws[i]) * Vector3(off, 0, 0)
			var ob: Vector3 = Basis(Vector3.UP, yaws[i + 1]) * Vector3(off, 0, 0)
			var n: int = 6
			var prev: Vector3 = a + oa
			for k in range(1, n + 1):
				var t: float = float(k) / float(n)
				var cur: Vector3 = (a + oa).lerp(b + ob, t)
				cur.y -= 4.0 * 0.9 * t * (1.0 - t)
				var mid: Vector3 = (prev + cur) * 0.5
				var dir: Vector3 = cur - prev
				var bs: Basis = Basis.looking_at(dir.normalized(), Vector3.UP) * Basis.from_scale(Vector3(1, 1, dir.length()))
				wires.append(Transform3D(bs, mid))
				prev = cur
	var pole_mesh: CylinderMesh = CylinderMesh.new()
	pole_mesh.top_radius = 0.1
	pole_mesh.bottom_radius = 0.14
	pole_mesh.height = 9.0
	pole_mesh.radial_segments = 8
	var arm_mesh: BoxMesh = BoxMesh.new()
	arm_mesh.size = Vector3(2.2, 0.12, 0.12)
	var wire_mesh: BoxMesh = BoxMesh.new()
	wire_mesh.size = Vector3(0.025, 0.025, 1.0)
	parent.add_child(_mm(pole_mesh, poles, wood, "Poteaux"))
	parent.add_child(_mm(arm_mesh, arms, wood, "Traverses_poteaux"))
	parent.add_child(_mm(wire_mesh, wires, wire, "Fils"))

static func goals(parent: Node3D, c: Vector2, yaw_deg: float, length: float, ground: Callable) -> void:
	var white: StandardMaterial3D = TownMaterials.flat(Color(0.85, 0.85, 0.82), 0.6)
	var b: Basis = Basis(Vector3.UP, deg_to_rad(yaw_deg))
	for s in [-1.0, 1.0]:
		var gc: Vector3 = b * Vector3(0, 0, s * length * 0.5)
		var y: float = ground.call(c.x + gc.x, c.y + gc.z)
		for px in [-3.6, 3.6]:
			var pp: Vector3 = b * Vector3(px, 0, s * length * 0.5)
			TownMaterials.box(parent, Vector3(0.12, 2.4, 0.12), Transform3D(b, Vector3(c.x + pp.x, y + 1.2, c.y + pp.z)), white)
		TownMaterials.box(parent, Vector3(7.4, 0.12, 0.12), Transform3D(b, Vector3(c.x + gc.x, y + 2.4, c.y + gc.z)), white, false)

static func _mm(mesh: Mesh, xfs: Array, mat: Material, nm: String) -> MultiMeshInstance3D:
	var mm: MultiMesh = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = xfs.size()
	for i in xfs.size():
		mm.set_instance_transform(i, xfs[i])
	var mi: MultiMeshInstance3D = MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = mat
	mi.name = nm
	return mi
