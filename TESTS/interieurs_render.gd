extends Node3D
## Captures des intérieurs (bâtiments où l'on entre) dans Godot, rendu Forward+ :
##   xvfb-run godot --path . --rendering-method forward_plus res://TESTS/interieurs_render.tscn -- --only=0,1,2
## Chaque bâtiment est posé seul sur un sol plat, affiché comme dans les cartes (rampes invisibles retirées).
const DIR: String = "res://ASSETS/models/buildings/ville/"
const OUT: String = "res://REPORTS/screens/interieurs/"
## [modèle, position caméra (x, hauteur, y du plan Blender), point visé (idem), nom du fichier]
const SHOTS: Array = [
	["eglise_interieur", Vector3(1.2, 4.75, -10.6), Vector3(0, 1.2, 9.0), "eglise_depuis_tribune"],
	["eglise_interieur", Vector3(-1.5, 2.25, 9.6), Vector3(-2.0, 2.6, -10.0), "eglise_depuis_choeur"],
	["hopital_interieur", Vector3(-11.0, 1.65, -0.45), Vector3(10.0, 1.3, -0.45), "hopital_couloir"],
	["hopital_interieur", Vector3(-0.3, 1.65, -1.2), Vector3(0.6, 2.4, 4.2), "hopital_escalier"],
	["hopital_interieur", Vector3(-2.9, 5.05, -1.8), Vector3(-10.5, 3.7, -4.6), "hopital_salle_etage"],
	["maison_r1_salon", Vector3(0.8, 1.6, -3.3), Vector3(-4.2, 1.7, 1.2), "maison_salon_escalier"],
	["maison_r1_salon", Vector3(-4.25, 4.75, 3.4), Vector3(-2.8, 4.0, -2.0), "maison_etage_palier"],
	["maison_boutique_r1", Vector3(0.6, 1.6, -3.9), Vector3(-4.0, 1.0, 0.9), "boutique_interieur"],
	["maison_r2_interieur", Vector3(-4.4, 1.6, -3.9), Vector3(-2.9, 2.6, 2.5), "maison_r2_cage_escalier"],
]

func _ready() -> void:
	var only: Array = []
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			for s in a.substr(7).split(","):
				only.append(int(s))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	var ground: MeshInstance3D = MeshInstance3D.new()
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = Vector2(160, 160)
	ground.mesh = pm
	var gm: StandardMaterial3D = StandardMaterial3D.new()
	gm.albedo_texture = load("res://ASSETS/textures/terrain/dirt_floor/dirt_floor_Diffuse_1k.jpg")
	gm.albedo_color = Color(0.75, 0.5, 0.38)
	gm.uv1_scale = Vector3(50, 50, 1)
	ground.material_override = gm
	add_child(ground)
	var e: Environment = Environment.new()
	e.background_mode = Environment.BG_SKY
	e.sky = Sky.new()
	e.sky.sky_material = ProceduralSkyMaterial.new()
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.ambient_light_energy = 0.8
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.tonemap_exposure = 1.25
	e.ssao_enabled = true
	e.ssao_intensity = 1.6
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = e
	add_child(we)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-38, -32, 0)
	sun.light_energy = 1.3
	sun.shadow_enabled = true
	add_child(sun)
	var cam: Camera3D = Camera3D.new()
	cam.fov = 78.0
	add_child(cam)
	var holder: Node3D = null
	var current: String = ""
	for i in SHOTS.size():
		if not only.is_empty() and not (i in only):
			continue
		var s: Array = SHOTS[i]
		if s[0] != current:
			if holder != null:
				holder.queue_free()
			holder = Node3D.new()
			add_child(holder)
			for part in ModelBatch.parts(DIR + s[0] + ".gltf"):
				var mesh: Mesh = KivundaZone.visible_mesh(part["mesh"])
				if mesh == null:
					continue
				var mi: MeshInstance3D = MeshInstance3D.new()
				mi.mesh = mesh
				mi.transform = part["xform"]
				holder.add_child(mi)
			current = s[0]
		var p: Vector3 = s[1]
		var t: Vector3 = s[2]
		cam.position = Vector3(p.x, p.y, -p.z)
		cam.look_at(Vector3(t.x, t.y, -t.z))
		for k in 12:
			await get_tree().process_frame
		get_viewport().get_texture().get_image().save_png(OUT + s[3] + ".png")
		print("capture ", s[3])
	get_tree().quit()
