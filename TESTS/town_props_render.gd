extends Node3D
## Rendu rapide (sans terrain ni forêt) des éléments de la ville : clôture, mur de parcelle, étals, bananiers, véhicules, pont.
func _flat(_x: float, _z: float) -> float:
	return 0.0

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
	pm.size = Vector2(200, 200)
	g.mesh = pm
	g.material_override = TownMaterials.tri("concrete_pavers", 2.5, Color(0.8, 0.5, 0.35))
	add_child(g)
	var gc: Callable = Callable(self, "_flat")
	TownProps.fence(self, PackedVector2Array([Vector2(-8, 4), Vector2(8, 4)]), gc, [0.5], 3)
	TownMaterials.begin_batch()
	TownProps.parcel_wall(self, Vector2(14, 12), 0.0, 14.0, 12.0, 1.0, "brique", gc)
	TownMaterials.end_batch(self)
	for i in 4:
		var st: MarketStall = MarketStall.new()
		add_child(st)
		st.build(i)
		st.position = Vector3(-10 + i * 3.6, 0, -4)
	for v in 4:
		var mi: MeshInstance3D = MeshInstance3D.new()
		mi.mesh = BananaFactory.make(v)
		mi.material_override = BananaFactory.material()
		mi.position = Vector3(-14 + v * 2.5, 0, 9)
		add_child(mi)
	var vx: float = -6.0
	for m in ["vehicule_4x4_blanc", "pickup_gris", "taxi_break", "moto_125"]:
		var ps: PackedScene = load("res://ASSETS/models/vehicles/ville/%s.gltf" % m)
		var n: Node3D = ps.instantiate()
		n.position = Vector3(vx, 0, 14)
		n.rotation.y = 0.6
		add_child(n)
		vx += 4.5
	var br: ArchBridge = ArchBridge.new()
	add_child(br)
	br.build(10.0)
	br.position = Vector3(0, 10.0, -60)
	var cam: Camera3D = Camera3D.new()
	cam.fov = 60
	add_child(cam)
	var shots: Array = [["props", Vector3(-3, 1.8, 9), Vector3(-6, 1.0, -4)], ["mur", Vector3(2, 2.0, 28), Vector3(14, 1.0, 14)], ["pont", Vector3(25, 3.0, -20), Vector3(0, 4, -60)]]
	for s in shots:
		cam.global_position = s[1]
		cam.look_at(s[2])
		for i in 8:
			await get_tree().process_frame
		get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/ville_props_%s_%s.png" % [s[0], tag])
	get_tree().quit()
