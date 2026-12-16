extends Node
## Mesure du coût d'image (appels de dessin, triangles) d'une carte, puis par groupe de nœuds masqué.
## godot --rendering-driver opengl3 --path . res://SCENES/monde.tscn -- --mesure --carte=kivunda --profil=WEB
var monde: Node

func _ready() -> void:
	monde = get_parent()
	while not bool(monde.get("pret")):
		await get_tree().process_frame
	for i in 30:
		await get_tree().process_frame
	var base: Vector2 = await _mesure()
	print("MESURE total appels=%d triangles=%d" % [base.x, base.y])
	var tp: float = 0.0
	var tf: float = 0.0
	for i in 60:
		await get_tree().process_frame
		tp += Performance.get_monitor(Performance.TIME_PROCESS)
		tf += Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS)
	print("MESURE scripts process=%.1f ms physique=%.1f ms (moyenne sur 60 images)" % [tp / 60.0 * 1000.0, tf / 60.0 * 1000.0])
	for nom in ["population", "joueur", "env", "nav", "hud"]:
		var n: Node = monde.get(nom)
		if n == null: continue
		n.process_mode = Node.PROCESS_MODE_DISABLED
		tp = 0.0
		for i in 60:
			await get_tree().process_frame
			tp += Performance.get_monitor(Performance.TIME_PROCESS)
		n.process_mode = Node.PROCESS_MODE_INHERIT
		print("MESURE sans %s : process=%.1f ms" % [nom, tp / 60.0 * 1000.0])
	var nb: int = 0
	for n in monde.find_children("*", "AnimationPlayer", true, false): nb += 1
	var nt: int = 0
	for n in monde.find_children("*", "AnimationTree", true, false): nt += 1
	var ns: int = monde.find_children("*", "Skeleton3D", true, false).size()
	print("MESURE AnimationPlayer=%d AnimationTree=%d Skeleton3D=%d" % [nb, nt, ns])
	if OS.get_cmdline_user_args().has("--rapide"):
		get_tree().quit()
		return
	var cibles: Array = []
	for n in monde.get_children():
		cibles.append(n)
	var zone: Node = monde.get("zone")
	if zone != null:
		for n in zone.get_children():
			cibles.append(n)
			for m in n.get_children():
				if m is Node3D: cibles.append(m)
	for n in cibles:
		if not (n is Node3D) or not (n as Node3D).visible:
			continue
		(n as Node3D).visible = false
		var v: Vector2 = await _mesure()
		(n as Node3D).visible = true
		var da: int = int(base.x - v.x)
		var dt: int = int(base.y - v.y)
		if da > 10 or dt > 20000:
			print("MESURE %-40s appels=%5d triangles=%8d" % [str(n.get_path()).substr(0, 40) + ":" + n.get_class(), da, dt])
	get_tree().quit()

func _mesure() -> Vector2:
	for i in 4:
		await RenderingServer.frame_post_draw
	var vp: RID = get_viewport().get_viewport_rid()
	return Vector2(RenderingServer.viewport_get_render_info(vp, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME),
		RenderingServer.viewport_get_render_info(vp, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME))
