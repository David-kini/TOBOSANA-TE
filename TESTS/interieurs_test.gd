extends SceneTree
## Test physique des bâtiments où l'on entre (TOOLS/blender/batiments_interieurs.py) :
## chaque bâtiment est posé seul sur un sol plat avec sa collision au maillage (KivundaZone.interior_shape) ;
## un joueur (même capsule que WORLD/player/forest_walk.gd) suit un trajet : il entre par la porte,
## traverse les pièces et monte les escaliers. On vérifie qu'il atteint chaque point et la bonne hauteur.
## Points du trajet en coordonnées du plan Blender (x, y) ; Godot : (x, hauteur, -y).

const DIR: String = "res://ASSETS/models/buildings/ville/"
const WALK: float = 4.5
const GRAVITY: float = 20.0

const ROUTES: Dictionary = {
	"eglise_interieur": [
		# portail -> allée centrale -> chœur (3 marches) -> retour -> bas-côté ouest -> escalier de la tribune
		{"pts": [[0, -16], [0, -10.5], [0, -7.5], [0, 6.0], [0, 9.0]], "z": 0.57},
		{"pts": [[0, -16], [0, -10.5], [0, -7.5], [0, 6.2], [-5.0, 6.2], [-5.0, -2.2], [-5.1, -8.4], [-2.0, -10.0]], "z": 3.12},
	],
	"hopital_interieur": [
		# hall -> couloir -> cage d'escalier (deux volées) -> couloir de l'étage -> pédiatrie
		{"pts": [[0, -9], [0, -4.5], [0, -0.45], [0.65, 1.2], [0.65, 5.1], [-0.65, 5.1], [-0.65, 1.2], [0, -0.45], [7.0, -0.45], [7.0, -3.5]], "z": 3.42},
		{"pts": [[0, -9], [0, -0.45], [0.65, 1.2], [0.65, 5.1], [-0.65, 5.1], [-0.65, 1.2], [0, 0.0], [-0.65, 1.2], [-0.65, 5.1], [0.65, 5.1], [0.65, 1.2], [0, -0.45], [0, -9]], "z": 0.0},
		# porte des urgences -> couloir -> sortie est
		{"pts": [[9.6, -9], [9.6, -3.0], [9.6, -0.45], [14.0, -0.45]], "z": -1.0},
	],
	"maison_r1_salon": [
		{"pts": [[-1.5, -7], [-1.5, -3.3], [-4.25, -3.4], [-4.25, 2.6], [-3.05, 2.6], [-3.05, -1.8], [-1.0, -1.8]], "z": 3.12},
		# monter puis redescendre et ressortir
		{"pts": [[-1.5, -7], [-1.5, -3.3], [-4.25, -3.4], [-4.25, 2.6], [-3.05, 2.6], [-3.05, -1.8], [-3.05, 2.6], [-4.25, 2.6], [-4.25, -3.4], [-1.5, -3.3], [-1.5, -7]], "z": 0.0},
		{"pts": [[-1.5, -7], [-1.5, -3.0], [0.2, -1.8], [2.6, -1.8], [6.5, -1.8]], "z": -1.0},
	],
	"maison_boutique_r1": [
		{"pts": [[4.55, -8], [4.55, -2.5], [5.2, 0.0], [5.2, 3.6], [3.9, 3.6], [3.9, 0.0], [3.9, -2.5], [1.5, -2.5]], "z": 3.12},
		{"pts": [[-2.5, -8], [-2.5, -3.0], [0.5, -2.6], [1.5, 0.0], [1.5, 2.5]], "z": 0.12},
	],
	"maison_r2_interieur": [
		{"pts": [[-3.55, -8], [-3.55, -2.5], [-2.9, 0.4], [-2.9, 4.1], [-4.2, 4.1], [-4.2, 0.4], [-2.9, 0.4], [-2.9, 4.1], [-4.2, 4.1], [-4.2, 0.4], [-3.55, -2.5], [-1.5, -2.5], [0.5, -1.5]], "z": 6.12},
	],
}

var body: CharacterBody3D

func _init() -> void:
	await process_frame
	var res: Dictionary = {}
	var ok: bool = true
	for name in ROUTES:
		var plist: Array[Dictionary] = ModelBatch.parts(DIR + name + ".gltf")
		var st: StaticBody3D = StaticBody3D.new()
		root.add_child(st)
		var shape: ConcavePolygonShape3D = KivundaZone.interior_shape(plist)
		var cs: CollisionShape3D = CollisionShape3D.new()
		cs.shape = shape
		st.add_child(cs)
		var gcs: CollisionShape3D = CollisionShape3D.new()
		var gb: BoxShape3D = BoxShape3D.new()
		gb.size = Vector3(200, 1, 200)
		gcs.shape = gb
		gcs.position.y = -0.5
		st.add_child(gcs)
		var hidden_surfaces: int = 0
		for part in plist:
			var m: Mesh = part["mesh"]
			hidden_surfaces += m.get_surface_count() - KivundaZone.visible_mesh(m).get_surface_count()
		var routes: Array = []
		for r in ROUTES[name]:
			var out: Dictionary = await _walk(r["pts"])
			out["hauteur_attendue"] = r["z"]
			var good: bool = out["atteints"] == r["pts"].size() and (r["z"] < 0.0 or absf(out["hauteur_finale"] - r["z"]) < 0.25)
			out["ok"] = good
			ok = ok and good
			routes.append(out)
		res[name] = {"faces_collision": shape.get_faces().size() / 3, "surfaces_cachees": hidden_surfaces, "trajets": routes}
		ok = ok and hidden_surfaces >= 1
		st.queue_free()
		await physics_frame
	res["ok"] = ok
	print(JSON.stringify(res, "  "))
	quit(0 if ok else 1)

func _walk(pts: Array) -> Dictionary:
	body = CharacterBody3D.new()
	var cs: CollisionShape3D = CollisionShape3D.new()
	var cap: CapsuleShape3D = CapsuleShape3D.new()
	cap.radius = 0.35
	cap.height = 1.8
	cs.shape = cap
	cs.position.y = 0.9
	body.add_child(cs)
	root.add_child(body)
	body.global_position = Vector3(pts[0][0], 0.3, -pts[0][1])
	await physics_frame
	var reached: int = 1
	var hmax: float = 0.0
	var stuck_at: Array = []
	for i in range(1, pts.size()):
		var target: Vector2 = Vector2(pts[i][0], -pts[i][1])
		var frames: int = 0
		while frames < 60 * 12:
			var p: Vector3 = body.global_position
			var dv: Vector2 = target - Vector2(p.x, p.z)
			if dv.length() < 0.22:
				break
			var dir: Vector2 = dv.normalized() * minf(WALK, dv.length() * 8.0)
			body.velocity.x = dir.x
			body.velocity.z = dir.y
			if body.is_on_floor():
				body.velocity.y = 0.0
			else:
				body.velocity.y -= GRAVITY / 60.0
			body.move_and_slide()
			hmax = maxf(hmax, body.global_position.y)
			await physics_frame
			frames += 1
		var p2: Vector3 = body.global_position
		if Vector2(p2.x, p2.z).distance_to(target) < 0.3:
			reached += 1
		else:
			stuck_at = [snappedf(p2.x, 0.01), snappedf(-p2.z, 0.01), snappedf(p2.y, 0.01), "vers", pts[i]]
			break
	# laisse retomber / se poser
	for k in 20:
		body.velocity = Vector3(0, body.velocity.y - GRAVITY / 60.0, 0)
		if body.is_on_floor():
			body.velocity.y = 0.0
		body.move_and_slide()
		await physics_frame
	var out: Dictionary = {"atteints": reached, "points": pts.size(), "hauteur_finale": snappedf(body.global_position.y, 0.01), "hauteur_max": snappedf(hmax, 0.01)}
	if not stuck_at.is_empty():
		out["bloque"] = stuck_at
	body.queue_free()
	await physics_frame
	return out
