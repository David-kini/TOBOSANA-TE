extends SceneTree
## Streaming d'une vraie carte (Goma) : le joueur traverse la ville d'ouest en est puis revient ;
## on relève le nombre de cellules chargées, les chargements/déchargements et le temps par mise à jour.
## godot --headless --path . -s TESTS/streaming_zone_test.gd
func _init() -> void:
	var all_ok: bool = true
	for prof in ["PC_LIGHT", "PC_ULTRA"]:
		all_ok = _run(prof) and all_ok
	quit(0 if all_ok else 1)

func _run(prof: String) -> bool:
	var zone: GomaZone = GomaZone.new()
	root.add_child(zone)
	zone.setup(prof)
	var ws: WorldStreamer = zone.streamer
	var res: Dictionary = {}
	var pos: Vector3 = Vector3(70, 0, 620)
	for i in 60:
		ws.update_streaming(pos)
	res["cellules_au_depart"] = ws.loaded_count()
	var l0: int = ws.total_loads
	var u0: int = ws.total_unloads
	var peak: int = 0
	var worst: float = 0.0
	var cells_seen: Dictionary = {}
	for leg in 2:
		for i in 400:
			var x: float = 70.0 + (i / 399.0 if leg == 0 else 1.0 - i / 399.0) * 740.0
			pos = Vector3(x, 0, 620)
			var t0: int = Time.get_ticks_usec()
			ws.update_streaming(pos)
			worst = maxf(worst, float(Time.get_ticks_usec() - t0) / 1000.0)
			peak = maxi(peak, ws.loaded_count())
			cells_seen[ws.cell_of(pos)] = true
	res["cellules_max"] = peak
	res["cellules_a_la_fin"] = ws.loaded_count()
	res["chargements"] = ws.total_loads - l0
	res["dechargements"] = ws.total_unloads - u0
	res["cases_traversees"] = cells_seen.size()
	res["pire_mise_a_jour_ms"] = snappedf(worst, 0.1)
	# la mémoire reste bornée : le nombre de cellules chargées ne dérive pas pendant la traversée
	res["profil"] = prof
	res["ok"] = res["dechargements"] > 0 and res["chargements"] > 0 and peak <= int(res["cellules_au_depart"] * 1.25)
	print(JSON.stringify(res, "  "))
	zone.queue_free()
	return res["ok"]
