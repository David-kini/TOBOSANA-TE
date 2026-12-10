extends Node3D
## Test du soldat (téléphone et PC) : un bouton par animation, FPS, caméra qui suit.
## Les déplacements (marche, course, saut d'obstacle, plongeon, reptation) sont faits par Soldat.

const GROUPS: Array = [
	["Menu", [["< MENU", "MENU", 0.0]]],
	["Arme et ennemis", [["ARME", "WEAPON", 0.0], ["+ ENNEMI", "ENEMY_ADD", 0.0], ["Ennemis : tous morts", "ENEMY_CLEAR", 0.0]]],
	["Debout", [["Attente", "Move", 0.0], ["Marche", "Move", 1.24], ["Course", "Move", 3.45], ["Tourner G", "TurnLeft", 0.0], ["Tourner D", "TurnRight", 0.0],
		["Arme au pied", "WeaponRest", 0.0], ["Viser", "CinematicAim", 0.0], ["Tirer", "FIRE", 0.0]]],
	["Accroupi / couvert", [["Accroupi", "Crouch", 0.0], ["Marche accroupi", "Crouch", 0.66], ["Se cacher", "Hide", 0.0], ["Couvert debout", "CoverStand", 0.0],
		["Regarder", "CoverPeek", 0.0], ["Couvert bas", "CoverLow", 0.0]]],
	["Au sol", [["Se coucher", "ProneIdle", 0.0], ["Tir couché", "ProneFire", 0.0], ["Ramper", "ProneCrawl", 0.0], ["Se relever", "Move", 0.0], ["Plongeon", "Dive", 0.0], ["Dormir", "Sleep", 0.0]]],
	["Actions", [["Obstacle", "Vault", 0.0], ["Touché", "HitReaction", 0.0], ["Chute", "Fall", 0.0], ["Se relever (chute)", "GetUp", 0.0], ["Mort", "Death", 0.0], ["Recommencer", "RESET", 0.0]]],
]

var soldat: Soldat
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

func _ready() -> void:
	_world()
	_spawn()
	_ui()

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

func _spawn() -> void:
	if soldat != null:
		soldat.queue_free()
	soldat = Soldat.new()
	soldat.position = Vector3(0, 0.05, 2.5)
	soldat.collision_mask = 3
	add_child(soldat)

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
	# panneau de boutons à droite, défilant
	var sc: ScrollContainer = ScrollContainer.new()
	sc.set_anchors_preset(Control.PRESET_RIGHT_WIDE)
	sc.offset_left = -460.0
	sc.offset_right = -6.0
	sc.offset_top = 6.0
	sc.offset_bottom = -6.0
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	root.add_child(sc)
	var vb: VBoxContainer = VBoxContainer.new()
	vb.custom_minimum_size = Vector2(440, 0)
	sc.add_child(vb)
	for g in GROUPS:
		var t: Label = Label.new()
		t.text = g[0]
		t.add_theme_font_size_override("font_size", 24)
		t.add_theme_color_override("font_outline_color", Color.BLACK)
		t.add_theme_constant_override("outline_size", 6)
		vb.add_child(t)
		var grid: GridContainer = GridContainer.new()
		grid.columns = 2
		vb.add_child(grid)
		for b in g[1]:
			var btn: Button = Button.new()
			btn.text = b[0]
			btn.custom_minimum_size = Vector2(214, 72)
			btn.add_theme_font_size_override("font_size", 24)
			btn.pressed.connect(_on_button.bind(b[1], b[2]))
			if b[1] == "WEAPON":
				weapon_btn = btn
				_refresh_weapon_label()
			grid.add_child(btn)

func _refresh_weapon_label() -> void:
	if weapon_btn != null and soldat != null:
		weapon_btn.text = "Arme : " + String(CharacterAnimator.WEAPONS[soldat.animator.weapon_id]["label"])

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
		if st == "Move" or st == "CinematicAim" or st == "Crouch":
			soldat.move_dir = Vector3.ZERO
			soldat.animator.go("HitReaction")
	else:
		_say("Tir manqué")

func _player_fire() -> void:
	soldat.animator.go("CinematicAim")
	soldat.animator.fire()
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
		_say("Personne en face (tourne avec Tourner G / D)")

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
		soldat.animator.cycle_weapon()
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
	if state == "FIRE":
		_player_fire()
		return
	if state == "Vault" or state == "Dive":
		_pass_through(2.8)
	var forward: Vector3 = -soldat.global_transform.basis.z
	if state == "Move" or state == "Crouch":
		soldat.animator.go(state)
		soldat.move_dir = forward * speed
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
	state_label.text = "Animation : " + soldat.animator.current()
	flash.color.a = maxf(0.0, flash.color.a - delta * 1.2)
	msg_t -= delta
	if msg_t <= 0.0:
		msg_label.text = ""
	# caméra : derrière-côté, suit le soldat en douceur
	var p: Vector3 = soldat.global_position
	var target: Vector3 = p + Vector3(-2.6, 1.7, 3.6)
	cam.global_position = cam.global_position.lerp(target, clampf(delta * 4.0, 0.0, 1.0)) if cam.global_position.length() > 0.1 else target
	cam.look_at(p + Vector3(0, 0.8, 0))
