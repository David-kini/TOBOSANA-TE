extends SceneTree
## Test des forêts réutilisables : godot --headless --path . -s TESTS/forest_test.gd
## 3 biomes x 4 profils. Écrit REPORTS/forest_results.json. Headless : pas de FPS.

var results: Dictionary = {"tests": [], "metrics": {}}
var failures: int = 0

func _initialize() -> void:
	_run()

func check(name: String, ok: bool, detail: String = "") -> void:
	results["tests"].append({"name": name, "ok": ok, "detail": detail})
	if not ok:
		failures += 1
	print(("PASS " if ok else "FAIL ") + name + (" | " + detail if detail != "" else ""))

func _run() -> void:
	await process_frame
	var clearing: Array[Vector3] = [Vector3(256.0, 256.0, 30.0)]
	for biome in ["dense_jungle", "light_forest", "mountain_forest"]:
		var last_trees: int = 1 << 30
		for prof in ["PC_ULTRA", "PC_LIGHT", "ANDROID", "ANDROID_ULTRA_LIGHT", "PC_FORET_LEGERE", "PC_FORET_MOYENNE", "ANDROID_FORET_LEGERE", "ANDROID_ULTRA_LIGHT_FORET_LEGERE"]:
			var variante: bool = prof.contains("FORET_")   # profils « forêt allégée » : ajoutés à côté, hors de la chaîne de densité
			var m: ForestMap = ForestMap.new()
			root.add_child(m)
			var t0: int = Time.get_ticks_usec()
			var mem0: float = Performance.get_monitor(Performance.MEMORY_STATIC)
			m.build(prof, biome, 4242, false, clearing)
			var ms: float = float(Time.get_ticks_usec() - t0) / 1000.0
			var mem: float = (Performance.get_monitor(Performance.MEMORY_STATIC) - mem0) / 1048576.0
			var f: ForestScatter = m.forest
			var key: String = "%s/%s" % [biome, prof]
			check("%s : arbres > 0" % key, f.tree_count > 0, str(f.tree_count))
			if not variante:
				check("%s : moins d'arbres que le profil au-dessus" % key, f.tree_count <= last_trees, "%d <= %d" % [f.tree_count, last_trees])
				last_trees = f.tree_count
			# aucun arbre dans la clairière
			# (le rendu headless ne relit pas les MultiMesh : on vérifie les pieds d'arbres enregistrés)
			var inside: int = 0
			for tp in f.tree_points:
				if Vector2(tp.x - 256.0, tp.z - 256.0).length() < 29.5:
					inside += 1
			check("%s : clairière libre d'arbres" % key, inside == 0, "%d dedans" % inside)
			if prof == "PC_ULTRA":
				check("%s : sous-bois, bois mort et couvert présents" % key, f.understory_count > 0 and f.deadfall_count > 0 and f.cover_points.size() > 0, "sous-bois %d, bois mort %d, couvert %d" % [f.understory_count, f.deadfall_count, f.cover_points.size()])
			if variante:
				check("%s : sous-bois et bois mort présents" % key, f.understory_count > 0 and f.deadfall_count > 0, "sous-bois %d, bois mort %d" % [f.understory_count, f.deadfall_count])
			if prof == "ANDROID_ULTRA_LIGHT":
				check("%s : pas de sous-bois sur le profil le plus léger" % key, f.understory_count == 0)
			# reproductibilité : même graine, même nombre
			var m2: ForestMap = ForestMap.new()
			root.add_child(m2)
			m2.build(prof, biome, 4242, false, clearing)
			check("%s : reproductible" % key, m2.forest.tree_count == f.tree_count and m2.forest.deadfall_count == f.deadfall_count)
			results["metrics"][key] = {"arbres": f.tree_count, "sous_bois": f.understory_count, "bois_mort": f.deadfall_count, "points_de_couvert": f.cover_points.size(), "triangles_vegetation": f.triangle_estimate, "construction_ms": ms, "foret_ms": f.build_ms, "memoire_Mo": mem}
			m.queue_free()
			m2.queue_free()
			await process_frame
	var fa: FileAccess = FileAccess.open("res://REPORTS/forest_results.json", FileAccess.WRITE)
	fa.store_string(JSON.stringify(results, "\t"))
	fa.close()
	print("ÉCHECS: ", failures)
	quit(1 if failures > 0 else 0)
