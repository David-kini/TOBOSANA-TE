extends Node3D
## Mesure du coût de la forêt par profil : même vue, mêmes graines ; relève triangles, appels de dessin, objets,
## et le nombre d'arbres / sous-bois. Rendu Forward+ (lavapipe en test) : xvfb-run godot --rendering-method forward_plus res://TESTS/foret_mesure.tscn
## Arguments : --profils=ANDROID,PC_LIGHT --tag=a --biome=dense_jungle
func _ready() -> void:
	var profils: Array = ["PC_LIGHT", "ANDROID", "ANDROID_FORET_LEGERE"]
	var tag: String = "a"
	var biome: String = "dense_jungle"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--profils="): profils = Array(a.substr(10).split(","))
		if a.begins_with("--tag="): tag = a.substr(6)
		if a.begins_with("--biome="): biome = a.substr(8)
	var env: ForestEnvironment = ForestEnvironment.new()
	add_child(env)
	env.setup("PC_LIGHT", 10.5)
	var cam: Camera3D = Camera3D.new()
	cam.fov = 75.0
	cam.far = 1200.0
	add_child(cam)
	var results: Array = []
	for prof in profils:
		var ws: WorldStreamer = WorldStreamer.new()
		add_child(ws)
		ws.setup(prof, biome, 4242)
		var p: Vector3 = Vector3(300, 0, 300)
		for i in 400:
			ws.update_streaming(p)
		# point dégagé : au moins 6 m de tout arbre (sinon la caméra se retrouve dans un tronc et la capture ne montre rien)
		var pts: Array[Vector3] = []
		for c in ws._cells.values():
			if c["veg"] != null:
				pts.append_array((c["veg"] as ForestScatter).tree_points)
		var best: Vector3 = p
		var best_d: float = -1.0
		for dx in range(-24, 25, 4):
			for dz in range(-24, 25, 4):
				var q: Vector3 = Vector3(p.x + dx, 0, p.z + dz)
				var md: float = 1e9
				for t in pts:
					md = minf(md, Vector2(t.x - q.x, t.z - q.z).length())
				if md > best_d:
					best_d = md
					best = q
		p = best
		var h: float = ws.generator.height_at(p.x, p.z)
		cam.global_position = Vector3(p.x, h + 1.7, p.z)
		cam.look_at(Vector3(p.x + 60, h + 6.0, p.z + 80))
		for i in 12:
			await get_tree().process_frame
		get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/foret_%s_%s.png" % [prof, tag])
		var hp: Vector3 = Vector3(p.x - 40, h + 70.0, p.z - 40)
		cam.global_position = hp
		cam.look_at(Vector3(p.x + 40, h, p.z + 70))
		for i in 8:
			await get_tree().process_frame
		get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/foret_%s_%s_haute.png" % [prof, tag])
		cam.global_position = Vector3(p.x, h + 1.7, p.z)
		cam.look_at(Vector3(p.x + 60, h + 6.0, p.z + 80))
		for i in 4:
			await get_tree().process_frame
		# marche vers la lisière : 3 vues à 15 m d'intervalle, regard horizontal (transition entre niveaux de détail)
		var dir: Vector3 = Vector3(60, 0, 80).normalized()
		for st in 3:
			var q: Vector3 = p + dir * 15.0 * float(st)
			var hq: float = ws.generator.height_at(q.x, q.z)
			cam.global_position = Vector3(q.x, hq + 55.0, q.z)
			cam.look_at(Vector3(q.x + dir.x * 100.0, hq + 55.0 - 50.0, q.z + dir.z * 100.0))
			for i in 4:
				await get_tree().process_frame
			get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/foret_%s_%s_marche%d.png" % [prof, tag, st])
		cam.global_position = Vector3(p.x, h + 1.7, p.z)
		cam.look_at(Vector3(p.x + 60, h + 6.0, p.z + 80))
		for i in 4:
			await get_tree().process_frame
		var tf: int = Time.get_ticks_usec()
		env.sun.shadow_enabled = true
		for i in 3:
			await get_tree().process_frame
		var tri_ombres: int = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
		var dc_ombres: int = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
		env.sun.shadow_enabled = false
		for i in 3:
			await get_tree().process_frame
		var r: Dictionary = {
			"profil": prof,
			"triangles_avec_ombres": tri_ombres, "appels_avec_ombres": dc_ombres,
			"triangles": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
			"appels_de_dessin": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
			"objets": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME),
			"cellules": ws.loaded_count(), "cellules_foret": ws.vegetation_count(),
			"ms_image_logiciel": snappedf(float(Time.get_ticks_usec() - tf) / 3000.0, 0.1),
		}
		results.append(r)
		print("MESURE ", JSON.stringify(r))
		ws.queue_free()
		await get_tree().process_frame
		await get_tree().process_frame
	get_tree().quit()
