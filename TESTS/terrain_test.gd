extends SceneTree
## Test du terrain KIVUNDA_TILE_001. Lancer :
##   godot --headless --path . -s TESTS/terrain_test.gd
## Écrit REPORTS/terrain_results.json. Code de sortie 1 si un test échoue.
## Limite : en mode headless le rendu est désactivé, donc aucun FPS n'est mesuré ici.

const Profiles = preload("res://PROFILES/quality_profiles.gd")

var results: Dictionary = {"tests": [], "metrics": {}}
var failures: int = 0

func _initialize() -> void:
	_run()

func check(name: String, ok: bool, detail: String = "") -> void:
	results["tests"].append({"name": name, "ok": ok, "detail": detail})
	if not ok:
		failures += 1
	print(("PASS " if ok else "FAIL ") + name + (" | " + detail if detail != "" else ""))

func _make_tile(profile: String, p: TerrainParams) -> TerrainTile:
	var tile: TerrainTile = TerrainTile.new()
	root.add_child(tile)
	tile.setup(p, profile)
	return tile

func _run() -> void:
	var p: TerrainParams = TerrainParams.new()

	# 1. Dimensions
	check("dimension tuile 512x512", p.tile_size_m == 512.0)
	check("16 secteurs", p.sector_count() == 16)
	check("secteur 128 m", p.sector_size_m() == 128.0)
	var tile: TerrainTile = _make_tile("PC_ULTRA", p)
	var all_ok: bool = true
	var area: float = 0.0
	for iz in 4:
		for ix in 4:
			var s: TerrainSector = tile.load_sector(ix, iz, Vector2i(ix, iz))
			var aabb: AABB = (s.get_node("Mesh") as MeshInstance3D).mesh.get_aabb()
			var r: Rect2 = s.sector_rect(p)
			var okx: bool = is_equal_approx(aabb.position.x, r.position.x) and is_equal_approx(aabb.size.x, 128.0)
			var okz: bool = is_equal_approx(aabb.position.z, r.position.y) and is_equal_approx(aabb.size.z, 128.0)
			if not (okx and okz):
				all_ok = false
			area += r.size.x * r.size.y
	check("limites exactes des 16 secteurs (AABB mesh)", all_ok)
	check("aire totale = 262144 m2", is_equal_approx(area, 262144.0), str(area))

	# 2. Transitions : sommets partagés entre secteurs voisins
	var seam_err: float = 0.0
	for iz in 4:
		for ix in 3:
			var a: ArrayMesh = (tile.get_sector(ix, iz).get_node("Mesh") as MeshInstance3D).mesh as ArrayMesh
			var b: ArrayMesh = (tile.get_sector(ix + 1, iz).get_node("Mesh") as MeshInstance3D).mesh as ArrayMesh
			var va: PackedVector3Array = a.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
			var vb: PackedVector3Array = b.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
			var n: int = 65
			for j in n:
				seam_err = maxf(seam_err, absf(va[j * n + 64].y - vb[j * n + 0].y))
				seam_err = maxf(seam_err, absf(va[j * n + 64].x - vb[j * n + 0].x))
	check("couture entre secteurs (hauteurs identiques)", seam_err < 0.0001, "erreur max %.6f m" % seam_err)

	# 3. Reproductibilité
	var g1: TerrainGenerator = TerrainGenerator.new(p)
	var g2: TerrainGenerator = TerrainGenerator.new(p)
	var same: bool = true
	for i in 200:
		var x: float = float(i) * 2.5
		if g1.height_at(x, x * 0.7) != g2.height_at(x, x * 0.7):
			same = false
	check("même graine = même terrain", same)
	var p2: TerrainParams = TerrainParams.new()
	p2.seed_value = 777
	var g3: TerrainGenerator = TerrainGenerator.new(p2)
	check("graine différente = terrain différent", g1.height_at(100.0, 100.0) != g3.height_at(100.0, 100.0))
	p.save_seed("user://seed_test.json")
	var pl: TerrainParams = TerrainParams.load_seed("user://seed_test.json")
	check("graine enregistrée/relue", pl.seed_value == p.seed_value and pl.tile_size_m == p.tile_size_m)

	# 4. Relief non uniforme
	var hmin: float = 1e9
	var hmax: float = -1e9
	for i in 64:
		for j in 64:
			var h: float = g1.height_at(float(i) * 8.0, float(j) * 8.0)
			hmin = minf(hmin, h)
			hmax = maxf(hmax, h)
	results["metrics"]["hauteur_min_m"] = hmin
	results["metrics"]["hauteur_max_m"] = hmax
	check("relief varié (écart > 30 m)", hmax - hmin > 30.0, "min %.1f max %.1f" % [hmin, hmax])

	# 5. Collisions par raycast (ULTRA : tous les secteurs ont collision au chargement car centre = eux-mêmes)
	await physics_frame
	await physics_frame
	var space: PhysicsDirectSpaceState3D = tile.get_world_3d().direct_space_state
	var max_err: float = 0.0
	var misses: int = 0
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 1
	for i in 200:
		var x: float = rng.randf_range(2.0, 510.0)
		var z: float = rng.randf_range(2.0, 510.0)
		var q: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(Vector3(x, 500.0, z), Vector3(x, -100.0, z))
		var hit: Dictionary = space.intersect_ray(q)
		if hit.is_empty():
			misses += 1
		else:
			max_err = maxf(max_err, absf((hit["position"] as Vector3).y - g1.height_at(x, z)))
	check("collisions : aucun trou (200 rayons)", misses == 0, "%d manqués" % misses)
	check("collisions : erreur de hauteur < 1.0 m (PC_ULTRA, case 2 m)", max_err < 1.0, "erreur max %.3f m" % max_err)
	results["metrics"]["collision_err_max_PC_ULTRA_m"] = max_err
	tile.queue_free()
	await process_frame

	# 6. Par profil : chargement, déchargement, mémoire, collisions, déplacement joueur
	for prof in ["PC_ULTRA", "PC_LIGHT", "ANDROID", "ANDROID_ULTRA_LIGHT"]:
		await _test_profile(prof)

	var f: FileAccess = FileAccess.open("res://REPORTS/terrain_results.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(results, "\t"))
	f.close()
	print("ÉCHECS: ", failures)
	quit(1 if failures > 0 else 0)

func _test_profile(prof: String) -> void:
	var p: TerrainParams = TerrainParams.new()
	var pr: Dictionary = Profiles.PROFILES[prof]
	var mem0: float = Performance.get_monitor(Performance.MEMORY_STATIC)
	var tile: TerrainTile = _make_tile(prof, p)
	var radius: int = int(pr["terrain_load_radius"])
	var corner: Vector3 = Vector3(10.0, 100.0, 10.0)
	var t0: int = Time.get_ticks_usec()
	for i in 40:
		tile.update_streaming(corner)
	var load_ms: float = float(Time.get_ticks_usec() - t0) / 1000.0
	var expected_corner: int = mini(radius + 1, 4) * mini(radius + 1, 4)
	check("%s : secteurs chargés au coin = %d" % [prof, expected_corner], tile.loaded_count() == expected_corner, str(tile.loaded_count()))
	check("%s : tous les secteurs ne sont pas forcément chargés" % prof, tile.loaded_count() <= 16)
	var mem1: float = Performance.get_monitor(Performance.MEMORY_STATIC)
	var m: Dictionary = {
		"secteurs_charges_coin": tile.loaded_count(), "sommets": tile.total_vertex_count(),
		"heightmap_octets": tile.total_heightmap_bytes(), "temps_chargement_ms": load_ms,
		"memoire_statique_delta_Mo": (mem1 - mem0) / 1048576.0,
		"cases_par_secteur": int(pr["terrain_cells_per_sector"]),
	}
	var bm: float = 0.0
	for key in tile._sectors.keys():
		bm = maxf(bm, (tile._sectors[key] as TerrainSector).build_ms)
	m["build_max_secteur_ms"] = bm
	# Déchargement : aller à l'angle opposé
	tile.update_streaming(Vector3(500.0, 100.0, 500.0))
	for i in 40:
		tile.update_streaming(Vector3(500.0, 100.0, 500.0))
	check("%s : secteurs lointains déchargés" % prof, not tile.is_loaded(0, 0) or radius >= 4)
	check("%s : secteurs proches chargés" % prof, tile.is_loaded(3, 3))
	# Déplacement du joueur à travers les secteurs
	for i in 40:
		tile.update_streaming(Vector3(10.0, 100.0, 64.0))
	var body: CharacterBody3D = CharacterBody3D.new()
	var cap: CollisionShape3D = CollisionShape3D.new()
	var shape: CapsuleShape3D = CapsuleShape3D.new()
	shape.height = 1.8
	shape.radius = 0.4
	cap.shape = shape
	body.add_child(cap)
	root.add_child(body)
	body.global_position = Vector3(10.0, tile.generator.height_at(10.0, 64.0) + 3.0, 64.0)
	await physics_frame
	await physics_frame
	var crossed: Dictionary = {}
	var fell: bool = false
	var max_loaded: int = 0
	var speed: float = 20.0
	var steps: int = 0
	while body.global_position.x < 500.0 and steps < 4000:
		await physics_frame
		steps += 1
		var vy: float = body.velocity.y - 30.0 * (1.0 / 60.0)
		body.velocity = Vector3(speed, vy, 0.0)
		# Évite un mur de pente raide : le test mesure le passage entre secteurs, pas la franchissabilité.
		body.floor_max_angle = deg_to_rad(80.0)
		body.move_and_slide()
		tile.update_streaming(body.global_position)
		crossed[tile.sector_of(body.global_position)] = true
		max_loaded = maxi(max_loaded, tile.loaded_count())
		var gh: float = tile.generator.height_at(body.global_position.x, body.global_position.z)
		if body.global_position.y < gh - 2.0:
			fell = true
			break
	check("%s : joueur traverse la tuile sans tomber dans le sol" % prof, not fell and body.global_position.x >= 500.0, "x=%.1f étapes=%d" % [body.global_position.x, steps])
	check("%s : joueur passe par 4 secteurs en X" % prof, crossed.size() >= 4, str(crossed.size()))
	m["secteurs_traverses"] = crossed.size()
	m["max_secteurs_charges_pendant_trajet"] = max_loaded
	check("%s : jamais plus de %d secteurs chargés" % [prof, mini(radius * 2 + 1, 4) * mini(radius * 2 + 1, 4)], max_loaded <= mini(radius * 2 + 1, 4) * mini(radius * 2 + 1, 4), str(max_loaded))
	# Changement de profil à chaud
	tile.set_profile("ANDROID_ULTRA_LIGHT" if prof != "ANDROID_ULTRA_LIGHT" else "PC_LIGHT", body.global_position)
	check("%s : changement de profil sans erreur" % prof, tile.loaded_count() > 0)
	results["metrics"][prof] = m
	body.queue_free()
	tile.queue_free()
	await process_frame
