extends SceneTree
## Test de la Zone 2 (Forêt de Mabila) : godot --headless --path . -s TESTS/mabila_test.gd
## Écrit REPORTS/mabila_results.json. Limite : headless, donc pas de FPS.

const Profiles = preload("res://PROFILES/quality_profiles.gd")
var results: Dictionary = {"tests": [], "metrics": {}}
var failures: int = 0
var tree_hist: Array = []
var prev_trees: int = 0

func _initialize() -> void:
	_run()

func check(name: String, ok: bool, detail: String = "") -> void:
	results["tests"].append({"name": name, "ok": ok, "detail": detail})
	if not ok:
		failures += 1
	print(("PASS " if ok else "FAIL ") + name + (" | " + detail if detail != "" else ""))

func _run() -> void:
	await process_frame
	var zone: MabilaZone = MabilaZone.new()
	root.add_child(zone)
	var t0: int = Time.get_ticks_usec()
	zone.build("PC_LIGHT")
	results["metrics"]["construction_zone_PC_LIGHT_ms"] = float(Time.get_ticks_usec() - t0) / 1000.0
	var gen: TerrainGenerator = zone.tile.generator
	var road: RoadSpec = zone.road

	# Route : dans la tuile, plate en travers, pente douce en long
	var in_tile: bool = true
	var max_cross: float = 0.0
	var max_slope: float = 0.0
	var z: float = 4.0
	while z < 508.0:
		var cx: float = road.center_x(z)
		if cx < 30.0 or cx > 482.0:
			in_tile = false
		var hl: float = gen.height_at(cx - road.half_width, z)
		var hr: float = gen.height_at(cx + road.half_width, z)
		var hc: float = gen.height_at(cx, z)
		max_cross = maxf(max_cross, maxf(absf(hl - hc), absf(hr - hc)))
		var hn: float = gen.height_at(road.center_x(z + 4.0), z + 4.0)
		max_slope = maxf(max_slope, rad_to_deg(atan2(absf(hn - hc), 4.0)))
		z += 4.0
	check("route entièrement dans la tuile", in_tile)
	check("route plate en travers (< 0,5 m d'écart sur la chaussée)", max_cross < 0.5, "%.3f m" % max_cross)
	check("pente longitudinale de la route < 12 degrés", max_slope < 12.0, "%.1f deg" % max_slope)
	results["metrics"]["route_ecart_travers_max_m"] = max_cross
	results["metrics"]["route_pente_max_deg"] = max_slope

	# Arbres hors route
	var bad: int = 0
	var total: int = 0
	for c in zone.forest.get_children():
		if not (c.name as String).begins_with("Arbres_"):
			continue
		var mm: MultiMesh = (c as MultiMeshInstance3D).multimesh
		for i in mm.instance_count:
			var o: Vector3 = mm.get_instance_transform(i).origin
			total += 1
			if road.distance_to_road(o.x, o.z) < 6.9:
				bad += 1
	check("aucun arbre sur la route", bad == 0 and total > 0, "%d arbres, %d fautifs" % [total, bad])

	# Véhicules et poste sur la route
	var off: int = 0
	for v in zone.vehicles:
		if road.distance_to_road(v.global_position.x, v.global_position.z) > road.half_width:
			off += 1
	check("véhicules posés sur la route", off == 0 and zone.vehicles.size() == 3, "%d hors route" % off)
	var cpd: float = road.distance_to_road(zone.checkpoint.global_position.x, zone.checkpoint.global_position.z)
	check("poste de contrôle centré sur la route", cpd < 0.5, "%.2f m" % cpd)
	var ground_ok: bool = true
	for v in zone.vehicles:
		var gh: float = gen.height_at(v.global_position.x, v.global_position.z)
		if absf(v.global_position.y - gh) > 0.01:
			ground_ok = false
	check("véhicules au niveau du sol", ground_ok)

	# Par profil : arbres, secteurs, trajet du joueur le long de la route
	zone.queue_free()
	await process_frame
	for prof in ["PC_ULTRA", "PC_LIGHT", "ANDROID", "ANDROID_ULTRA_LIGHT"]:
		await _test_profile(prof)
	var f: FileAccess = FileAccess.open("res://REPORTS/mabila_results.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(results, "\t"))
	f.close()
	print("ÉCHECS: ", failures)
	quit(1 if failures > 0 else 0)

func _test_profile(prof: String) -> void:
	var zone: MabilaZone = MabilaZone.new()
	root.add_child(zone)
	var t0: int = Time.get_ticks_usec()
	zone.build(prof)
	var build_ms: float = float(Time.get_ticks_usec() - t0) / 1000.0
	prev_trees = zone.forest.tree_count
	check("%s : forêt non vide" % prof, zone.forest.tree_count > 0, str(zone.forest.tree_count))
	check("%s : densité décroissante entre profils" % prof, tree_hist.is_empty() or zone.forest.tree_count <= int(tree_hist.back()), str(zone.forest.tree_count))
	tree_hist.append(zone.forest.tree_count)
	var road: RoadSpec = zone.road
	# Joueur : voie de gauche pour éviter le convoi, de z=6 à z=500
	var start_z: float = 6.0
	var lat: float = -2.0
	var body: CharacterBody3D = CharacterBody3D.new()
	var cap: CollisionShape3D = CollisionShape3D.new()
	var shape: CapsuleShape3D = CapsuleShape3D.new()
	shape.height = 1.8
	shape.radius = 0.4
	cap.shape = shape
	body.add_child(cap)
	root.add_child(body)
	var sx: float = road.center_x(start_z) + lat
	for i in 40:
		zone.tile.update_streaming(Vector3(sx, 0, start_z))
	body.global_position = Vector3(sx, zone.tile.generator.height_at(sx, start_z) + 2.0, start_z)
	await physics_frame
	await physics_frame
	var steps: int = 0
	var fell: bool = false
	var max_loaded: int = 0
	var passed_checkpoint: bool = false
	while body.global_position.z < 495.0 and steps < 5000:
		await physics_frame
		steps += 1
		var bz: float = body.global_position.z
		var target_x: float = road.center_x(bz + 6.0) + lat
		var dir: Vector3 = Vector3(target_x - body.global_position.x, 0.0, 6.0).normalized()
		var vy: float = body.velocity.y - 30.0 / 60.0
		body.velocity = Vector3(dir.x * 15.0, vy, dir.z * 15.0)
		body.floor_max_angle = deg_to_rad(60.0)
		body.move_and_slide()
		zone.tile.update_streaming(body.global_position)
		max_loaded = maxi(max_loaded, zone.tile.loaded_count())
		if body.global_position.z > 335.0:
			passed_checkpoint = true
		var gh: float = zone.tile.generator.height_at(body.global_position.x, body.global_position.z)
		if body.global_position.y < gh - 2.0:
			fell = true
			break
	check("%s : joueur parcourt la route sans tomber ni être bloqué" % prof, not fell and body.global_position.z >= 495.0, "z=%.1f étapes=%d" % [body.global_position.z, steps])
	check("%s : joueur passe le poste de contrôle et dépasse le convoi" % prof, passed_checkpoint)
	results["metrics"][prof] = {"construction_zone_ms": build_ms, "arbres": zone.forest.tree_count, "sous_bois": zone.forest.understory_count, "bois_mort": zone.forest.deadfall_count, "triangles_vegetation": zone.forest.triangle_estimate, "foret_ms": zone.forest.build_ms, "max_secteurs_charges": max_loaded, "etapes_trajet": steps}
	body.queue_free()
	zone.queue_free()
	await process_frame
