extends SceneTree
## Test du monde ouvert par cellules : godot --headless --path . -s TESTS/world_stream_test.gd
## Le joueur marche 3 km en ligne droite puis revient. Vérifie bornes, déchargement, reproductibilité. Écrit REPORTS/world_stream_results.json.
var failures: int = 0
var results: Dictionary = {}

func check(name: String, ok: bool, detail: String = "") -> void:
	if not ok:
		failures += 1
	print(("PASS " if ok else "FAIL ") + name + (" | " + detail if detail != "" else ""))

func _initialize() -> void:
	_run()

func _run() -> void:
	await process_frame
	for prof in ["PC_LIGHT", "PC_ULTRA"]:
		var ws: WorldStreamer = WorldStreamer.new()
		root.add_child(ws)
		ws.setup(prof, "dense_jungle", 4242)
		var radius: int = int(ws.profile_radius()) if ws.has_method("profile_radius") else int(load("res://PROFILES/quality_profiles.gd").PROFILES[prof]["terrain_load_radius"])
		var max_cells: int = (2 * (radius + ws.unload_margin_cells) + 1) * (2 * (radius + ws.unload_margin_cells) + 1)
		var pos: Vector3 = Vector3(64, 0, 64)
		for i in 30:
			ws.update_streaming(pos)
		check("%s : démarrage, cellules chargées" % prof, ws.loaded_count() == (2 * radius + 1) * (2 * radius + 1), str(ws.loaded_count()))
		var first_cell: Vector2i = ws.cell_of(pos)
		var trees_first: int = ws.tree_count_in(first_cell)
		var peak: int = 0
		var frames: int = 0
		var mem0: float = Performance.get_monitor(Performance.MEMORY_STATIC)
		# Marche de 3 km à 8 m/s (course), 60 images/s
		var x: float = 64.0
		while x < 3064.0:
			x += 8.0 / 60.0
			pos.x = x
			ws.update_streaming(pos)
			peak = maxi(peak, ws.loaded_count())
			frames += 1
			if frames % 60 == 0:
				await process_frame
		for i in 30:
			ws.update_streaming(pos)
		var mem1: float = Performance.get_monitor(Performance.MEMORY_STATIC)
		check("%s : jamais plus de %d cellules chargées" % [prof, max_cells], peak <= max_cells, "pic %d" % peak)
		check("%s : cellule de départ déchargée" % prof, not ws.is_loaded(first_cell))
		check("%s : le joueur a une cellule chargée sous les pieds" % prof, ws.is_loaded(ws.cell_of(pos)))
		check("%s : forêt présente autour du joueur" % prof, ws.vegetation_count() > 0, str(ws.vegetation_count()))
		var growth: float = (mem1 - mem0) / 1048576.0
		check("%s : mémoire stable (croissance < 150 Mo sur 3 km)" % prof, growth < 150.0, "%.1f Mo" % growth)
		# retour : la cellule de départ revient identique
		var back: Vector3 = Vector3(64, 0, 64)
		for i in 400:
			ws.update_streaming(back)
		for i in 60:
			ws.update_streaming(back)
		check("%s : retour au départ, cellule rechargée" % prof, ws.is_loaded(first_cell))
		check("%s : mêmes arbres après rechargement (reproductible)" % prof, ws.tree_count_in(first_cell) == trees_first, "%d vs %d" % [ws.tree_count_in(first_cell), trees_first])
		var lt: Array[float] = ws.load_times_ms.duplicate()
		lt = lt.slice(maxi(lt.size() / 10, 20))  ## on ignore l'échauffement (premier chargement des modèles)
		lt.sort()
		var p50: float = lt[lt.size() / 2]
		var p95: float = lt[int(lt.size() * 0.95)]
		var pmax: float = lt[lt.size() - 1]
		check("%s : chargement typique sous 100 ms (p95 %.0f ms)" % [prof, p95], p95 < 100.0, "p50 %.1f / p95 %.1f / max %.1f ms" % [p50, p95, pmax])
		results[prof] = {"p50_ms": p50, "p95_ms": p95, "max_apres_echauffement_ms": pmax, "cellules_max": peak, "chargements": ws.total_loads, "dechargements": ws.total_unloads, "pire_chargement_ms": ws.max_load_ms, "croissance_memoire_mo": growth}
		print(prof, " ", results[prof])
		ws.queue_free()
		await process_frame
	var f: FileAccess = FileAccess.open("res://REPORTS/world_stream_results.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(results, "\t"))
	print("ÉCHECS: ", failures)
	quit(1 if failures > 0 else 0)
