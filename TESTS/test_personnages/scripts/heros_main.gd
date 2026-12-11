extends Node3D
## Petite zone de test : héros, obstacles, ennemis IA, boutons d'animation, mesure des FPS.

const LOD0 := preload("res://models/heros_complet_peau_corrigee.glb")  # modèle complet 55k + animations armées
const LOD1 := preload("res://models/heros_lod1_peau_corrigee.glb")
const LOD2 := preload("res://models/heros_lod2_peau_corrigee.glb")
const ARENA := 13.0

var overlay: TouchOverlay
var player: Player
var nav: NavigationRegion3D
var sun: DirectionalLight3D
var enemies: Array = []
var covers: Array = []
var tracers: Array = []
var kills := 0
var quality := 0           # 0 haute, 1 moyenne, 2 basse
var player_lod := 0
var stats := {}            # clé -> [frames, temps, pire_dt]
var enemy_stats := {}      # nb ennemis -> [frames, temps]
var fps_smooth := 60.0
var fps_peak := 0.0
var spawn_points := [Vector3(-9, 0, -10), Vector3(0, 0, -11), Vector3(9, 0, -10), Vector3(-11, 0, -2), Vector3(11, 0, -3), Vector3(-10, 0, 6), Vector3(10, 0, 7)]

func _ready() -> void:
	randomize()
	_build_world()
	player = Player.new()
	add_child(player)
	player.setup(self, LOD0)
	player.global_position = Vector3(0, 0.1, 10)
	player.died.connect(func(): overlay.big_text = "MORT - appuie sur REJOUER")
	overlay = TouchOverlay.new()
	var layer := CanvasLayer.new()
	add_child(layer)
	layer.add_child(overlay)
	overlay.pressed.connect(_on_pressed)
	overlay.released.connect(_on_released)
	get_viewport().size_changed.connect(_layout)
	await get_tree().process_frame
	_layout()
	spawn_enemy()

func _layout() -> void:
	var s := get_viewport().get_visible_rect().size
	overlay.clear_buttons()
	var W := s.x
	var H := s.y
	var bw := 108.0
	var bh := 46.0
	var x0 := W - 5 * (bw + 6) - 8
	var top := [["spawn", "+ ENNEMI"], ["stats", "STATS FPS"], ["quality", "QUALITE"], ["lod", "MODELE"], ["reset", "REJOUER"]]
	for i in top.size():
		overlay.add_button(top[i][0], top[i][1], Rect2(x0 + i * (bw + 6), 10, bw, bh), false, Color(0.1, 0.2, 0.4, 0.6))
	var keys := SoldierVisual.ANIMS.keys()
	for i in keys.size():
		var r := Rect2(x0 + (i % 5) * (bw + 6), 64 + (i / 5) * (bh + 6), bw, bh)
		overlay.add_button("anim:" + keys[i], SoldierVisual.LABELS[keys[i]], r, false, Color(0.25, 0.25, 0.1, 0.55))
	var y3 := 64 + int(ceil(keys.size() / 5.0)) * (bh + 6)
	overlay.add_button("weapon", "ARME", Rect2(x0, y3, bw * 2 + 6, bh), false, Color(0.35, 0.2, 0.05, 0.6))
	overlay.add_button("menu", "MENU", Rect2(x0 + 4 * (bw + 6), y3, bw, bh), false, Color(0.3, 0.05, 0.05, 0.6))
	overlay.add_button("fire", "TIR", Rect2(W - 210, H - 370, 180, 150), true, Color(0.5, 0.05, 0.05, 0.5))
	overlay.add_button("crouch", "ACCROUPI", Rect2(W - 390, H - 200, 165, 72), false)
	overlay.add_button("prone", "COUCHE", Rect2(W - 210, H - 200, 180, 72), false)
	_update_labels()

func _update_labels() -> void:
	overlay.set_label("quality", ["QUALITE: HAUTE", "QUALITE: MOY", "QUALITE: BASSE"][quality])
	overlay.set_label("lod", "MODELE: " + ["55k", "12k", "5k"][player_lod])
	overlay.set_label("weapon", "ARME: " + SoldierVisual.WEAPONS[player.next_weapon_label()]["label"])

func _on_pressed(id: String) -> void:
	if id == "fire":
		player.firing = true
	elif id == "crouch":
		player.set_stance("crouch")
	elif id == "prone":
		player.set_stance("prone")
	elif id == "spawn":
		spawn_enemy()
	elif id == "stats":
		overlay.show_stats = not overlay.show_stats
	elif id == "quality":
		quality = (quality + 1) % 3
		_apply_quality()
	elif id == "lod":
		player_lod = (player_lod + 1) % 3
		player.change_model([LOD0, LOD1, LOD2][player_lod])
		_update_labels()
	elif id == "weapon":
		player.cycle_weapon()
		_update_labels()
	elif id == "menu":
		Global.go_menu()
	elif id == "reset":
		_reset()
	elif id.begins_with("anim:"):
		if not player.dead:
			player.play_test(id.substr(5))

func _on_released(id: String) -> void:
	if id == "fire":
		player.firing = false

func _apply_quality() -> void:
	sun.shadow_enabled = quality == 0
	get_viewport().scaling_3d_scale = 0.7 if quality == 2 else 1.0
	_update_labels()

func _reset() -> void:
	for e in enemies.duplicate():
		remove_enemy(e)
	kills = 0
	player.respawn(Vector3(0, 0.1, 10))
	overlay.big_text = ""
	spawn_enemy()

# ---------------------------------------------------------------- monde
func _mat(c: Color, tex: Texture2D = null, scale := 1.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = 0.9
	if tex:
		m.albedo_texture = tex
		m.uv1_scale = Vector3(scale, scale, scale)
		m.uv1_triplanar = scale > 0.0 and false
	return m

func _noise_tex(freq: float, a: Color, b: Color) -> NoiseTexture2D:
	var n := FastNoiseLite.new()
	n.frequency = freq
	var t := NoiseTexture2D.new()
	t.width = 256
	t.height = 256
	t.seamless = true
	t.noise = n
	var g := Gradient.new()
	g.set_color(0, a)
	g.set_color(1, b)
	t.color_ramp = g
	return t

func _add_block(pos: Vector3, size: Vector3, mat: Material, cover := true, rot_y := 0.0) -> void:
	var sb := StaticBody3D.new()
	sb.collision_layer = 1
	sb.position = pos + Vector3(0, size.y * 0.5, 0)
	sb.rotation.y = rot_y
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = size
	cs.shape = bs
	sb.add_child(cs)
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	sb.add_child(mi)
	nav.add_child(sb)
	if cover:
		var b := Basis(Vector3.UP, rot_y)
		var hx := size.x * 0.5 + 0.6
		var hz := size.z * 0.5 + 0.6
		for off in [Vector3(hx, 0, 0), Vector3(-hx, 0, 0), Vector3(0, 0, hz), Vector3(0, 0, -hz)]:
			covers.append({"pos": pos + b * off, "h": size.y})

func _build_world() -> void:
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.62, 0.7, 0.78)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.55, 0.58, 0.62)
	e.ambient_light_energy = 0.45
	e.fog_enabled = true
	e.fog_light_color = Color(0.62, 0.7, 0.78)
	e.fog_density = 0.006
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.tonemap_white = 1.6
	env.environment = e
	add_child(env)
	sun = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, 35, 0)
	sun.light_energy = 1.0
	sun.light_color = Color(1.0, 0.95, 0.85)
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 30.0
	add_child(sun)

	nav = NavigationRegion3D.new()
	var nm := NavigationMesh.new()
	nm.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS
	nm.agent_radius = 0.35
	nm.agent_height = 1.6
	nm.agent_max_climb = 0.25
	nm.cell_size = 0.25
	nm.cell_height = 0.25
	nav.navigation_mesh = nm
	add_child(nav)

	var ground := _mat(Color(1, 1, 1), _noise_tex(0.03, Color(0.25, 0.2, 0.13), Color(0.36, 0.3, 0.19)), 6.0)
	var wood := _mat(Color(1, 1, 1), _noise_tex(0.08, Color(0.38, 0.27, 0.15), Color(0.5, 0.37, 0.2)), 1.0)
	var concrete := _mat(Color(1, 1, 1), _noise_tex(0.05, Color(0.33, 0.33, 0.31), Color(0.45, 0.44, 0.41)), 1.0)
	var sand := _mat(Color(1, 1, 1), _noise_tex(0.2, Color(0.36, 0.33, 0.22), Color(0.47, 0.42, 0.29)), 1.0)
	var rust := _mat(Color(1, 1, 1), _noise_tex(0.06, Color(0.3, 0.33, 0.25), Color(0.42, 0.3, 0.2)), 1.0)

	# sol
	var gsb := StaticBody3D.new()
	var gcs := CollisionShape3D.new()
	var gbs := BoxShape3D.new()
	gbs.size = Vector3(ARENA * 2 + 2, 1, ARENA * 2 + 2)
	gcs.shape = gbs
	gcs.position.y = -0.5
	gsb.add_child(gcs)
	var gmi := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(ARENA * 2 + 2, ARENA * 2 + 2)
	gmi.mesh = pm
	gmi.material_override = ground
	gsb.add_child(gmi)
	nav.add_child(gsb)
	# murs d'enceinte
	_add_block(Vector3(0, 0, -ARENA), Vector3(ARENA * 2, 2.4, 0.5), concrete, false)
	_add_block(Vector3(0, 0, ARENA), Vector3(ARENA * 2, 2.4, 0.5), concrete, false)
	_add_block(Vector3(-ARENA, 0, 0), Vector3(0.5, 2.4, ARENA * 2), concrete, false)
	_add_block(Vector3(ARENA, 0, 0), Vector3(0.5, 2.4, ARENA * 2), concrete, false)
	# obstacles : sacs de sable (bas), caisses, murs en ruine, carcasse
	_add_block(Vector3(-3, 0, 6), Vector3(2.6, 0.95, 0.6), sand)
	_add_block(Vector3(3.5, 0, 5.5), Vector3(2.6, 0.95, 0.6), sand, true, 0.3)
	_add_block(Vector3(0, 0, 2), Vector3(1.2, 1.2, 1.2), wood)
	_add_block(Vector3(1.3, 0, 2.3), Vector3(1.2, 2.2, 1.2), wood)
	_add_block(Vector3(-6.5, 0, 1), Vector3(4, 2.3, 0.4), concrete)
	_add_block(Vector3(6.5, 0, 0), Vector3(0.4, 2.3, 3.5), concrete)
	_add_block(Vector3(-2, 0, -3), Vector3(2.6, 0.95, 0.6), sand, true, -0.2)
	_add_block(Vector3(3, 0, -4), Vector3(1.2, 1.2, 1.2), wood)
	_add_block(Vector3(-7, 0, -6), Vector3(1.2, 1.2, 1.2), wood)
	_add_block(Vector3(7.5, 0, -7), Vector3(3.8, 1.6, 1.8), rust)
	_add_block(Vector3(0, 0, -8), Vector3(3, 2.3, 0.4), concrete)
	_add_block(Vector3(-4.5, 0, -9.5), Vector3(2.6, 0.95, 0.6), sand)
	_add_block(Vector3(-9, 0, 9), Vector3(1.2, 1.2, 1.2), wood)
	_add_block(Vector3(9, 0, 9.5), Vector3(2.6, 0.95, 0.6), sand)
	nav.bake_navigation_mesh(false)

# ---------------------------------------------------------------- ennemis
func spawn_enemy() -> void:
	if enemies.size() >= 12:
		return
	var best: Vector3 = spawn_points[0]
	var tries := spawn_points.duplicate()
	tries.shuffle()
	for p in tries:
		if p.distance_to(player.global_position) > 9.0:
			best = p
			break
	var e := Enemy.new()
	add_child(e)
	e.setup(self, LOD2)
	e.global_position = best + Vector3(randf_range(-0.5, 0.5), 0.1, randf_range(-0.5, 0.5))
	enemies.append(e)

func remove_enemy(e) -> void:
	enemies.erase(e)
	e.queue_free()

func on_enemy_killed(_e) -> void:
	kills += 1

func find_cover(e: Enemy):
	var space := get_world_3d().direct_space_state
	var pp: Vector3 = player.global_position
	var best = null
	var best_score := INF
	for c in covers:
		var p: Vector3 = c.pos
		var dp := p.distance_to(pp)
		if dp < 5.0 or dp > 22.0 or abs(p.x) > ARENA - 0.6 or abs(p.z) > ARENA - 0.6:
			continue
		var taken := false
		for o in enemies:
			if o != e and not o.dead and o.has_cover and o.cover.distance_to(p) < 1.2:
				taken = true
		if taken:
			continue
		# caché accroupi ?
		var q := PhysicsRayQueryParameters3D.create(p + Vector3(0, 0.9, 0), pp + Vector3(0, 1.3, 0), 1)
		if not space.intersect_ray(q):
			continue
		# visible debout (pour tirer) ? sinon moins bien noté
		var q2 := PhysicsRayQueryParameters3D.create(p + Vector3(0, 1.5, 0), pp + Vector3(0, 1.3, 0), 1)
		var score := p.distance_to(e.global_position) + randf() * 3.0
		if space.intersect_ray(q2):
			score += 12.0
		if score < best_score:
			best_score = score
			best = p
	return best

# ---------------------------------------------------------------- effets
func spawn_tracer(a: Vector3, b: Vector3, col: Color) -> void:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	var l := a.distance_to(b)
	if l < 0.05:
		return
	bm.size = Vector3(0.015, 0.015, l)
	mi.mesh = bm
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = col
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	mi.global_position = (a + b) * 0.5
	mi.look_at_from_position(mi.global_position, b, Vector3.UP if abs((b - a).normalized().y) < 0.98 else Vector3.RIGHT)
	tracers.append([mi, 0.06])

func _process(dt: float) -> void:
	for t in tracers.duplicate():
		t[1] -= dt
		if t[1] <= 0:
			t[0].queue_free()
			tracers.erase(t)
	# FPS
	var inst := 1.0 / maxf(dt, 0.0001)
	fps_smooth = lerp(fps_smooth, inst, 0.05)
	var fps := Engine.get_frames_per_second()
	fps_peak = max(fps_peak, fps)
	var key: String = player.test_anim if player.test_anim != "" else player.vis.current
	if key != "" and Time.get_ticks_msec() > 4000 and dt < 0.5:
		if not stats.has(key):
			stats[key] = [0, 0.0, 0.0]
		stats[key][0] += 1
		stats[key][1] += dt
		stats[key][2] = max(stats[key][2], dt)
	var alive := 0
	for e in enemies:
		if not e.dead:
			alive += 1
	var ek := str(mini(alive, 6))
	if not enemy_stats.has(ek):
		enemy_stats[ek] = [0, 0.0]
	enemy_stats[ek][0] += 1
	enemy_stats[ek][1] += dt
	overlay.fps_text = "%d FPS  (max %d)" % [fps, fps_peak]
	overlay.health = player.health / 100.0
	overlay.hud_lines = PackedStringArray([
		"Ennemis: %d   Tues: %d" % [alive, kills],
		"Triangles: %dk   Appels: %d" % [Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1000, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)],
		"Anim: %s   Posture: %s" % [SoldierVisual.LABELS.get(key, key), {"stand": "debout", "crouch": "accroupi", "prone": "couche"}[player.stance]],
		"Tirs: %d   Touches: %d" % [player.shots, player.hits],
	])
	if Engine.get_process_frames() % 30 == 0:
		_build_stats_text()

func _build_stats_text() -> void:
	var rows := []
	for k in stats:
		var s = stats[k]
		if s[1] > 0.3:
			rows.append([s[0] / s[1], k, s])
	rows.sort_custom(func(a, b): return a[0] < b[0])
	var lines := PackedStringArray(["FPS moyen par animation du heros (du plus lourd au plus leger)"])
	for r in rows:
		lines.append("%-14s %5.1f FPS moy   pire %4.0f FPS   (%d s)" % [SoldierVisual.LABELS.get(r[1], r[1]), r[0], 1.0 / max(r[2][2], 0.0001), int(r[2][1])])
	lines.append("FPS moyen selon le nombre d'ennemis vivants")
	var ks := enemy_stats.keys()
	ks.sort()
	var parts := PackedStringArray()
	for k in ks:
		var s = enemy_stats[k]
		if s[1] > 0.3:
			parts.append("%s%s: %d" % [k, "+" if k == "6" else "", int(s[0] / s[1])])
	lines.append("  " + "   ".join(parts))
	overlay.stats_text = "\n".join(lines)
