extends Node3D
# Scène de test : un quartier, des civils qui vivent leur vie ; tirs -> fuite vers les abris (places prédéfinies autour des murs, maisons, voitures).
const P = preload("res://scripts/personnages.gd")
const PnjScript = preload("res://scripts/pnj_civil.gd")
var nav: NavigationRegion3D
var cam: Camera3D
var yaw := 30.0
var pitch := -38.0
var dist := 34.0
var centre := Vector3.ZERO
var drag := false
var tireur: Node3D
var flash: OmniLight3D
var son: AudioStreamPlayer3D
var rafale := 0
var t_rafale := 0.0
var auto := false
var t_auto := 0.0
var lbl: Label
var lbl_fps: Label
var version := "android_normal"
var fps_hist := []

func _ready() -> void:
	_monde()
	_quartier()
	nav.bake_navigation_mesh(false)
	print("NAVMESH polys=", nav.navigation_mesh.get_polygon_count(), " verts=", nav.navigation_mesh.get_vertices().size())
	await get_tree().create_timer(0.4).timeout
	_civils(26)
	_tireur()
	_ui()
	if "autotest_fuite" in OS.get_cmdline_user_args():
		_autotest()

func _monde() -> void:
	var env := WorldEnvironment.new(); var e := Environment.new()
	e.background_mode = Environment.BG_COLOR; e.background_color = Color(0.62, 0.72, 0.82)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color(0.75, 0.75, 0.8); e.ambient_light_energy = 0.35
	e.tonemap_mode = Environment.TONE_MAPPER_AGX; env.environment = e; add_child(env)
	var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-55, 35, 0); sun.light_energy = 1.6; sun.shadow_enabled = true; add_child(sun)
	cam = Camera3D.new(); cam.fov = 45; add_child(cam)
	nav = NavigationRegion3D.new()
	var nm := NavigationMesh.new()
	nm.agent_radius = 0.5; nm.agent_height = 1.7; nm.cell_size = 0.25; nm.cell_height = 0.25
	nm.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS
	nav.navigation_mesh = nm; add_child(nav)

func _mat(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.albedo_color = c; m.roughness = 0.95; return m

func _boite(pos: Vector3, taille: Vector3, c: Color, abri := true) -> void:
	var sb := StaticBody3D.new(); sb.position = pos + Vector3(0, taille.y / 2, 0); nav.add_child(sb)
	var mi := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = taille; mi.mesh = bm; mi.material_override = _mat(c); sb.add_child(mi)
	var cs := CollisionShape3D.new(); var sh := BoxShape3D.new(); sh.size = taille; cs.shape = sh; sb.add_child(cs)
	if not abri: return
	# places d'abri : le long de chaque face, à 0,6 m du mur
	var a := Node3D.new(); a.position = Vector3(pos.x, 0, pos.z); add_child(a)
	for s in [-1, 1]:
		for k in range(max(1, int(taille.z / 1.1))):
			var t: float = (k + 0.5) / max(1, int(taille.z / 1.1)) - 0.5
			_place(a, Vector3(s * (taille.x / 2 + 0.6), 0, t * taille.z))
		for s2 in [-1, 1]:
			_place(a, Vector3(s * (taille.x / 2 + 0.55), 0, s2 * (taille.z / 2 + 0.55)))
		for k in range(max(1, int(taille.x / 1.1))):
			var t: float = (k + 0.5) / max(1, int(taille.x / 1.1)) - 0.5
			_place(a, Vector3(t * taille.x, 0, s * (taille.z / 2 + 0.6)))

func _place(abri: Node3D, p: Vector3) -> void:
	var m := Marker3D.new(); m.position = p; m.add_to_group("place_abri"); abri.add_child(m)

func _quartier() -> void:
	var sol := StaticBody3D.new(); nav.add_child(sol)
	var mi := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(120, 120); mi.mesh = pm; mi.material_override = _mat(Color(0.42, 0.30, 0.20)); sol.add_child(mi)
	var cs := CollisionShape3D.new(); var sh := BoxShape3D.new(); sh.size = Vector3(120, 0.2, 120); cs.shape = sh; cs.position.y = -0.1; sol.add_child(cs)
	var murs := Color(0.62, 0.48, 0.36)
	# maisons
	for p in [Vector3(-14, 0, -10), Vector3(-2, 0, -14), Vector3(11, 0, -11), Vector3(-15, 0, 6), Vector3(13, 0, 8), Vector3(0, 0, 14)]:
		_boite(p, Vector3(6, 3, 5), murs)
		var toit := MeshInstance3D.new(); var pr := PrismMesh.new(); pr.size = Vector3(6.6, 1.6, 5.6); toit.mesh = pr
		toit.material_override = _mat(Color(0.45, 0.40, 0.36)); toit.position = p + Vector3(0, 3.8, 0); add_child(toit)
	# murets, voitures, fûts
	_boite(Vector3(-5, 0, 0), Vector3(4, 1.1, 0.4), Color(0.6, 0.6, 0.6))
	_boite(Vector3(5, 0, 2), Vector3(0.4, 1.1, 4), Color(0.6, 0.6, 0.6))
	_boite(Vector3(2, 0, -5), Vector3(4.2, 1.5, 1.8), Color(0.25, 0.35, 0.55))
	_boite(Vector3(-8, 0, 12), Vector3(4.2, 1.5, 1.8), Color(0.7, 0.7, 0.68))
	_boite(Vector3(20, 0, -1), Vector3(1.2, 1.0, 1.2), Color(0.3, 0.45, 0.3))
	_boite(Vector3(-21, 0, -2), Vector3(1.2, 1.0, 1.2), Color(0.3, 0.45, 0.3))

func _civils(n: int) -> void:
	var rng := RandomNumberGenerator.new(); rng.seed = 7
	var ids := []
	for e in P.LISTE:
		if e[3] != "Importants" or e[0] in ["eve", "dola", "cynthia", "djessi"]:
			ids.append(e)
	for i in n:
		var e: Array = ids[i % ids.size()]
		var c := CharacterBody3D.new(); c.set_script(PnjScript)
		c.modele_path = "res://models/%s/%s_%s.glb" % [e[0], e[0], version]
		c.enfant = e[4] < 1.45
		c.age = e[0] in ["grand_pere", "grand_mere", "vieille_maigre", "vieux_canne", "pasteur"]
		var ok := false; var pos := Vector3.ZERO
		while not ok:
			pos = Vector3(rng.randf_range(-22, 22), 0.05, rng.randf_range(-20, 20))
			var cp := NavigationServer3D.map_get_closest_point(get_world_3d().navigation_map, pos)
			ok = abs(pos.x) < 24 and cp.distance_to(pos) < 0.6 and cp.y > -0.2 and cp.y < 0.6 and _libre(pos)
		c.position = pos
		add_child(c)

func _libre(p: Vector3) -> bool:
	# pas de départ à l'intérieur ou contre une maison / un mur
	var q := PhysicsShapeQueryParameters3D.new(); var sp := SphereShape3D.new(); sp.radius = 0.8
	q.shape = sp; q.transform = Transform3D(Basis(), p + Vector3(0, 1.0, 0)); q.collision_mask = 1
	return get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty()

func _tireur() -> void:
	tireur = Node3D.new(); tireur.position = Vector3(26, 0, 0); add_child(tireur)
	var mi := MeshInstance3D.new(); var cm := CylinderMesh.new(); cm.top_radius = 0.3; cm.bottom_radius = 0.3; cm.height = 1.8
	mi.mesh = cm; mi.position.y = 0.9; mi.material_override = _mat(Color(0.8, 0.1, 0.1)); tireur.add_child(mi)
	flash = OmniLight3D.new(); flash.light_color = Color(1, 0.8, 0.4); flash.omni_range = 8; flash.light_energy = 0; flash.position.y = 1.4; tireur.add_child(flash)
	son = AudioStreamPlayer3D.new(); son.stream = _detonation(); son.unit_size = 25; tireur.add_child(son)

func _detonation() -> AudioStreamWAV:
	# détonation synthétique : bruit + décroissance rapide (pas de fichier son externe)
	var rate := 22050; var n := int(rate * 0.45)
	var data := PackedByteArray(); data.resize(n * 2)
	var rng := RandomNumberGenerator.new(); var lp := 0.0
	for i in n:
		var t := float(i) / rate
		var env := exp(-t * 18.0) + 0.25 * exp(-t * 5.0)
		lp = lp * 0.55 + rng.randf_range(-1, 1) * 0.45
		var v := int(clamp(lp * env * 1.6, -1.0, 1.0) * 32000)
		data.encode_s16(i * 2, v)
	var w := AudioStreamWAV.new(); w.format = AudioStreamWAV.FORMAT_16_BITS; w.mix_rate = rate; w.data = data
	return w

func tirer(rafales := 6) -> void:
	rafale = rafales; t_rafale = 0.0

func _ui() -> void:
	var cl := CanvasLayer.new(); add_child(cl)
	var bas := HBoxContainer.new()
	bas.anchor_left = 0.0; bas.anchor_right = 1.0; bas.anchor_top = 1.0; bas.anchor_bottom = 1.0
	bas.offset_top = -70; bas.offset_bottom = -10; bas.alignment = BoxContainer.ALIGNMENT_CENTER; bas.add_theme_constant_override("separation", 10)
	cl.add_child(bas)
	for e in [["TIRS !", func(): tirer()], ["Tireur auto", func(): auto = not auto], ["Menu", func(): get_tree().change_scene_to_file("res://menu.tscn")]]:
		var b := Button.new(); b.text = e[0]; b.custom_minimum_size = Vector2(190, 54); b.add_theme_font_size_override("font_size", 21); b.pressed.connect(e[1]); bas.add_child(b)
	var haut := VBoxContainer.new(); haut.position = Vector2(14, 10); cl.add_child(haut)
	lbl = Label.new(); lbl.add_theme_font_size_override("font_size", 18)
	lbl_fps = Label.new(); lbl_fps.add_theme_font_size_override("font_size", 15)
	for l in [lbl, lbl_fps]:
		l.add_theme_color_override("font_outline_color", Color.BLACK); l.add_theme_constant_override("outline_size", 6); haut.add_child(l)

func _unhandled_input(ev: InputEvent) -> void:
	if ev is InputEventMouseButton:
		if ev.button_index == MOUSE_BUTTON_RIGHT and ev.pressed:
			# clic droit = placer le tireur et tirer
			var o := cam.project_ray_origin(ev.position); var d := cam.project_ray_normal(ev.position)
			if d.y < -0.01:
				var p := o + d * (-o.y / d.y); tireur.position = Vector3(p.x, 0, p.z); tirer()
		elif ev.button_index == MOUSE_BUTTON_LEFT: drag = ev.pressed
		elif ev.button_index == MOUSE_BUTTON_WHEEL_UP and ev.pressed: dist = max(6.0, dist - 1.5)
		elif ev.button_index == MOUSE_BUTTON_WHEEL_DOWN and ev.pressed: dist = min(70.0, dist + 1.5)
	elif (ev is InputEventMouseMotion and drag) or ev is InputEventScreenDrag:
		yaw -= ev.relative.x * 0.3; pitch = clamp(pitch - ev.relative.y * 0.2, -85.0, -8.0)
	elif ev is InputEventKey and ev.pressed:
		match ev.keycode:
			KEY_T, KEY_SPACE: tirer()
			KEY_ESCAPE: get_tree().change_scene_to_file("res://menu.tscn")

func _process(dt: float) -> void:
	if tireur == null or lbl == null:
		return
	if rafale > 0:
		t_rafale -= dt
		if t_rafale <= 0.0:
			rafale -= 1; t_rafale = 0.12 + randf() * 0.1
			flash.light_energy = 6.0; son.pitch_scale = randf_range(0.9, 1.1); son.play()
			for p in get_tree().get_nodes_in_group("pnj"):
				p.entendre_tir(tireur.position, 90.0)
	flash.light_energy = max(0.0, flash.light_energy - dt * 60.0)
	if auto:
		t_auto -= dt
		if t_auto <= 0.0:
			t_auto = randf_range(5.0, 9.0)
			var a := randf() * TAU; tireur.position = Vector3(cos(a) * 25, 0, sin(a) * 22); tirer(randi_range(3, 9))
	var r := Basis.from_euler(Vector3(deg_to_rad(pitch), deg_to_rad(yaw), 0))
	cam.position = centre + r * Vector3(0, 0, dist); cam.look_at(centre)
	var etats := [0, 0, 0, 0, 0]
	for p in get_tree().get_nodes_in_group("pnj"): etats[p.etat] += 1
	lbl.text = "Civils : %d calmes · %d en sursaut · %d en fuite · %d cachés · %d reviennent\nTIRS = bouton, T ou Espace   ·   clic droit = placer le tireur (cylindre rouge) et tirer   ·   glisser = tourner, molette = zoom" % etats
	var f := Engine.get_frames_per_second(); fps_hist.append(f)
	if fps_hist.size() > 120: fps_hist.pop_front()
	lbl_fps.text = "FPS %d (min %d)   %d PNJ (%s)   %s" % [f, fps_hist.min(), get_tree().get_nodes_in_group("pnj").size(), version, RenderingServer.get_video_adapter_name()]

func _autotest() -> void:
	Engine.max_physics_steps_per_frame = 40
	var dir := "/tmp/gal2_shots"; DirAccess.make_dir_recursive_absolute(dir)
	await get_tree().create_timer(4.0).timeout
	get_viewport().get_texture().get_image().save_jpg(dir + "/fuite_0_calme.jpg", 0.85)
	tirer(8)
	for k in [1, 2, 3]:
		await get_tree().create_timer(1.6).timeout
		get_viewport().get_texture().get_image().save_jpg("%s/fuite_%d.jpg" % [dir, k], 0.85)
	await get_tree().create_timer(9.0).timeout
	dist = 18.0; pitch = -30.0
	await get_tree().create_timer(0.3).timeout
	get_viewport().get_texture().get_image().save_jpg(dir + "/fuite_4_caches.jpg", 0.85)
	var etats := [0, 0, 0, 0, 0]
	for p in get_tree().get_nodes_in_group("pnj"): etats[p.etat] += 1
	print("ETATS ", etats)
	var abrites := 0
	for p in get_tree().get_nodes_in_group("pnj"):
		if p.etat == 3 and p.place != null and p.global_position.distance_to(p.place.global_position) < 1.0: abrites += 1
	for p in get_tree().get_nodes_in_group("pnj"):
		if not (p.etat == 3 and p.place != null and p.global_position.distance_to(p.place.global_position) < 1.0):
			print("PB etat=", p.etat, " pos=", p.global_position, " place=", p.place.global_position if p.place else Vector3.INF, " cible=", p.agent.target_position, " fini=", p.agent.is_navigation_finished(), " fuite=", p.t_fuite, " chemin=", p.agent.get_current_navigation_path().size())
	print("A_L_ABRI ", abrites, " / ", get_tree().get_nodes_in_group("pnj").size())
	var k := 0
	for p in get_tree().get_nodes_in_group("pnj"):
		if p.etat == 3 and k < 4:
			centre = p.global_position + Vector3(0, 0.6, 0); dist = 4.5; pitch = -18.0
			yaw = rad_to_deg(atan2(p.global_position.x - tireur.position.x, p.global_position.z - tireur.position.z)) + 150.0
			await get_tree().create_timer(0.4).timeout
			get_viewport().get_texture().get_image().save_jpg("%s/fuite_cache_%d.jpg" % [dir, k], 0.85)
			k += 1
	get_tree().quit()
