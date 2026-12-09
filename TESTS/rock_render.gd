extends Node3D
## Rendu rapide des rochers de la rivière : modèle brut (gauche) et teinté (droite), pour vérifier les couleurs.
func _ready() -> void:
	var tag: String = "a"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--tag="): tag = a.substr(6)
	var env: ForestEnvironment = ForestEnvironment.new()
	env.open_land = true
	add_child(env)
	env.setup("PC_ULTRA", 10.0)
	var g: MeshInstance3D = MeshInstance3D.new()
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = Vector2(60, 60)
	g.mesh = pm
	add_child(g)
	var ids: Array = [["rock_07", 0.17], ["rock_09", 0.08], ["stone_01", 0.08]]
	var pal: Array = [Color(0.95, 0.95, 0.97), Color(0.98, 0.90, 0.80), Color(0.62, 0.62, 0.64)]
	for k in ids.size():
		var plist: Array[Dictionary] = ModelBatch.parts("res://ASSETS/models/vegetation/%s/%s_1k.gltf" % [ids[k][0], ids[k][0]])
		var sc: float = 1.0 / float(ids[k][1])
		for side in 2:
			var parts: Array[Dictionary] = plist if side == 0 else KivundaZone.tinted_parts(plist)
			for part in parts:
				var mi: MeshInstance3D = MeshInstance3D.new()
				mi.mesh = part["mesh"]
				mi.transform = Transform3D(Basis().scaled(Vector3.ONE * sc), Vector3(-3.0 + side * 6.0, 0, -2.0 * k)) * (part["xform"] as Transform3D)
				if side == 1 and false:
					# couleur d'instance simulée : couleur de sommet absente -> on passe par instance_shader? non : on teinte via albedo_color
					for si in (mi.mesh as Mesh).get_surface_count():
						var m: BaseMaterial3D = (mi.mesh as Mesh).surface_get_material(si)
						if m:
							var m3: BaseMaterial3D = m.duplicate()
							m3.vertex_color_use_as_albedo = false
							m3.albedo_color = pal[k]
							mi.set_surface_override_material(si, m3)
				add_child(mi)
	# chemin du jeu : MultiMesh + couleur d'instance (comme KivundaZone._place_models)
	var tp: Array[Dictionary] = KivundaZone.tinted_parts(ModelBatch.parts("res://ASSETS/models/vegetation/rock_07/rock_07_1k.gltf"))
	for part in tp:
		var mm: MultiMesh = MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.mesh = part["mesh"]
		mm.instance_count = 3
		for i in 3:
			mm.set_instance_transform(i, Transform3D(Basis().scaled(Vector3.ONE * 6.0), Vector3(-2.0 + i * 2.0, 0, 2.0)) * (part["xform"] as Transform3D))
			mm.set_instance_color(i, [Color(0.95, 0.95, 0.97), Color(0.98, 0.90, 0.80), Color(0.45, 0.45, 0.47)][i])
		var mmi: MultiMeshInstance3D = MultiMeshInstance3D.new()
		mmi.multimesh = mm
		if part.get("material") != null:
			var mt: BaseMaterial3D = (part["material"] as BaseMaterial3D).duplicate()
			mt.albedo_color = Color(0.85, 0.82, 0.78)
			mmi.material_override = mt
		add_child(mmi)
	var cam: Camera3D = Camera3D.new()
	add_child(cam)
	cam.position = Vector3(0, 3.5, 6.5)
	cam.look_at(Vector3(0, 0.3, -2))
	for i in 12:
		await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/rochers_%s.png" % tag)
	get_tree().quit()
