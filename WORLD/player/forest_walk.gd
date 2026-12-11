extends Node3D
## Scène jouable : marche à la première personne dans la forêt en monde ouvert (chargement par zones, sans écran de chargement).
## ZQSD/WASD marcher, Maj courir, Espace sauter, souris regarder, F1 changer de profil (PC_LIGHT/PC_ULTRA), F2 changer de biome, F3 / Maj+F3 heure +1 / -1 (jour, crépuscule, nuit), F4 cycle jour/nuit automatique, Échap libérer la souris.
const WALK: float = 4.5
const RUN: float = 8.5
const GRAVITY: float = 20.0
const BIOMES: Array[String] = ["dense_jungle", "light_forest", "mountain_forest"]

@export var zone_mode: bool = false
@export var zone_name: String = "mabila"   ## "mabila", "kivunda" (village + ville) ou "pinga" (hameaux de chaume)
var streamer: WorldStreamer
var zone: Node3D
var env: ForestEnvironment
var cycle_minutes: float = 0.0   ## --cycle=20 ou F4 : le jour dure 20 min réelles
var hour: float = 10.5   ## heure du jour (F3 / Maj+F3 ou --heure=22)
var body: CharacterBody3D
var cam: Camera3D
var label: Label
var profile: String = "PC_LIGHT"
var biome_i: int = 0
var yaw: float = 0.0
var crouching: bool = false
var pitch: float = 0.0

func _ready() -> void:
	if Engine.has_meta("profil_choisi"):   # choix fait dans l'écran de lancement (SCENES/lanceur.tscn)
		profile = String(Engine.get_meta("profil_choisi"))
		hour = float(Engine.get_meta("heure_choisie", hour))
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--profile="): profile = a.substr(10)
		if a.begins_with("--heure="): hour = float(a.substr(8))
		if a.begins_with("--cycle="): cycle_minutes = float(a.substr(8))
	var l: CanvasLayer = CanvasLayer.new()
	label = Label.new()
	label.position = Vector2(12, 8)
	l.add_child(label)
	add_child(l)
	_start()
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func _start() -> void:
	if streamer != null:
		streamer.queue_free()
	if env != null:
		env.queue_free()
	if body != null:
		body.queue_free()
	if zone != null:
		zone.queue_free()
		zone = null
	var start: Vector3 = Vector3(64.0, 0.0, 64.0)
	if zone_mode:
		match zone_name:
			"kivunda": zone = KivundaZone.new()
			"pinga": zone = PingaZone.new()
			"camps": zone = CampsZone.new()
			"goma": zone = GomaZone.new()
			"sud_kivu": zone = SudKivuZone.new()
			_: zone = MabilaPlanZone.new()
		add_child(zone)
		zone.setup(profile)
		streamer = zone.streamer
		start = zone.start_pos
	else:
		streamer = WorldStreamer.new()
		add_child(streamer)
		streamer.setup(profile, BIOMES[biome_i], 4242)
	env = ForestEnvironment.new()
	env.open_land = zone_mode and zone_name in ["kivunda", "pinga", "camps", "goma", "sud_kivu"]
	add_child(env)
	env.cycle_minutes = cycle_minutes
	env.setup(profile, hour)
	for i in 300:
		streamer.update_streaming(start)
	if zone != null:
		zone.build_objects()
		if zone.has_method("set_night"):
			env.night_changed.connect(zone.set_night)   # fenêtres, feux de camp et lampadaires suivent l'heure
			env.set_time(hour)
	start.y = streamer.generator.height_at(start.x, start.z) + 1.5
	body = CharacterBody3D.new()
	var cs: CollisionShape3D = CollisionShape3D.new()
	var cap: CapsuleShape3D = CapsuleShape3D.new()
	cap.radius = 0.35
	cap.height = 1.8
	cs.shape = cap
	cs.position.y = 0.9
	body.add_child(cs)
	cam = Camera3D.new()
	cam.position.y = 1.65
	cam.fov = 80.0
	cam.far = 900.0
	body.add_child(cam)
	add_child(body)
	body.global_position = start

func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		yaw -= e.relative.x * 0.0022
		pitch = clampf(pitch - e.relative.y * 0.0022, -1.45, 1.45)
	elif e is InputEventMouseButton and e.pressed:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	elif e is InputEventKey and e.pressed:
		if e.keycode == KEY_ESCAPE:
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		elif e.keycode == KEY_F1:
			profile = "PC_ULTRA" if profile == "PC_LIGHT" else "PC_LIGHT"
			_start()
		elif e.keycode == KEY_F2:
			biome_i = (biome_i + 1) % BIOMES.size()
			_start()
		elif e.keycode == KEY_F10 and ResourceLoader.exists("res://SCENES/lanceur.tscn"):
			get_tree().change_scene_to_file("res://SCENES/lanceur.tscn")
		elif e.keycode == KEY_F4:
			env.cycle_minutes = 0.0 if env.cycle_minutes > 0.0 else 20.0
			cycle_minutes = env.cycle_minutes
			print("cycle jour/nuit automatique : ", "20 min par jour" if cycle_minutes > 0.0 else "arrêté")
		elif e.keycode == KEY_F3:
			hour = fposmod(hour + (-1.0 if e.shift_pressed else 1.0), 24.0)   # F3 : +1 h, Maj+F3 : -1 h
			env.set_time(hour)
			print("heure ", hour)
		elif e.keycode == KEY_F9 and has_node("/root/Campaign"):
			# provisoire (pas encore de missions jouables) : marque la mission comme terminée -> carte suivante
			get_node("/root/Campaign").finish_mission()

func _physics_process(dt: float) -> void:
	body.rotation.y = yaw
	cam.rotation.x = pitch
	var d: Vector2 = Vector2.ZERO
	if Input.is_physical_key_pressed(KEY_W): d.y -= 1.0
	if Input.is_physical_key_pressed(KEY_S): d.y += 1.0
	if Input.is_physical_key_pressed(KEY_A): d.x -= 1.0
	if Input.is_physical_key_pressed(KEY_D): d.x += 1.0
	d = d.normalized()
	crouching = Input.is_physical_key_pressed(KEY_C)
	var spd: float = RUN if Input.is_physical_key_pressed(KEY_SHIFT) else WALK
	if crouching:
		spd = 2.0
	cam.position.y = lerpf(cam.position.y, 0.9 if crouching else 1.65, 10.0 * dt)
	var dir: Vector3 = body.global_transform.basis * Vector3(d.x, 0.0, d.y)
	body.velocity.x = dir.x * spd
	body.velocity.z = dir.z * spd
	if body.is_on_floor():
		body.velocity.y = 6.0 if Input.is_physical_key_pressed(KEY_SPACE) else 0.0
	else:
		body.velocity.y -= GRAVITY * dt
	body.move_and_slide()
	var g: float = streamer.generator.height_at(body.global_position.x, body.global_position.z)
	if body.global_position.y < g - 3.0:
		body.global_position.y = g + 1.5
		body.velocity = Vector3.ZERO
	streamer.update_streaming(body.global_position)

func _process(_dt: float) -> void:
	var hid: String = ""
	if zone != null and zone.hiding != null and crouching and zone.hiding.is_hidden_at(body.global_position):
		hid = " | CACHÉ"
	label.text = hid + "%d FPS | %s | %s | cellules %d | pos %d, %d\nF1 profil  F2 biome  Maj courir  C s'accroupir (cachettes dans les buissons)  Espace sauter  Échap souris" % [Engine.get_frames_per_second(), profile, BIOMES[biome_i], streamer.loaded_count(), int(body.global_position.x), int(body.global_position.z)]
