extends Node3D
## Test du soldat comme dans le jeu : joystick (un peu = marche, à fond = course), TIR, SAUT, ARME, POSTURE.
## Les déplacements (marche, course, saut d'obstacle, plongeon, reptation) sont faits par Soldat.

var soldat: Soldat
## 4 versions du soldat (aucune ne remplace l'autre) ; bouton QUALITÉ en haut
const QUALITES: Array = [["PC normal", "soldat_complet_v9"], ["PC léger", "soldat_pc_leger_v9"], ["Android normal", "soldat_android_normal_v9"], ["Android léger", "soldat_android_leger_v9"]]
var qualite: int = 0
var escouade: Array = []
var qual_btn: Button
var cam: Camera3D
var fps_label: Label
var state_label: Label
var fps_min: float = 999.0
var fps_acc: float = 0.0
var fps_n: int = 0
var yaw_off: float = 0.0
var enemies: Array[EnemySoldat] = []
var weapon_btn: Button
var flash: ColorRect
var msg_label: Label
var msg_t: float = 0.0
var player_hits: int = 0
## Commandes joueur (joystick analogique + boutons), style jeu mobile : pousser un peu = marcher, à fond = courir.
var pad: TouchOverlay
var pad_active: bool = true     ## devient vrai dès qu'on touche le joystick / le clavier / un bouton d'action
var stance: String = "debout"    ## debout / accroupi / couche
var cam_yaw: float = 0.0
var cam_pitch: float = -0.28
var fire_held: bool = false
var fire_cd: float = 0.0
const WALK_MIN: float = 0.45

func _ready() -> void:
	_world()
	_spawn()
	_ui()
	_pad_ui()

func _pad_ui() -> void:
	var layer: CanvasLayer = CanvasLayer.new()
	layer.layer = 2
	add_child(layer)
	pad = TouchOverlay.new()
	layer.add_child(pad)
	pad.pressed.connect(_pad_pressed)
	pad.released.connect(_pad_released)
	_pad_layout()
	get_viewport().size_changed.connect(_pad_layout)

func _pad_layout() -> void:
	pad.clear_buttons()
	var s: Vector2 = get_viewport().get_visible_rect().size
	# À droite, comme dans un jeu mobile : TIR (gros), SAUT, ARME, POSTURE (debout -> accroupi -> couché -> debout)
	var x: float = s.x - 20.0
	var y: float = s.y - 20.0
	pad.add_button("tir", "TIR", Rect2(x - 170, y - 330, 170, 150), true, Color(0.5, 0.05, 0.05, 0.55))
	pad.add_button("saut", "SAUT", Rect2(x - 150, y - 150, 150, 150), false, Color(0.1, 0.25, 0.45, 0.6))
	pad.add_button("posture", "DEBOUT", Rect2(x - 320, y - 120, 150, 120), false, Color(0.15, 0.3, 0.15, 0.6))
	pad.add_button("arme", "ARME", Rect2(x - 350, y - 270, 160, 110), false, Color(0.35, 0.2, 0.05, 0.6))
	pad.show_health = false
	_refresh_weapon_label()
	_refresh_stance_label()

func _refresh_stance_label() -> void:
	if pad != null:
		pad.set_label("posture", {"debout": "DEBOUT", "accroupi": "ACCROUPI", "couche": "COUCHÉ"}[stance])

func _next_stance() -> void:
	_set_stance({"debout": "accroupi", "accroupi": "couche", "couche": "debout"}[stance])

func _pad_pressed(id: String) -> void:
	pad_active = true
	match id:
		"tir":
			fire_held = true
		"saut":
			_jump()
		"arme":
			_on_button("WEAPON", 0.0)
		"posture":
			_next_stance()

func _pad_released(id: String) -> void:
	if id == "tir":
		fire_held = false

func _unhandled_key_input(e: InputEvent) -> void:
	var k: InputEventKey = e as InputEventKey
	if k == null or k.echo:
		return
	if k.physical_keycode == KEY_ENTER or k.physical_keycode == KEY_F:
		fire_held = k.pressed
		pad_active = true
	elif not k.pressed:
		return
	elif k.physical_keycode == KEY_SPACE:
		pad_active = true
		_jump()
	elif k.physical_keycode == KEY_C:
		pad_active = true
		_next_stance()
	elif k.physical_keycode == KEY_R:
		pad_active = true
		_on_button("WEAPON", 0.0)

func _set_stance(st: String) -> void:
	stance = st
	_refresh_stance_label()
	var a: CharacterAnimator = soldat.animator
	soldat.move_dir = Vector3.ZERO
	if st == "couche":
		a.go("couche_arme" if _arme2(a) else "ProneIdle")
	elif a.has_hand_anims:
		a.go(a.ready_state(st == "accroupi"))
	else:
		a.go("Crouch" if st == "accroupi" else "Move")

func _jump() -> void:
	var a: CharacterAnimator = soldat.animator
	if stance != "debout":
		_set_stance("debout")
		return
	var js: String = "debout_saut" if _arme2(a) else "Jump"
	if a.current() != js:
		a.go(js)

## Arme tenue à deux mains pendant les déplacements (pas pour la machette, tenue d'une main).
func _arme2(a: CharacterAnimator) -> bool:
	return a.has_armed_move and a.weapon_id != "machette"

## Joystick (ou ZQSD/WASD + Maj pour courir) -> vitesse : un peu = marche lente, à fond = course.
func _stick() -> Vector2:
	var v: Vector2 = pad.joy_vec
	var kk := Vector2(float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A)),
		float(Input.is_physical_key_pressed(KEY_S)) - float(Input.is_physical_key_pressed(KEY_W)))
	if kk.length() > 0.1:
		v = kk.normalized() * (1.0 if Input.is_physical_key_pressed(KEY_SHIFT) else 0.6)
	return v

func _pad_control(delta: float) -> void:
	var cd: Vector2 = pad.take_cam_delta()
	cam_yaw -= cd.x * 0.006
	cam_pitch = clampf(cam_pitch - cd.y * 0.004, -0.9, 0.25)
	var v: Vector2 = _stick()
	if v.length() > 0.1 or fire_held:
		pad_active = true
	fire_cd -= delta
	if not pad_active or soldat == null:
		return
	var a: CharacterAnimator = soldat.animator
	var cur: String = a.current()
	# ne pas couper une animation « d'action » en cours (saut, impact, changement d'arme, transitions couché)
	if cur in ["Jump", "debout_saut", "HitReaction", "Death", "StandToProne", "ProneToStand", "Vault", "Dive", "debout_changer_arme", "accroupi_changer_arme"]:
		if cur != "Jump" and cur != "debout_saut":
			soldat.move_dir = Vector3.ZERO
		return
	var m: float = clampf(v.length(), 0.0, 1.0)
	var dir: Vector3 = Vector3(v.x, 0.0, v.y).normalized().rotated(Vector3.UP, cam_yaw) if m > 0.1 else Vector3.ZERO
	if fire_held:
		soldat.rotation.y = lerp_angle(soldat.rotation.y, cam_yaw, clampf(delta * 12.0, 0.0, 1.0))
		soldat.move_dir = Vector3.ZERO
		if fire_cd <= 0.0:
			fire_cd = 0.15
			if stance == "couche":
				if a.weapon_id != "machette":
					_bruit_tir()
					for r in get("reactions") if get("reactions") != null else []:
						r.coup_de_feu(soldat.global_position)
				if _arme2(a):
					if cur != "couche_arme":
						a.go("couche_arme")
					a._flash_t = 0.06
				else:
					a.go("ProneFire")
			else:
				_player_fire(stance == "accroupi")
		return
	match stance:
		"debout":
			if m > 0.1:
				var spd: float
				if m < 0.75:
					spd = lerpf(WALK_MIN, CharacterAnimator.WALK_SPEED, m / 0.75)
				else:
					spd = lerpf(CharacterAnimator.WALK_SPEED, CharacterAnimator.RUN_SPEED, (m - 0.75) / 0.25)
				var mv: String = "MoveArme" if _arme2(a) else "Move"
				if cur != mv:
					a.go(mv)
				soldat.move_dir = dir * spd
			else:
				soldat.move_dir = Vector3.ZERO
				var rs: String = a.ready_state(false) if a.has_hand_anims else "Move"
				if cur != rs:
					a.go(rs)
		"accroupi":
			var walk: String = "accroupi_marche" if a.has_hand_anims else "Crouch"
			if m > 0.1:
				if cur != walk:
					a.go(walk)
				soldat.move_dir = dir * (0.575 if a.has_hand_anims else CharacterAnimator.CROUCH_SPEED)
			else:
				soldat.move_dir = Vector3.ZERO
				var rs2: String = a.ready_state(true) if a.has_hand_anims else "Crouch"
				if cur != rs2:
					a.go(rs2)
		"couche":
			soldat.move_dir = Vector3.ZERO
			if m > 0.1:
				soldat.rotation.y = lerp_angle(soldat.rotation.y, atan2(-dir.x, -dir.z), clampf(delta * 6.0, 0.0, 1.0))
				var cr: String = "couche_rampe" if _arme2(a) else "ProneCrawl"
				if cur != cr:
					a.go(cr)
			else:
				var ci: String = "couche_arme" if _arme2(a) else "ProneIdle"
				if cur != ci:
					a.go(ci)

func _world() -> void:
	var env: WorldEnvironment = WorldEnvironment.new()
	var e: Environment = Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.62, 0.70, 0.78)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.72, 0.72, 0.76)
	e.ambient_light_energy = 0.45
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.environment = e
	add_child(env)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, -35, 0)
	sun.light_energy = 0.95
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 25.0
	add_child(sun)
	var ground: StaticBody3D = StaticBody3D.new()
	var mi: MeshInstance3D = MeshInstance3D.new()
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = Vector2(300, 300)
	var sh: Shader = Shader.new()
	sh.code = "shader_type spatial;\nvarying vec3 wp;\nvoid vertex(){ wp = (MODEL_MATRIX * vec4(VERTEX,1.0)).xyz; }\nvoid fragment(){ vec2 g = abs(fract(wp.xz) - 0.5); float line = step(0.47, max(g.x, g.y)); vec2 g5 = abs(fract(wp.xz / 5.0) - 0.5); float l5 = step(0.485, max(g5.x, g5.y)); ALBEDO = mix(vec3(0.42, 0.37, 0.28), vec3(0.34, 0.30, 0.23), line) - vec3(0.12) * l5; ROUGHNESS = 1.0; }"
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = sh
	pm.material = mat
	mi.mesh = pm
	ground.add_child(mi)
	var cs: CollisionShape3D = CollisionShape3D.new()
	var bs: BoxShape3D = BoxShape3D.new()
	bs.size = Vector3(300, 1, 300)
	cs.shape = bs
	cs.position.y = -0.5
	ground.add_child(cs)
	add_child(ground)
	# obstacles : muret (à enjamber), caisses (couvert)
	_box(Vector3(0, 0.5, -0.6), Vector3(4.0, 1.0, 0.4), Color(0.30, 0.29, 0.27))
	_box(Vector3(-4, 0.6, -2.5), Vector3(1.2, 1.2, 1.2), Color(0.35, 0.40, 0.28))
	_box(Vector3(4, 0.4, -2.5), Vector3(1.4, 0.8, 0.8), Color(0.40, 0.33, 0.22))
	cam = Camera3D.new()
	cam.fov = 55.0
	add_child(cam)

func _box(pos: Vector3, size: Vector3, col: Color) -> void:
	var b: StaticBody3D = StaticBody3D.new()
	var m: MeshInstance3D = MeshInstance3D.new()
	var bm: BoxMesh = BoxMesh.new()
	bm.size = size
	var mt: StandardMaterial3D = StandardMaterial3D.new()
	mt.albedo_color = col
	bm.material = mt
	m.mesh = bm
	b.add_child(m)
	var c: CollisionShape3D = CollisionShape3D.new()
	var s: BoxShape3D = BoxShape3D.new()
	s.size = size
	c.shape = s
	b.add_child(c)
	b.position = pos
	b.collision_layer = 2
	b.collision_mask = 0
	add_child(b)

func _model_path() -> String:
	return "res://ASSETS/models/characters/soldat/%s.glb" % QUALITES[qualite][1]

func _spawn() -> void:
	if soldat != null:
		soldat.queue_free()
	soldat = Soldat.new()
	soldat.model_path = _model_path()
	soldat.variant = 0
	soldat.position = Vector3(0, 0.05, 2.5)
	soldat.collision_mask = 3
	add_child(soldat)
	_spawn_escouade()

## Escouade : 7 soldats du même modèle, habillés différemment (SoldatVariante), postés autour de la cour.
func _spawn_escouade() -> void:
	for e in escouade:
		if is_instance_valid(e):
			e.queue_free()
	escouade.clear()
	var places: Array = [[Vector3(-2.2, 0.05, -1.6), 0.3, "accroupi_arme"], [Vector3(2.0, 0.05, -1.7), -0.4, "debout_arme"],
		[Vector3(-5.0, 0.05, -4.2), 0.2, "debout_arme"], [Vector3(-3.6, 0.05, -1.0), 0.8, "accroupi_arme"],
		[Vector3(4.6, 0.05, -4.0), -0.3, "debout_arme"], [Vector3(5.6, 0.05, -1.2), -0.9, "accroupi_arme"], [Vector3(0.0, 0.05, -4.5), 0.0, "debout_arme"]]
	for i in places.size():
		var e: Soldat = Soldat.new()
		e.model_path = _model_path()
		e.variant = i + 1
		e.position = places[i][0]
		e.collision_mask = 1
		add_child(e)
		e.rotation.y = places[i][1]
		e.animator.go(places[i][2] if e.animator.has_hand_anims else "Move")
		escouade.append(e)

func _cycle_qualite() -> void:
	qualite = (qualite + 1) % QUALITES.size()
	qual_btn.text = "QUALITÉ : " + String(QUALITES[qualite][0])
	var t: Transform3D = soldat.global_transform
	_spawn()
	soldat.global_transform = t
	_set_stance("debout")
	_say("Modèle : " + String(QUALITES[qualite][0]))

func _ui() -> void:
	var layer: CanvasLayer = CanvasLayer.new()
	add_child(layer)
	var root: Control = Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(root)
	fps_label = Label.new()
	fps_label.position = Vector2(14, 8)
	fps_label.add_theme_font_size_override("font_size", 26)
	fps_label.add_theme_color_override("font_outline_color", Color.BLACK)
	fps_label.add_theme_constant_override("outline_size", 6)
	root.add_child(fps_label)
	state_label = Label.new()
	state_label.position = Vector2(14, 44)
	state_label.add_theme_font_size_override("font_size", 26)
	state_label.add_theme_color_override("font_outline_color", Color.BLACK)
	state_label.add_theme_constant_override("outline_size", 6)
	root.add_child(state_label)
	flash = ColorRect.new()
	flash.set_anchors_preset(Control.PRESET_FULL_RECT)
	flash.color = Color(0.9, 0.05, 0.05, 0.0)
	flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(flash)
	msg_label = Label.new()
	msg_label.position = Vector2(14, 80)
	msg_label.add_theme_font_size_override("font_size", 30)
	msg_label.add_theme_color_override("font_outline_color", Color.BLACK)
	msg_label.add_theme_constant_override("outline_size", 8)
	root.add_child(msg_label)
	# Interface de jeu : plus de panneau d'animations, seulement un petit bouton MENU en haut à droite
	var mb: Button = Button.new()
	mb.text = "MENU"
	mb.add_theme_font_size_override("font_size", 22)
	mb.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	mb.offset_left = -130.0
	mb.offset_right = -10.0
	mb.offset_top = 10.0
	mb.offset_bottom = 60.0
	mb.pressed.connect(_on_button.bind("MENU", 0.0))
	root.add_child(mb)
	qual_btn = Button.new()
	qual_btn.text = "QUALITÉ : " + String(QUALITES[qualite][0])
	qual_btn.add_theme_font_size_override("font_size", 20)
	qual_btn.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	qual_btn.offset_left = -420.0
	qual_btn.offset_right = -140.0
	qual_btn.offset_top = 10.0
	qual_btn.offset_bottom = 60.0
	qual_btn.focus_mode = Control.FOCUS_NONE
	qual_btn.pressed.connect(_cycle_qualite)
	root.add_child(qual_btn)

func _refresh_weapon_label(wid: String = "") -> void:
	if pad != null and soldat != null:
		if wid == "":
			wid = soldat.animator.weapon_id
		if msg_label != null and wid != soldat.animator.weapon_id:
			_say(String(CharacterAnimator.WEAPONS[wid]["label"]))

func _say(t: String) -> void:
	msg_label.text = t
	msg_t = 2.5

func enemy_fired(e: EnemySoldat) -> void:
	# 40 % de chances de toucher le joueur
	if randf() < 0.4:
		player_hits += 1
		flash.color.a = 0.45
		_say("TOUCHÉ ! (%d)" % player_hits)
		var st: String = soldat.animator.current()
		if st == "Move" or st == "MoveArme" or st == "CinematicAim" or st == "Crouch" or st == "debout_arme" or st == "debout_tir":
			soldat.move_dir = Vector3.ZERO
			soldat.animator.go("HitReaction")
	else:
		_say("Tir manqué")

var _son_tir: AudioStreamPlayer
func _bruit_tir() -> void:
	if _son_tir == null:
		_son_tir = AudioStreamPlayer.new()
		_son_tir.stream = load("res://ASSETS/sons/tir_fusil.wav")
		_son_tir.max_polyphony = 4
		_son_tir.volume_db = -4.0
		add_child(_son_tir)
	_son_tir.pitch_scale = randf_range(0.94, 1.06)
	_son_tir.play()

func _player_fire(crouched: bool = false) -> void:
	var anm: CharacterAnimator = soldat.animator
	if anm.weapon_id != "machette":
		_bruit_tir()
	if anm.has_hand_anims:
		var c: bool = crouched or anm.current().begins_with("accroupi")
		if anm.weapon_id == "machette":
			anm.go(anm.ready_state(c))
		else:
			anm.go("accroupi_tir" if c else "debout_tir")
		anm._flash_t = 0.0 if anm.weapon_id == "machette" else 0.06
	else:
		anm.go("CinematicAim")
		anm.fire()
	soldat.move_dir = Vector3.ZERO
	var fwd: Vector3 = -soldat.global_transform.basis.z
	var best: EnemySoldat = null
	var best_ang: float = 0.45   # ~25°
	for e in enemies:
		if not is_instance_valid(e) or e.dead:
			continue
		var d: Vector3 = e.global_position - soldat.global_position
		d.y = 0.0
		var a: float = fwd.angle_to(d.normalized())
		if a < best_ang and d.length() < 60.0:
			best_ang = a
			best = e
	if best != null:
		best.hit()
		_say("Ennemi touché" if not best.dead else "Ennemi abattu")
	else:
		_say("Personne en face")

func _add_enemy() -> void:
	enemies = enemies.filter(func(x): return is_instance_valid(x))
	if enemies.size() >= 6:
		_say("6 ennemis maximum")
		return
	var e: EnemySoldat = EnemySoldat.new()
	var slots: Array = [Vector3(-4, 0.05, -6.5), Vector3(4, 0.05, -6.5), Vector3(0, 0.05, -11), Vector3(-8, 0.05, -9), Vector3(8, 0.05, -9), Vector3(0, 0.05, -16)]
	e.position = slots[enemies.size() % slots.size()]
	e.target = soldat
	e.main = self
	e.collision_mask = 3
	add_child(e)
	e.animator.set_weapon(soldat.animator.weapon_id)
	enemies.append(e)
	_say("Ennemi ajouté (%d)" % enemies.size())

func _on_button(state: String, speed: float) -> void:
	if not state in ["WEAPON", "ENEMY_ADD", "ENEMY_CLEAR", "FIRE", "FIRE_C", "MENU"]:
		pad_active = false   # un bouton du panneau reprend la main sur le joystick
		stance = "couche" if state.begins_with("Prone") else ("accroupi" if state.begins_with("accroupi") or state.begins_with("Crouch") else "debout")
	if state == "MENU":
		Global.go_menu()
		return
	if state == "RESET":
		for e in enemies:
			if is_instance_valid(e):
				e.queue_free()
		enemies.clear()
		_spawn()
		return
	if state == "WEAPON":
		var anm: CharacterAnimator = soldat.animator
		if anm.has_hand_anims and anm.current() not in ["ProneIdle", "ProneFire", "ProneCrawl", "Sleep", "Death"]:
			soldat.move_dir = Vector3.ZERO
			var nid: String = anm.request_weapon(anm.current().begins_with("accroupi") or anm.current() == "Crouch")
			_refresh_weapon_label(nid)
		else:
			anm.cycle_weapon()
			_refresh_weapon_label()
		return
	if state == "ENEMY_ADD":
		_add_enemy()
		return
	if state == "ENEMY_CLEAR":
		for e in enemies:
			if is_instance_valid(e) and not e.dead:
				e.hit(); e.hit(); e.hit()
		return
	if state == "FIRE" or state == "FIRE_C":
		_player_fire(state == "FIRE_C")
		return
	if state == "Vault" or state == "Dive":
		_pass_through(2.8)
	var forward: Vector3 = -soldat.global_transform.basis.z
	if state == "Move" or state == "Crouch" or state == "accroupi_marche":
		soldat.animator.go(state)
		soldat.move_dir = forward * speed
	elif state in ["debout_arme", "accroupi_arme"]:
		soldat.move_dir = Vector3.ZERO
		soldat.animator.go(soldat.animator.ready_state(state == "accroupi_arme"))
	else:
		soldat.move_dir = Vector3.ZERO
		soldat.animator.go(state)

## Pendant le saut d'obstacle et le plongeon, le soldat traverse les obstacles (l'animation les enjambe).
func _pass_through(sec: float) -> void:
	var s: Soldat = soldat
	s.collision_mask = 1
	await get_tree().create_timer(sec).timeout
	if is_instance_valid(s):
		s.collision_mask = 3

func _process(delta: float) -> void:
	var f: float = Engine.get_frames_per_second()
	fps_acc += f
	fps_n += 1
	if fps_n > 60:
		fps_min = minf(fps_min, f)
	fps_label.text = "FPS %d  (moy %d, min %d)" % [int(f), int(fps_acc / fps_n), int(fps_min)]
	state_label.text = ""
	flash.color.a = maxf(0.0, flash.color.a - delta * 1.2)
	msg_t -= delta
	if msg_t <= 0.0:
		msg_label.text = ""
	# caméra : derrière-côté, suit le soldat en douceur
	_pad_control(delta)
	var p: Vector3 = soldat.global_position
	# caméra 3e personne derrière l'épaule ; glisser sur l'écran (hors joystick) pour tourner
	var eye_h: float = {"debout": 1.45, "accroupi": 1.0, "couche": 0.6}[stance]
	var off: Vector3 = Vector3(0.6, 0.0, 3.4).rotated(Vector3.RIGHT, cam_pitch).rotated(Vector3.UP, cam_yaw)
	var target: Vector3 = p + Vector3(0, eye_h, 0) + off
	cam.global_position = cam.global_position.lerp(target, clampf(delta * 6.0, 0.0, 1.0)) if cam.global_position.length() > 0.1 else target
	cam.look_at(p + Vector3(0, eye_h, 0) + Vector3(0.6, 0, 0).rotated(Vector3.UP, cam_yaw) - Vector3(0, 0, 4).rotated(Vector3.UP, cam_yaw))
