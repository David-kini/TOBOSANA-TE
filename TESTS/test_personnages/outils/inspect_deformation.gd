extends Node3D
## Contrôle des déformations : un soldat, chaque état, 3 angles.  -- DOSSIER VARIANTE
var out: String = "/tmp/shots_def"
var s: Soldat
var cam: Camera3D
var model: String = "soldat_complet_v9"
const STATES: Array = [["debout_arme", 0.0], ["debout_tir", 0.0], ["accroupi_arme", 0.0], ["accroupi_tir", 0.0], ["accroupi_marche", 0.575],
	["Move", 1.24], ["Move", 3.45], ["Jump", 0.0], ["ProneIdle", 0.0], ["ProneCrawl", 0.0], ["debout_changer_arme", 0.0], ["accroupi_machette", 0.0]]

func _ready() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	var v: int = 0
	if a.size() > 0:
		out = a[0]
	if a.size() > 1:
		v = int(a[1])
	if a.size() > 2:
		model = a[2]
	DirAccess.make_dir_recursive_absolute(out)
	var env: WorldEnvironment = WorldEnvironment.new()
	var e: Environment = Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.62, 0.68, 0.74)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.75, 0.75, 0.8)
	e.ambient_light_energy = 0.4
	env.environment = e
	add_child(env)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-40, 30, 0)
	add_child(sun)
	var sb: StaticBody3D = StaticBody3D.new()
	var cs: CollisionShape3D = CollisionShape3D.new()
	cs.shape = WorldBoundaryShape3D.new()
	sb.add_child(cs)
	add_child(sb)
	var fl: MeshInstance3D = MeshInstance3D.new()
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = Vector2(200, 200)
	fl.mesh = pm
	add_child(fl)
	cam = Camera3D.new()
	cam.fov = 45
	add_child(cam)
	s = Soldat.new()
	s.model_path = "res://ASSETS/models/characters/soldat/%s.glb" % model
	s.variant = v
	add_child(s)
	_run.call_deferred()

func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [out, name])

func _run() -> void:
	await get_tree().create_timer(0.5).timeout
	var k: int = 0
	for st in STATES:
		s.position = Vector3.ZERO
		s.rotation = Vector3.ZERO
		s.animator.go(st[0])
		s.move_dir = Vector3(0, 0, -st[1])
		await get_tree().create_timer(0.9).timeout
		var p: Vector3 = s.global_position
		var h: float = 0.4 if st[0].begins_with("Prone") else (0.75 if st[0].begins_with("accroupi") else 1.1)
		var angs: Array = [Vector3(1.3, 0.3, -1.5), Vector3(-1.6, 0.2, 0.6), Vector3(0.3, 0.5, 2.0)]
		for j in 3:
			cam.position = p + Vector3(0, h, 0) + angs[j] * (1.2 if st[0].begins_with("Prone") else 1.0)
			cam.look_at(p + Vector3(0, h, 0))
			await _shot("%02d_%s_%d" % [k, st[0], j])
		k += 1
	print("FIN OK")
	get_tree().quit()
