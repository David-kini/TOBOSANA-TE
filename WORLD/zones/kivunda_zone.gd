class_name KivundaZone
extends Node3D
## Carte « Kivunda et la ville » construite depuis PLANS/zone_kivunda_plan.json (TOOLS/plan_zone_kivunda.py) :
## village de Kivunda sur sa colline, rivière Luhoma, pont en arc, ville en damier avec avenue goudronnée.
## Le terrain et la forêt sont chargés par zones (WorldStreamer) ; les bâtiments sont regroupés par modèle
## (MultiMesh : quelques centaines d'appels de dessin pour ~400 bâtiments), chacun avec une collision en boîte.

const PLAN_PATH: String = "res://PLANS/zone_kivunda_plan.json"
const HOUSE_DIR: String = "res://ASSETS/models/buildings/maisons_africaines/"
const TOWN_DIR: String = "res://ASSETS/models/buildings/"
const VEH_DIR: String = "res://ASSETS/models/vehicles/ville/"
const MICROBUS: String = "res://ASSETS/models/vehicles/microbus.tscn"
const TRUCK: String = "res://ASSETS/models/vehicles/camion_ravitaillement.tscn"
const VEG: String = "res://ASSETS/models/vegetation/"

var streamer: WorldStreamer
var road: PlanRoad
var river: RiverSpec
var streets: StreetNet
var plan: Dictionary = {}
var start_pos: Vector3 = Vector3.ZERO
var objects_node: Node3D
var bridge_center: Vector2 = Vector2.ZERO
var bridge_yaw: float = 0.0
var deck_h: float = 0.0
var building_count: int = 0
var vehicle_count: int = 0
var hiding: HidingSpots = null
var banana_count: int = 0
var grass_count: int = 0  ## pas encore de cachettes sur cette carte

func setup(profile: String, world_seed: int = 7311) -> void:
	plan = JSON.parse_string(FileAccess.get_file_as_string(PLAN_PATH))
	streamer = WorldStreamer.new()
	add_child(streamer)
	streamer.setup(profile, "light_forest", world_seed)
	var tp: TerrainParams = streamer.params
	tp.hill_amplitude_m = 6.0
	tp.hill_frequency = 0.003
	tp.valley_depth_m = 2.0
	tp.detail_amplitude_m = 0.8
	tp.base_height_m = 30.0
	tp.farm_height_max_m = 400.0      ## latérite partout où la forêt ne domine pas
	tp.forest_weight_bias = 0.92      ## herbe et litière hors des zones bâties (paysage vert des photos)
	tp.rock_slope_deg = 34.0
	streamer.generator = TerrainGenerator.new(tp)
	streamer.extra_radius_cells = 2   ## vue lointaine : le village voit la ville (cellules lointaines en basse résolution)
	var gen: TerrainGenerator = streamer.generator
	gen.relief = KivundaRelief.new()
	gen.road_laterite = true
	var gm: Material = TerrainSector.get_material()
	if gm is ShaderMaterial:
		# sol de village : vraie latérite rouge à cailloux, herbe à feuilles sèches par plaques (Poly Haven CC0)
		var sm: ShaderMaterial = gm
		var td: String = "res://ASSETS/textures/terrain/"
		sm.set_shader_parameter("tex_dirt", load(td + "red_laterite_soil_stones/red_laterite_soil_stones_Diffuse_1k.jpg"))
		sm.set_shader_parameter("tex_dirt_n", load(td + "red_laterite_soil_stones/red_laterite_soil_stones_nor_gl_1k.jpg"))
		sm.set_shader_parameter("laterite_tint", Vector3(1.25, 1.05, 0.95))
		sm.set_shader_parameter("tex_grass", load(td + "leafy_grass/leafy_grass_Diffuse_1k.jpg"))
		sm.set_shader_parameter("tex_grass_n", load(td + "leafy_grass/leafy_grass_nor_gl_1k.jpg"))
		sm.set_shader_parameter("grass_tint", Vector3(0.60, 1.05, 0.42))
		sm.set_shader_parameter("grass_amount", 0.9)
	gen.urban = [Vector3(255, 590, 175), Vector3(835, 515, 215)] as Array[Vector3]
	gen.urban_keep = 0.8
	var biome: ForestBiome = streamer.biome
	var clears: Array[Vector3] = []
	for c in plan["clairieres_foret"]:
		clears.append(Vector3(float(c["x"]), float(c["z"]), float(c["r"])))
	biome.clearings = clears
	biome.road_clearance_m = 9.0
	biome.spacing_m = 7.0
	biome.real_keep = 0.85
	biome.canopy_threshold = -0.12          ## bosquets denses séparés par des champs et des friches (~55 % ouvert)
	biome.canopy_noise_freq = 0.02
	biome.big_tree_scale = 0.62             ## arbres de 15 à 22 m (manguiers, avocatiers) et non géants de jungle
	biome.real_weights = [0.7, 0.7, 1.0, 0.8, 0.9] as Array[float]
	# route principale
	road = PlanRoad.new()
	road.half_width = float(plan["route"]["largeur_m"]) * 0.5
	road.set_points(_pts(plan["route"]["points"]))
	streamer.set_road(road)
	# rues
	streets = StreetNet.new()
	for s in plan["rues"]:
		streets.add_polyline(_pts(s["points"]), float(s["largeur_m"]), String(s["revetement"]) == "goudron")
	gen.streets = streets
	# rivière
	river = RiverSpec.new()
	river.width = float(plan["riviere"]["largeur_m"])
	river.depth = float(plan["riviere"]["profondeur_m"])
	river.bank = 12.0
	river.set_points(_pts(plan["riviere"]["points"]))
	gen.set_river(river)
	# pont haut : le tablier passe à 8 m au-dessus de l'eau, la route monte en rampe de part et d'autre
	var b: Dictionary = _first("pont_arc")
	bridge_center = Vector2(float(b["x"]), float(b["z"]))
	var bs: float = road.nearest(bridge_center.x, bridge_center.y).y
	bridge_center = road.point_at(bs)
	bridge_yaw = road.yaw_at(bs)
	var lvl: float = river.level_at_s(river.nearest(bridge_center.x, bridge_center.y).y)
	deck_h = lvl + 8.0
	road.bridge_s = bs
	road.bridge_h = deck_h
	road.bridge_half = float(b.get("longueur_m", 60.0)) * 0.5 + 2.0
	# plateformes : centre-ville, place du marché, parvis, cour d'école
	gen.add_pad(840.0, 510.0, 195.0, 45.0)
	for o in plan["objets"]:
		if o["type"] == "place" and float(o.get("rayon", 0)) > 0.0:
			gen.add_pad(float(o["x"]), float(o["z"]), float(o["rayon"]), 18.0)
		elif o["type"] == "terrain_foot":
			gen.add_pad(float(o["x"]), float(o["z"]), 30.0, 16.0)
	# terrasses des maisons et parcelles (terrain nivelé sous chaque bâtiment, talus de 6 m)
	for o in plan["objets"]:
		match String(o["type"]):
			"batiment":
				var e: Array = o.get("emprise", [8.0, 8.0])
				gen.add_house_pad(float(o["x"]), float(o["z"]), 0.5 * Vector2(float(e[0]), float(e[1])).length() * 0.85, 6.0)
			"parcelle":
				gen.add_house_pad(float(o["x"]), float(o["z"]), 0.5 * Vector2(float(o["largeur"]), float(o["profondeur"])).length() * 0.8, 5.0)
	var d: Dictionary = _first("depart")
	start_pos = Vector3(float(d["x"]), 0.0, float(d["z"]))

func _pts(arr: Array) -> PackedVector2Array:
	var out: PackedVector2Array = PackedVector2Array()
	for p in arr:
		out.append(Vector2(float(p[0]), float(p[1])))
	return out

func _first(kind: String) -> Dictionary:
	for o in plan["objets"]:
		if o["type"] == kind:
			return o
	return {}

func ground(x: float, z: float) -> float:
	return streamer.generator.height_at(x, z)

## À appeler une fois que le terrain autour du joueur est chargé.
func build_objects() -> void:
	objects_node = Node3D.new()
	objects_node.name = "ObjetsDuPlan"
	add_child(objects_node)
	var far: FarBackdrop = FarBackdrop.new()
	far.build(streamer.generator, Vector2(512, 512))
	objects_node.add_child(far)
	var water: RiverWater = RiverWater.new()
	water.build(river)
	objects_node.add_child(water)
	_build_bridge()
	_build_paving()
	_build_buildings()
	var gcall: Callable = Callable(self, "ground")
	TownMaterials.begin_batch()
	var k: int = 0
	for o in plan["objets"]:
		k += 1
		match String(o["type"]):
			"parcelle":
				TownProps.parcel_wall(objects_node, Vector2(float(o["x"]), float(o["z"])), float(o["yaw"]), float(o["largeur"]), float(o["profondeur"]), float(o["portail"]), String(o["mur"]), gcall)
			"terrain_foot":
				TownProps.goals(objects_node, Vector2(float(o["x"]), float(o["z"])), float(o["yaw"]), 52.0, gcall)
	TownMaterials.end_batch(objects_node, 700.0)
	for o in plan["objets"]:
		k += 1
		var x: float = float(o["x"])
		var z: float = float(o["z"])
		match String(o["type"]):
			"etal":
				var st: MarketStall = MarketStall.new()
				objects_node.add_child(st)
				st.build(int(o.get("variante", 0)))
				st.position = Vector3(x, ground(x, z), z)
				st.rotation.y = deg_to_rad(float(o["yaw"]))
			"cloture":
				TownProps.fence(objects_node, _pts(o["points"]), gcall, o.get("ouvertures", []), k)
			"ligne_electrique":
				TownProps.power_line(objects_node, o["points"], gcall)
			"vehicule":
				_vehicle(String(o["model"]), x, z, float(o["yaw"]))
			"champ":
				_field(x, z, float(o["yaw"]), o["taille"], k)
			"arbre_isole":
				_lone_tree(x, z, float(o.get("echelle", 7.0)), String(o.get("nom", "")).contains("jacaranda"))
	_build_bananas()
	_build_grass()
	_build_river_rocks()

# ---------------------------------------------------------------------------
func _build_bridge() -> void:
	var br: ArchBridge = ArchBridge.new()
	var b: Dictionary = _first("pont_arc")
	br.length = float(b.get("longueur_m", 60.0))
	br.width = float(b.get("largeur_m", 9.5))
	br.arches = int(b.get("arches", 3))
	objects_node.add_child(br)
	var bed: float = river.level_at_s(river.nearest(bridge_center.x, bridge_center.y).y) - river.depth
	br.build(deck_h - bed)
	br.position = Vector3(bridge_center.x, deck_h + 0.05, bridge_center.y)
	br.rotation.y = bridge_yaw - PI * 0.5

## Chaussées goudronnées (avenue de la ville, rue centrale) avec trottoirs et bordures.
func _build_paving() -> void:
	var asphalt: StandardMaterial3D = TownMaterials.tri("asphalt_02", 4.0, Color(0.78, 0.76, 0.74), 0.95)
	var walk: StandardMaterial3D = TownMaterials.tri("concrete_pavers", 2.5, Color(0.85, 0.80, 0.74))
	var curb: StandardMaterial3D = TownMaterials.tri("concrete_wall_008", 1.5, Color(0.85, 0.85, 0.82))
	var lines: Array = []
	var rp: PackedVector2Array = PackedVector2Array()
	for p in plan["route"]["points"]:
		if float(p[0]) >= 625.0:
			rp.append(Vector2(float(p[0]), float(p[1])))
	lines.append([rp, float(plan["route"]["largeur_m"]) * 0.5 + 1.5, Vector2(690, 1000)])
	for s in plan["rues"]:
		if String(s["revetement"]) == "goudron":
			lines.append([_pts(s["points"]), float(s["largeur_m"]) * 0.5, Vector2(-1, -1)])
	for l in lines:
		var pts: PackedVector2Array = l[0]
		var hw: float = l[1]
		var walk_x: Vector2 = l[2]
		_ribbon(pts, -hw, hw, 0.05, asphalt, Vector2(-INF, INF), false)
		# trottoirs surélevés (dans le centre) : dalles + bordure
		for side in [-1.0, 1.0]:
			_ribbon(pts, side * hw, side * (hw + 3.2), 0.2, walk, walk_x if walk_x.x > 0.0 else Vector2(-INF, INF), true)

func _ribbon(pts: PackedVector2Array, off0: float, off1: float, lift: float, mat: Material, x_range: Vector2, curb_face: bool) -> void:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var any: bool = false
	for i in pts.size() - 1:
		var a: Vector2 = pts[i]
		var b: Vector2 = pts[i + 1]
		var L: float = a.distance_to(b)
		var dir: Vector2 = (b - a) / L
		var nrm: Vector2 = Vector2(-dir.y, dir.x)
		var n: int = maxi(1, int(L / 1.5))
		for k in n:
			var p0: Vector2 = a + dir * (L * float(k) / float(n))
			var p1: Vector2 = a + dir * (L * float(k + 1) / float(n))
			if (p0.x < x_range.x or p0.x > x_range.y) and (p1.x < x_range.x or p1.x > x_range.y):
				continue
			if _near_cross(p0, p1, x_range):
				continue
			var q: Array[Vector3] = []
			for pp in [[p0, off0], [p1, off0], [p1, off1], [p0, off1]]:
				var v: Vector2 = (pp[0] as Vector2) + nrm * float(pp[1])
				q.append(Vector3(v.x, ground(v.x, v.y) + lift, v.y))
			# subdivision en travers (tous les 1,5 m) : le ruban suit le terrain sans être percé par lui
			var na: int = maxi(1, int(ceil(absf(off1 - off0) / 1.5)))
			for m in na:
				var f0: float = float(m) / float(na)
				var f1: float = float(m + 1) / float(na)
				var a0: Vector2 = p0 + nrm * lerpf(off0, off1, f0)
				var a1: Vector2 = p1 + nrm * lerpf(off0, off1, f0)
				var b1: Vector2 = p1 + nrm * lerpf(off0, off1, f1)
				var b0: Vector2 = p0 + nrm * lerpf(off0, off1, f1)
				var va: Vector3 = Vector3(a0.x, ground(a0.x, a0.y) + lift, a0.y)
				var vb: Vector3 = Vector3(a1.x, ground(a1.x, a1.y) + lift, a1.y)
				var vc: Vector3 = Vector3(b1.x, ground(b1.x, b1.y) + lift, b1.y)
				var vd: Vector3 = Vector3(b0.x, ground(b0.x, b0.y) + lift, b0.y)
				_tri(st, va, vc, vb)
				_tri(st, va, vd, vc)
			if curb_face:
				# face verticale de la bordure côté chaussée
				var c0: Vector3 = q[0]
				var c1: Vector3 = q[1]
				_tri(st, c0, c1 - Vector3(0, lift + 0.05, 0), c1)
				_tri(st, c0, c0 - Vector3(0, lift + 0.05, 0), c1 - Vector3(0, lift + 0.05, 0))
			any = true
	if not any:
		return
	st.generate_normals()
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = st.commit()
	var m2: StandardMaterial3D = (mat as StandardMaterial3D).duplicate()
	m2.cull_mode = BaseMaterial3D.CULL_DISABLED
	mi.material_override = m2
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	objects_node.add_child(mi)
	if curb_face:
		mi.create_trimesh_collision()

## Pas de trottoir en travers des carrefours.
func _near_cross(p0: Vector2, p1: Vector2, x_range: Vector2) -> bool:
	if x_range.x == -INF:
		return false
	var m: Vector2 = (p0 + p1) * 0.5
	return streets.edge_distance(m.x, m.y) < 4.0 and absf(m.y - 500.0) < 12.0 and _cross_street(m)

func _cross_street(m: Vector2) -> bool:
	for s in plan["rues"]:
		var p: Array = s["points"]
		if absf(float(p[0][0]) - float(p[p.size() - 1][0])) < 1.0 and absf(m.x - float(p[0][0])) < float(s["largeur_m"]) * 0.5 + 3.5:
			return true
	return false

func _tri(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3) -> void:
	st.add_vertex(a)
	st.add_vertex(b)
	st.add_vertex(c)

# ---------------------------------------------------------------------------
## Bâtiments : un MultiMesh par (modèle, partie), une collision en boîte par bâtiment.
func _build_buildings() -> void:
	var groups: Dictionary = {}   # chemin -> Array[Transform3D]
	for o in plan["objets"]:
		var t: String = o["type"]
		if t != "batiment" and t != "kiosque":
			continue
		var model: String = "ville/kiosque" if t == "kiosque" else String(o["model"])
		var path: String = (TOWN_DIR + model + ".gltf") if model.begins_with("ville/") else (HOUSE_DIR + model + ".gltf")
		if not groups.has(path):
			groups[path] = []
		var yaw: float = deg_to_rad(float(o["yaw"]))
		(groups[path] as Array).append([float(o["x"]), float(o["z"]), yaw])
	var body: StaticBody3D = StaticBody3D.new()
	body.name = "CollisionsBatiments"
	objects_node.add_child(body)
	for path in groups:
		var plist: Array[Dictionary] = ModelBatch.parts(path)
		if plist.is_empty():
			continue
		var aabb: AABB = AABB()
		var first: bool = true
		for part in plist:
			var bb: AABB = (part["xform"] as Transform3D) * (part["mesh"] as Mesh).get_aabb()
			aabb = bb if first else aabb.merge(bb)
			first = false
		var xfs: Array[Transform3D] = []
		for e in groups[path]:
			var x: float = e[0]
			var z: float = e[1]
			var yaw: float = e[2]
			var bas: Basis = Basis(Vector3.UP, yaw)
			var y: float = _seat_height(x, z, bas, aabb)
			var xf: Transform3D = Transform3D(bas, Vector3(x, y, z))
			xfs.append(xf)
			var cs: CollisionShape3D = CollisionShape3D.new()
			var sh: BoxShape3D = BoxShape3D.new()
			var hb: AABB = AABB(Vector3(aabb.position.x, 0.0, aabb.position.z), Vector3(aabb.size.x, aabb.end.y, aabb.size.z))
			sh.size = Vector3(hb.size.x * 0.92, hb.size.y, hb.size.z * 0.92)
			cs.shape = sh
			cs.transform = Transform3D(bas, xf * hb.get_center())
			body.add_child(cs)
			building_count += 1
		var crng: RandomNumberGenerator = RandomNumberGenerator.new()
		crng.seed = hash(path)
		var tints: Array[Color] = []
		for i in xfs.size():
			# légère variation par bâtiment (salissure, peinture plus ou moins passée) : moins de répétition visible
			var k: float = crng.randf_range(0.86, 1.04)
			tints.append(Color(k * crng.randf_range(0.97, 1.03), k, k * crng.randf_range(0.94, 1.0)))
		for pi in plist.size():
			var part: Dictionary = plist[pi]
			var mesh: Mesh = (part["mesh"] as Mesh).duplicate()
			for si in mesh.get_surface_count():
				var sm: Material = mesh.surface_get_material(si)
				if sm is BaseMaterial3D:
					var m2: BaseMaterial3D = (sm as BaseMaterial3D).duplicate()
					m2.vertex_color_use_as_albedo = true
					mesh.surface_set_material(si, m2)
			var mm: MultiMesh = MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.use_colors = true
			mm.mesh = mesh
			mm.instance_count = xfs.size()
			for i in xfs.size():
				mm.set_instance_transform(i, xfs[i] * (part["xform"] as Transform3D))
				mm.set_instance_color(i, tints[i])
			var mi: MultiMeshInstance3D = MultiMeshInstance3D.new()
			mi.multimesh = mm
			mi.name = path.get_file().get_basename() + "_%d" % pi
			objects_node.add_child(mi)

## Altitude d'assise : un peu au-dessus du point bas (les fondations descendent de 0,6 m sous le sol).
func _seat_height(x: float, z: float, bas: Basis, aabb: AABB) -> float:
	var lo: float = INF
	var hi: float = -INF
	for fx in [0.1, 0.5, 0.9]:
		for fz in [0.1, 0.5, 0.9]:
			var lp: Vector3 = Vector3(aabb.position.x + aabb.size.x * fx, 0.0, aabb.position.z + aabb.size.z * fz)
			var wp: Vector3 = bas * lp
			var g: float = ground(x + wp.x, z + wp.z)
			lo = minf(lo, g)
			hi = maxf(hi, g)
	return maxf(lo + 0.05, hi - 0.45)

# ---------------------------------------------------------------------------
func _vehicle(model: String, x: float, z: float, yaw_deg: float) -> void:
	var node: Node3D
	if model == "microbus" or model == "camion":
		var scn: PackedScene = load(MICROBUS if model == "microbus" else TRUCK)
		if scn == null:
			return
		node = scn.instantiate()
	else:
		var ps: PackedScene = load(VEH_DIR + model + ".gltf")
		if ps == null:
			return
		var sb: StaticBody3D = StaticBody3D.new()
		var inst: Node3D = ps.instantiate()
		sb.add_child(inst)
		var aabb: AABB = _scene_aabb(inst)
		var cs: CollisionShape3D = CollisionShape3D.new()
		var sh: BoxShape3D = BoxShape3D.new()
		sh.size = aabb.size * 0.95
		cs.shape = sh
		cs.position = aabb.get_center()
		sb.add_child(cs)
		node = sb
	var yaw: float = deg_to_rad(yaw_deg)
	var fwd: Vector3 = Basis(Vector3.UP, yaw) * Vector3(0, 0, 1.6)
	var yf: float = ground(x + fwd.x, z + fwd.z)
	var yr: float = ground(x - fwd.x, z - fwd.z)
	node.position = Vector3(x, (yf + yr) * 0.5 + 0.02, z)
	node.rotation = Vector3(-atan2(yf - yr, 3.2), yaw, 0.0)
	objects_node.add_child(node)
	vehicle_count += 1

func _scene_aabb(n: Node) -> AABB:
	var out: AABB = AABB()
	var first: bool = true
	for c in n.find_children("*", "MeshInstance3D", true, false):
		var mi: MeshInstance3D = c
		var bb: AABB = mi.transform * mi.mesh.get_aabb()
		out = bb if first else out.merge(bb)
		first = false
	return out

## Champ cultivé : rangées de plants (arbustes Poly Haven réduits) sur latérite.
func _field(x: float, z: float, yaw_deg: float, size: Array, seed_v: int) -> void:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = seed_v
	var plist: Array[Dictionary] = ModelBatch.parts(VEG + "shrub_03/shrub_03_1k.gltf")
	if plist.is_empty():
		return
	var w: float = float(size[0])
	var d: float = float(size[1])
	var bas: Basis = Basis(Vector3.UP, deg_to_rad(yaw_deg))
	var xfs: Array[Transform3D] = []
	var row: float = -d * 0.5 + 1.0
	while row < d * 0.5 - 1.0:
		var col: float = -w * 0.5 + 1.0
		while col < w * 0.5 - 1.0:
			var lp: Vector3 = bas * Vector3(col + rng.randf_range(-0.2, 0.2), 0, row)
			var px: float = x + lp.x
			var pz: float = z + lp.z
			var s: float = rng.randf_range(0.55, 0.85)
			xfs.append(Transform3D(Basis(Vector3.UP, rng.randf_range(0, TAU)).scaled(Vector3(s, s * 1.3, s)), Vector3(px, ground(px, pz) - 0.05, pz)))
			col += rng.randf_range(1.0, 1.3)
		row += 1.6
	for part in plist:
		var mm: MultiMesh = MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = part["mesh"]
		mm.instance_count = xfs.size()
		for i in xfs.size():
			mm.set_instance_transform(i, xfs[i] * (part["xform"] as Transform3D))
		var mi: MultiMeshInstance3D = MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.visibility_range_end = 350.0
		objects_node.add_child(mi)

## Bananiers : touffes de 2 à 5 pieds derrière et à côté des maisons du village et des parcelles (comme sur les photos).
func _build_bananas() -> void:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 424242
	var per_var: Array = [{}, {}, {}, {}]
	for o in plan["objets"]:
		var t: String = o["type"]
		if not ((t == "batiment" and not String(o["model"]).begins_with("ville/")) or t == "champ"):
			continue
		var x: float = float(o["x"])
		var z: float = float(o["z"])
		var clumps: int = rng.randi_range(0, 2) if t == "batiment" else 6
		if t == "batiment" and x > 600.0:
			clumps = 1 if rng.randf() < 0.35 else 0
		for c in clumps:
			var a: float = rng.randf_range(0, TAU)
			var dist: float = rng.randf_range(7.5, 11.0) if t == "batiment" else rng.randf_range(0.0, 20.0)
			var cx: float = x + cos(a) * dist
			var cz: float = z + sin(a) * dist
			if streets.edge_distance(cx, cz) < 2.5 or road.distance_to_road(cx, cz) < road.half_width + 2.5:
				continue
			for k in rng.randi_range(2, 5):
				var px: float = cx + rng.randf_range(-1.8, 1.8)
				var pz: float = cz + rng.randf_range(-1.8, 1.8)
				var s: float = rng.randf_range(1.1, 1.55)
				var xf: Transform3D = Transform3D(Basis(Vector3.UP, rng.randf_range(0, TAU)).scaled(Vector3(s, s, s)), Vector3(px, ground(px, pz) - 0.05, pz))
				var vv: int = rng.randi_range(0, 3)
				var cell: Vector2i = Vector2i(int(px / 128.0), int(pz / 128.0))
				if not (per_var[vv] as Dictionary).has(cell):
					per_var[vv][cell] = []
				(per_var[vv][cell] as Array).append(xf)
	for v in 4:
		for cell in per_var[v]:
			_banana_mm(v, per_var[v][cell])

func _banana_mm(v: int, arr: Array) -> void:
	if not arr.is_empty():
		var mm: MultiMesh = MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = BananaFactory.make(v)
		mm.instance_count = arr.size()
		for i in arr.size():
			mm.set_instance_transform(i, arr[i])
		var mi: MultiMeshInstance3D = MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.material_override = BananaFactory.material()
		mi.visibility_range_end = 450.0
		mi.name = "Bananiers_%d" % v
		objects_node.add_child(mi)
		banana_count += arr.size()

## Rochers dans le lit et sur les berges de la Luhoma (rapides en aval du pont, comme sur la photo aérienne).
func _build_river_rocks() -> void:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 2024
	var sm: SphereMesh = SphereMesh.new()
	sm.radial_segments = 12
	sm.rings = 6
	var arr: Array = sm.get_mesh_arrays()
	var verts: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var noise: FastNoiseLite = FastNoiseLite.new()
	noise.frequency = 1.8
	for i in verts.size():
		var v: Vector3 = verts[i]
		verts[i] = v * (1.0 + 0.35 * noise.get_noise_3dv(v * 2.0)) * Vector3(1.0, 0.62, 1.0)
	arr[Mesh.ARRAY_VERTEX] = verts
	arr[Mesh.ARRAY_NORMAL] = null
	arr[Mesh.ARRAY_TANGENT] = null
	var st: SurfaceTool = SurfaceTool.new()
	st.create_from_arrays(arr)
	st.generate_normals()
	var rock_mesh: ArrayMesh = st.commit()
	var xfs: Array[Transform3D] = []
	var bs: float = river.nearest(bridge_center.x, bridge_center.y).y
	var s: float = 0.0
	while s < river.total_length:
		var p: Vector2 = river.point_at(s)
		var a: Vector2 = river.point_at(s + 2.0) - river.point_at(s - 2.0)
		var nrm: Vector2 = Vector2(-a.y, a.x).normalized()
		var rapids: bool = s > bs + 25.0 and s < bs + 140.0
		var n: int = 6 if rapids else 2
		for k in n:
			var off: float = rng.randf_range(-1.0, 1.0) * (river.width * 0.5 + (2.0 if not rapids else -1.0))
			if not rapids and absf(off) < river.width * 0.3:
				off = signf(off + 0.01) * river.width * rng.randf_range(0.3, 0.55)
			var q: Vector2 = p + nrm * off
			var r: float = rng.randf_range(0.4, 1.3) * (1.3 if rapids else 1.0)
			var y: float = minf(ground(q.x, q.y), river.level_at_s(s)) - r * 0.25
			var b: Basis = Basis(Vector3.UP, rng.randf_range(0, TAU)).scaled(Vector3(r * rng.randf_range(0.8, 1.4), r, r))
			xfs.append(Transform3D(b, Vector3(q.x, y, q.y)))
		s += 9.0 if not rapids else 4.0
	var mm: MultiMesh = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = rock_mesh
	mm.instance_count = xfs.size()
	for i in xfs.size():
		mm.set_instance_transform(i, xfs[i])
	var mi: MultiMeshInstance3D = MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = TownMaterials.tri("concrete_wall_006", 2.0, Color(0.85, 0.85, 0.85))
	mi.name = "RochersRiviere"
	objects_node.add_child(mi)

## Herbe et petites plantes dans les zones bâties (hors rues, cours et bâtiments) : la latérite reste visible par plaques.
func _build_grass() -> void:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 77
	var mask: FastNoiseLite = FastNoiseLite.new()
	mask.seed = 5
	mask.frequency = 0.035
	var models: Array = [["fern_02", 0.9, 1.6], ["calathea_orbifolia_01", 1.2, 2.2], ["shrub_03", 0.5, 1.0], ["shrub_04", 0.5, 1.1]]
	var per: Array = [{}, {}, {}, {}]   ## par modèle : cellule de 64 m -> transformations (visibilité par cellule)
	var foot: Array[Vector3] = []
	for c in plan["clairieres_foret"]:
		foot.append(Vector3(float(c["x"]), float(c["z"]), float(c["r"]) - 3.5))
	for u in streamer.generator.urban:
		var n: int = int(PI * u.z * u.z * 0.22)
		for i in n:
			var a: float = rng.randf_range(0, TAU)
			var r: float = sqrt(rng.randf()) * u.z
			var x: float = u.x + cos(a) * r
			var z: float = u.y + sin(a) * r
			if mask.get_noise_2d(x, z) < -0.15:
				continue
			if streets.edge_distance(x, z) < 4.0 or road.distance_to_road(x, z) < road.half_width + 4.0:
				continue
			if river.distance_to(x, z) < river.width * 0.5 + 2.0:
				continue
			var inside: bool = false
			for f in foot:
				if absf(f.x - x) < f.z and absf(f.y - z) < f.z and Vector2(x - f.x, z - f.y).length() < f.z * 0.72:
					inside = true
					break
			if inside:
				continue
			var k: int = 0 if rng.randf() < 0.45 else (1 if rng.randf() < 0.7 else rng.randi_range(2, 3))
			var s: float = rng.randf_range(models[k][1], models[k][2]) * (1.0 if mask.get_noise_2d(x, z) > 0.2 else 0.7)
			var cell: Vector2i = Vector2i(int(x / 64.0), int(z / 64.0))
			if not (per[k] as Dictionary).has(cell):
				per[k][cell] = []
			(per[k][cell] as Array).append(Transform3D(Basis(Vector3.UP, rng.randf_range(0, TAU)).scaled(Vector3(s, s, s)), Vector3(x, ground(x, z) - 0.03, z)))
	for k in 4:
		var plist: Array[Dictionary] = ModelBatch.parts(VEG + "%s/%s_1k.gltf" % [models[k][0], models[k][0]])
		for cell in per[k]:
			var arr: Array = per[k][cell]
			for part in plist:
				var mm: MultiMesh = MultiMesh.new()
				mm.transform_format = MultiMesh.TRANSFORM_3D
				mm.mesh = part["mesh"]
				mm.instance_count = arr.size()
				for i in arr.size():
					mm.set_instance_transform(i, (arr[i] as Transform3D) * (part["xform"] as Transform3D))
				var mi: MultiMeshInstance3D = MultiMeshInstance3D.new()
				mi.multimesh = mm
				mi.visibility_range_end = 150.0
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				objects_node.add_child(mi)
			grass_count += arr.size()

func _lone_tree(x: float, z: float, s: float, jacaranda: bool = false) -> void:
	var plist: Array[Dictionary] = ModelBatch.parts_runtime(VEG + "island_tree_03/island_tree_03_lod0.arbre")
	for part in plist:
		var mi: MeshInstance3D = MeshInstance3D.new()
		mi.mesh = part["mesh"]
		if jacaranda:
			# feuillage teinté mauve (jacaranda en fleurs) : on teinte les surfaces à transparence (feuilles)
			for si in (part["mesh"] as Mesh).get_surface_count():
				var sm: Material = (part["mesh"] as Mesh).surface_get_material(si)
				if sm is BaseMaterial3D and (sm as BaseMaterial3D).transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
					var m2: BaseMaterial3D = (sm as BaseMaterial3D).duplicate()
					m2.albedo_color = Color(0.78, 0.55, 1.25)
					mi.set_surface_override_material(si, m2)
		mi.transform = Transform3D(Basis().scaled(Vector3(s, s * 1.2, s)), Vector3(x, ground(x, z) - 0.1, z)) * (part["xform"] as Transform3D)
		objects_node.add_child(mi)
