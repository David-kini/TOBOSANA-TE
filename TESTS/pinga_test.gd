extends SceneTree
## Test sans rendu de la carte « Hauteurs de Pinga » : construction, comptes, cases sur le sol, rien sur les pistes,
## passerelle au-dessus de l'eau, départ hors de l'eau.
func _init() -> void:
	var t0: int = Time.get_ticks_msec()
	var zone: PingaZone = PingaZone.new()
	root.add_child(zone)
	zone.setup("PC_LIGHT")
	var t1: int = Time.get_ticks_msec()
	for i in 200:
		zone.streamer.update_streaming(zone.start_pos)
	var t2: int = Time.get_ticks_msec()
	zone.build_objects()
	var t3: int = Time.get_ticks_msec()
	var res: Dictionary = {"setup_ms": t1 - t0, "streaming_ms": t2 - t1, "objets_ms": t3 - t2}
	res["batiments"] = zone.building_count
	res["hameaux"] = zone.hamlet_count
	res["bananiers"] = zone.banana_count
	res["herbes"] = zone.grass_count
	var huts: int = 0
	var on_road: int = 0
	var in_water: int = 0
	for o in zone.plan["objets"]:
		if o["type"] != "batiment":
			continue
		var x: float = float(o["x"])
		var z: float = float(o["z"])
		if String(o["model"]).begins_with("village/"):
			huts += 1
		var e: Array = o["emprise"]
		var r: float = 0.5 * minf(float(e[0]), float(e[1]))
		if zone.road.distance_to_road(x, z) < zone.road.half_width + r or zone.streets.edge_distance(x, z) < r * 0.8:
			on_road += 1
		if zone.river.distance_to(x, z) < zone.river.width * 0.5 + 3.0:
			in_water += 1
	res["cases_chaume"] = huts
	res["batiments_sur_piste"] = on_road
	res["batiments_dans_eau"] = in_water
	var br: Node3D = zone.footbridge
	var pb: Dictionary = zone.plan["passerelle"]
	var lvl: float = zone.river.level_at_s(zone.river.nearest(float(pb["x"]), float(pb["z"])).y)
	res["passerelle_tablier"] = br.position.y if br != null else -1.0
	res["passerelle_eau"] = lvl
	var sp: Vector3 = zone.start_pos
	res["depart_hors_eau"] = zone.river.distance_to(sp.x, sp.z) > 20.0
	res["sol_centre"] = zone.ground(530, 470)
	res["sol_ruisseau"] = zone.ground(575, PingaRelief.stream_z(575))
	var ok: bool = zone.building_count >= 180 and huts >= 120 and on_road == 0 and in_water == 0 and br != null \
		and res["passerelle_tablier"] > lvl + 0.5 and res["depart_hors_eau"] and res["sol_centre"] > res["sol_ruisseau"] + 10.0
	res["ok"] = ok
	print(JSON.stringify(res, "  "))
	quit(0 if ok else 1)
