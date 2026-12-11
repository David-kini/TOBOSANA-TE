extends Node3D
## Cuit les imposteurs (cartes d'arbres vues de côté, fond transparent) à partir des vrais arbres Poly Haven :
## xvfb-run godot --rendering-method forward_plus res://TESTS/bake_imposters.tscn
## Sortie : ASSETS/textures/imposters/<arbre>.png (256x256) + hauteur/largeur en mètres dans imposters.json
const VEG: String = "res://ASSETS/models/vegetation/"
const TREES: Array[String] = ["island_tree_03", "island_tree_01", "island_tree_02", "tree_small_02"]

func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://ASSETS/textures/imposters"))
	var info: Dictionary = {}
	for tname in TREES:
		var vp: SubViewport = SubViewport.new()
		vp.size = Vector2i(256, 256)
		vp.transparent_bg = true
		vp.msaa_3d = Viewport.MSAA_4X
		vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		add_child(vp)
		var env: Environment = Environment.new()
		env.background_mode = Environment.BG_COLOR
		env.background_color = Color(0, 0, 0, 0)
		env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color = Color(0.82, 0.86, 0.80)
		env.ambient_light_energy = 1.0
		env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
		var we: WorldEnvironment = WorldEnvironment.new()
		we.environment = env
		vp.add_child(we)
		var parts: Array[Dictionary] = ModelBatch.parts_runtime(VEG + "%s/%s_lod1.arbre" % [tname, tname])
		var box: AABB
		var first: bool = true
		for p in parts:
			var mi: MeshInstance3D = MeshInstance3D.new()
			mi.mesh = p["mesh"]
			mi.transform = p["xform"]
			vp.add_child(mi)
			var bb: AABB = (p["xform"] as Transform3D) * (p["mesh"] as Mesh).get_aabb()
			box = bb if first else box.merge(bb)
			first = false
		var h: float = box.size.y
		var w: float = maxf(box.size.x, box.size.z)
		var side: float = maxf(h, w) * 1.05
		var cam: Camera3D = Camera3D.new()
		cam.projection = Camera3D.PROJECTION_ORTHOGONAL
		cam.size = side
		vp.add_child(cam)
		var sun: DirectionalLight3D = DirectionalLight3D.new()
		sun.light_energy = 0.0
		vp.add_child(sun)
		var c: Vector3 = box.get_center()
		cam.position = Vector3(c.x, box.position.y + side * 0.5, c.z + 50.0)
		cam.look_at(Vector3(c.x, box.position.y + side * 0.5, c.z))
		cam.current = true
		for i in 8:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var img: Image = vp.get_texture().get_image()
		img.save_png("res://ASSETS/textures/imposters/%s.png" % tname)
		info[tname] = {"carte_m": snappedf(side, 0.0001), "cx": snappedf(c.x, 0.0001), "cz": snappedf(c.z, 0.0001), "base_y": snappedf(box.position.y, 0.0001)}
		print("IMPOSTEUR ", tname, " ", info[tname], " alpha_max=", img.get_data().size(), " box=", box)
		vp.queue_free()
		await get_tree().process_frame
	var f: FileAccess = FileAccess.open("res://ASSETS/textures/imposters/imposters.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(info, "\t"))
	f.close()
	get_tree().quit()
