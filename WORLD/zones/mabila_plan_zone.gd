class_name MabilaPlanZone
extends Node3D
## Zone de référence (Forêt de Mabila) construite depuis PLANS/zone_mabila_plan.json : route, rivière, pont, village, miradors, poste.
## Le terrain est géré par le WorldStreamer (chargement par zones) ; les objets du plan sont posés une fois.

const PLAN_PATH: String = "res://PLANS/zone_mabila_plan.json"
const HOUSE_DIR: String = "res://ASSETS/models/buildings/maisons_africaines/"
const MICROBUS: String = "res://ASSETS/models/vehicles/microbus.tscn"
const TRUCK: String = "res://ASSETS/models/vehicles/camion_ravitaillement.tscn"

var streamer: WorldStreamer
var road: PlanRoad
var river: RiverSpec
var plan: Dictionary = {}
var start_pos: Vector3 = Vector3.ZERO
var objects_node: Node3D
var hiding: HidingSpots

func setup(profile: String, world_seed: int = 4242) -> void:
	TerrainSector.reset_material()
	plan = JSON.parse_string(FileAccess.get_file_as_string(PLAN_PATH))
	streamer = WorldStreamer.new()
	add_child(streamer)
	streamer.setup(profile, "dense_jungle", world_seed)
	var tp: TerrainParams = streamer.params
	tp.hill_amplitude_m = 9.0
	tp.hill_frequency = 0.002
	tp.valley_depth_m = 3.0
	tp.detail_amplitude_m = 1.2
	tp.base_height_m = 16.0
	streamer.generator = TerrainGenerator.new(tp)
	var biome: ForestBiome = streamer.biome
	var clears: Array[Vector3] = []
	for c in plan["clairieres_foret"]:
		clears.append(Vector3(float(c["x"]), float(c["z"]), float(c["r"])))
	biome.clearings = clears
	biome.road_clearance_m = 11.0
	var rp: PackedVector2Array = PackedVector2Array()
	for p in plan["route"]["points"]:
		rp.append(Vector2(float(p[0]), float(p[1])))
	road = PlanRoad.new()
	road.half_width = float(plan["route"]["largeur_m"]) * 0.5
	road.set_points(rp)
	streamer.set_road(road)
	var vp: PackedVector2Array = PackedVector2Array()
	for p in plan["riviere"]["points"]:
		vp.append(Vector2(float(p[0]), float(p[1])))
	river = RiverSpec.new()
	river.width = float(plan["riviere"]["largeur_m"])
	river.depth = float(plan["riviere"]["profondeur_m"])
	river.set_points(vp)
	streamer.generator.set_river(river)
	road.river_ref = river
	for o in plan["objets"]:
		match o["type"]:
			"poste":
				streamer.generator.add_pad(float(o["x"]), float(o["z"]), 22.0)
			"place":
				streamer.generator.add_pad(float(o["x"]), float(o["z"]), 30.0, 20.0)
			"plateforme":
				streamer.generator.add_pad(float(o["x"]), float(o["z"]), float(o["rayon"]), 20.0)
	hiding = HidingSpots.new()
	hiding.plan(streamer.generator, road, river, biome.clearings, int(plan.get("cachettes", 40)), 31337)
	for sp in hiding.spots:
		biome.clearings.append(Vector3(sp.x, sp.z, hiding.radius + 2.0))
	var d: Dictionary = _first("depart")
	start_pos = Vector3(float(d["x"]), 0.0, float(d["z"]))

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
	var water: RiverWater = RiverWater.new()
	water.build(river)
	objects_node.add_child(water)
	for o in plan["objets"]:
		var x: float = float(o["x"])
		var z: float = float(o["z"])
		match o["type"]:
			"maison":
				var scene: PackedScene = load(HOUSE_DIR + String(o["model"]) + ".gltf")
				if scene == null:
					continue
				var h: Node3D = scene.instantiate()
				h.position = Vector3(x, _house_height(x, z, float(o["yaw"])), z)
				h.rotation.y = deg_to_rad(float(o["yaw"]))
				objects_node.add_child(h)
			"etal":
				var st: MarketStall = MarketStall.new()
				objects_node.add_child(st)
				st.build(int(String(o["name"]).split(" ")[1]))
				st.position = Vector3(x, ground(x, z), z)
				st.rotation.y = PI if int(String(o["name"]).split(" ")[1]) > 4 else 0.0
			"mirador":
				var t: Watchtower = Watchtower.new()
				objects_node.add_child(t)
				t.build(9.0 if float(o.get("hauteur_m", 8)) > 8.0 else 7.0)
				t.position = Vector3(x, ground(x, z) - 0.3, z)
			"poste":
				var cp: Checkpoint = Checkpoint.new()
				objects_node.add_child(cp)
				var s: float = road.nearest(x, z).y
				var p2: Vector2 = road.point_at(s)
				cp.position = Vector3(p2.x, ground(p2.x, p2.y), p2.y)
				cp.rotation.y = road.yaw_at(s)
			"vehicule":
				var path: String = MICROBUS if String(o["name"]).contains("minibus") or String(o["name"]).contains("microbus") else TRUCK
				var scn: PackedScene = load(path)
				if scn != null:
					var v: Node3D = scn.instantiate()
					var s2: float = road.nearest(x, z).y
					var q: Vector2 = road.point_at(s2)
					v.position = Vector3(q.x + 1.6, ground(q.x, q.y), q.y)
					v.rotation.y = road.yaw_at(s2)
					v.add_to_group("vehicule_gare")   # le jeu (GAME/monde) les rend conduisibles
					v.set_meta("modele", "microbus" if path == MICROBUS else "camion")
					objects_node.add_child(v)
	_build_bridge()
	objects_node.add_child(hiding)
	hiding.build(streamer.generator)

func _house_height(x: float, z: float, yaw_deg: float) -> float:
	var hi: float = -INF
	var lo: float = INF
	for dx in [-3.5, 3.5]:
		for dz in [-3.0, 3.0]:
			var g: float = ground(x + dx, z + dz)
			hi = maxf(hi, g)
			lo = minf(lo, g)
	return lerpf(lo, hi, 0.65) + 0.05

func _build_bridge() -> void:
	var b: Dictionary = _first("pont")
	var bx: float = float(b["x"])
	var bz: float = float(b["z"])
	var s: float = road.nearest(bx, bz).y
	for k in 60:
		var ss: float = s + float(k - 30) * 0.5
		var q: Vector2 = road.point_at(ss)
		if river.distance_to(q.x, q.y) < river.distance_to(road.point_at(s).x, road.point_at(s).y):
			s = ss
	var c: Vector2 = road.point_at(s)
	var yaw: float = road.yaw_at(s)
	var fwd: Vector2 = Vector2(sin(yaw), cos(yaw))
	var length: float = float(b.get("longueur_m", 18.0))
	var a0: Vector2 = c - fwd * (length * 0.5 + 1.5)
	var a1: Vector2 = c + fwd * (length * 0.5 + 1.5)
	var deck_y: float = road.road_height_at(c.x, c.y) + 0.15
	var br: PlankBridge = PlankBridge.new()
	br.length = length
	objects_node.add_child(br)
	br.build(maxf(deck_y - minf(ground(a0.x, a0.y), ground(a1.x, a1.y)), 1.0) + 1.5)
	br.position = Vector3(c.x, deck_y, c.y)
	br.rotation.y = yaw
