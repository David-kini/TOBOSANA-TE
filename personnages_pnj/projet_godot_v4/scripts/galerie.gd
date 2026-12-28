extends Node3D
# Galerie : un PNJ à la fois, 4 versions (PC normal / PC léger / Android normal / Android léger), toutes ses animations.
const P = preload("res://scripts/personnages.gd")
const VERSIONS := ["pc_normal", "pc_leger", "android_normal", "android_leger"]
const NOMS_V := ["PC normal", "PC léger", "Android normal", "Android léger"]
const UNE_FOIS := ["Se_baisser", "Chute_face", "Se_relever"]

var index := 0
var ver := 0
var anim_i := 0
var anims: PackedStringArray = []
var modele: Node3D
var ap: AnimationPlayer
var cam: Camera3D
var yaw := 15.0
var pitch := -8.0
var dist := 3.4
var tourne := false
var drag := false
var lbl_nom: Label
var lbl_info: Label
var lbl_anim: Label
var lbl_fps: Label
var btn_v: Button
var fps_hist := []

func _ready() -> void:
	_monde()
	_ui()
	_charge()
	if "autotest_galerie" in OS.get_cmdline_user_args():
		_autotest()

func _monde() -> void:
	var env := WorldEnvironment.new(); var e := Environment.new()
	e.background_mode = Environment.BG_COLOR; e.background_color = Color(0.62, 0.70, 0.78)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color(0.75, 0.75, 0.8); e.ambient_light_energy = 0.35
	e.tonemap_mode = Environment.TONE_MAPPER_AGX; env.environment = e; add_child(env)
	var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-50, 30, 0); sun.light_energy = 1.6; sun.shadow_enabled = true; add_child(sun)
	var sol := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(40, 40); sol.mesh = pm
	var m := StandardMaterial3D.new(); m.albedo_color = Color(0.36, 0.27, 0.20); m.roughness = 1.0; sol.material_override = m; add_child(sol)
	cam = Camera3D.new(); cam.fov = 40; add_child(cam)

func _bouton(parent: Node, t: String, cb: Callable, w := 150) -> Button:
	var b := Button.new(); b.text = t; b.custom_minimum_size = Vector2(w, 52); b.add_theme_font_size_override("font_size", 19)
	b.pressed.connect(cb); parent.add_child(b); return b

func _ui() -> void:
	var cl := CanvasLayer.new(); add_child(cl)
	var bas := HBoxContainer.new()
	bas.anchor_left = 0.0; bas.anchor_right = 1.0; bas.anchor_top = 1.0; bas.anchor_bottom = 1.0
	bas.offset_top = -70; bas.offset_bottom = -10; bas.offset_left = 10; bas.offset_right = -10
	bas.alignment = BoxContainer.ALIGNMENT_CENTER; bas.add_theme_constant_override("separation", 8); cl.add_child(bas)
	_bouton(bas, "◀ PNJ", func(): _perso(-1), 110)
	_bouton(bas, "PNJ ▶", func(): _perso(1), 110)
	_bouton(bas, "◀ Anim", func(): _anim(-1), 110)
	_bouton(bas, "Anim ▶", func(): _anim(1), 110)
	btn_v = _bouton(bas, "", func(): ver = (ver + 1) % 4; _charge(), 230)
	_bouton(bas, "Rotation", func(): tourne = not tourne, 120)
	_bouton(bas, "Menu", func(): get_tree().change_scene_to_file("res://menu.tscn"), 100)
	var haut := VBoxContainer.new(); haut.position = Vector2(16, 10); cl.add_child(haut)
	lbl_nom = Label.new(); lbl_nom.add_theme_font_size_override("font_size", 32)
	lbl_info = Label.new(); lbl_info.add_theme_font_size_override("font_size", 19)
	lbl_anim = Label.new(); lbl_anim.add_theme_font_size_override("font_size", 26)
	lbl_fps = Label.new(); lbl_fps.add_theme_font_size_override("font_size", 15)
	for l in [lbl_nom, lbl_info, lbl_anim, lbl_fps]:
		l.add_theme_color_override("font_outline_color", Color.BLACK); l.add_theme_constant_override("outline_size", 6); haut.add_child(l)
	var aide := Label.new()
	aide.text = "Glisser = tourner   Molette = zoom   ← → = PNJ   ↑ ↓ = animation   V = version   Échap = menu"
	aide.add_theme_font_size_override("font_size", 14); aide.anchor_top = 1.0; aide.anchor_bottom = 1.0; aide.offset_top = -95; aide.offset_left = 16
	cl.add_child(aide)

func _charge() -> void:
	var nom_anim := anims[anim_i] if anim_i < anims.size() else "Attente"
	if modele != null:
		modele.queue_free()
	var e: Array = P.LISTE[index]
	var chemin := "res://models/%s/%s_%s.glb" % [e[0], e[0], VERSIONS[ver]]
	if not ResourceLoader.exists(chemin):
		# fichier PNJ_MAKILA_pc_normal.pck absent : on passe à la version suivante
		ver = 1
		chemin = "res://models/%s/%s_%s.glb" % [e[0], e[0], VERSIONS[ver]]
	var sc: PackedScene = load(chemin)
	modele = sc.instantiate(); add_child(modele)
	var aps := modele.find_children("*", "AnimationPlayer", true, false)
	ap = aps[0] if aps.size() > 0 else null
	anims = []
	if ap:
		for a in ap.get_animation_list():
			anims.append(a)
			ap.get_animation(a).loop_mode = Animation.LOOP_NONE if a in UNE_FOIS else Animation.LOOP_LINEAR
	anim_i = max(0, anims.find(nom_anim))
	_joue()
	var tri := 0
	for mi in modele.find_children("*", "MeshInstance3D", true, false):
		var m: Mesh = mi.mesh
		for s in m.get_surface_count():
			var arr := m.surface_get_arrays(s)
			var idx = arr[Mesh.ARRAY_INDEX]
			tri += (idx.size() / 3) if idx != null else (arr[Mesh.ARRAY_VERTEX].size() / 3)
	lbl_nom.text = "%s   (%d / %d)" % [e[1], index + 1, P.LISTE.size()]
	lbl_info.text = "%s  ·  %s  ·  %.2f m  ·  %d triangles" % [e[2], e[3], e[4], tri]
	btn_v.text = "Version : " + NOMS_V[ver]

func _joue() -> void:
	if ap == null or anims.is_empty():
		return
	ap.play(anims[anim_i], 0.2)
	lbl_anim.text = "Animation : %s   (%d / %d)" % [anims[anim_i].replace("_", " "), anim_i + 1, anims.size()]

func _perso(d: int) -> void:
	index = (index + d + P.LISTE.size()) % P.LISTE.size(); _charge()

func _anim(d: int) -> void:
	if anims.is_empty(): return
	anim_i = (anim_i + d + anims.size()) % anims.size(); _joue()

func _unhandled_input(ev: InputEvent) -> void:
	if ev is InputEventMouseButton:
		if ev.button_index == MOUSE_BUTTON_LEFT: drag = ev.pressed
		elif ev.button_index == MOUSE_BUTTON_WHEEL_UP and ev.pressed: dist = max(1.0, dist - 0.2)
		elif ev.button_index == MOUSE_BUTTON_WHEEL_DOWN and ev.pressed: dist = min(9.0, dist + 0.2)
	elif (ev is InputEventMouseMotion and drag) or ev is InputEventScreenDrag:
		yaw -= ev.relative.x * 0.4; pitch = clamp(pitch - ev.relative.y * 0.3, -70.0, 20.0); tourne = false
	elif ev is InputEventKey and ev.pressed:
		match ev.keycode:
			KEY_LEFT: _perso(-1)
			KEY_RIGHT: _perso(1)
			KEY_UP: _anim(-1)
			KEY_DOWN: _anim(1)
			KEY_V: ver = (ver + 1) % 4; _charge()
			KEY_ESCAPE: get_tree().change_scene_to_file("res://menu.tscn")

func _process(dt: float) -> void:
	if tourne: yaw += dt * 20.0
	var h: float = P.LISTE[index][4]
	var cible := Vector3(0, h * 0.5, 0)
	if ap and modele:
		var sk: Skeleton3D = modele.find_children("*", "Skeleton3D", true, false)[0]
		var i := sk.find_bone("Hips")
		if i >= 0:
			var hp := sk.global_transform * sk.get_bone_global_pose(i).origin
			cible = Vector3(hp.x, max(0.35, hp.y), hp.z)
	var r := Basis.from_euler(Vector3(deg_to_rad(pitch), deg_to_rad(yaw), 0))
	cam.position = cible + r * Vector3(0, 0, dist * max(0.6, h / 1.7))
	cam.look_at(cible)
	var f := Engine.get_frames_per_second(); fps_hist.append(f)
	if fps_hist.size() > 120: fps_hist.pop_front()
	lbl_fps.text = "FPS %d (min %d)   %s" % [f, fps_hist.min(), RenderingServer.get_video_adapter_name()]

func _autotest() -> void:
	var dir := "/tmp/gal2_shots"
	DirAccess.make_dir_recursive_absolute(dir)
	await get_tree().create_timer(0.5).timeout
	var want := ["Courir", "Panique", "Se_cacher", "Pleurer_genoux", "Parler_agite", "Pleurer_sol"]
	for i in P.LISTE.size():
		index = i; ver = 2; _charge()
		var a: String = want[i % want.size()]
		anim_i = max(0, anims.find(a)); _joue()
		await get_tree().create_timer(0.7).timeout
		get_viewport().get_texture().get_image().save_jpg("%s/%02d_%s_%s.jpg" % [dir, i + 1, P.LISTE[i][0], a], 0.85)
	index = 0; anim_i = 0
	for v in 4:
		ver = v; _charge(); anim_i = max(0, anims.find("Courir")); _joue()
		await get_tree().create_timer(0.7).timeout
		get_viewport().get_texture().get_image().save_jpg("%s/version_%d.jpg" % [dir, v], 0.85)
	get_tree().quit()
