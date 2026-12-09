extends SceneTree
## Test sans rendu de la zone 4 (Goma) : construction, comptes, rien sur la route,
## bâtiments au-dessus du lac.
func _init() -> void:
	var t0: int = Time.get_ticks_msec()
	var zone: GomaZone = GomaZone.new()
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
	res["parcelles"] = zone.plan["objets"].filter(func(o): return o["type"] == "parcelle").size()
	res["vehicules"] = zone.vehicle_count
	res["bananiers"] = zone.banana_count
	var on_road: int = 0
	var low: int = 0
	for o in zone.plan["objets"]:
		if o["type"] != "batiment":
			continue
		var x: float = float(o["x"])
		var z: float = float(o["z"])
		var e: Array = o["emprise"]
		if zone.road.distance_to_road(x, z) < zone.road.half_width + 0.5 * minf(float(e[0]), float(e[1])):
			on_road += 1
		if zone.ground(x, z) < zone.lake_level + 1.0:
			low += 1
	res["batiments_sur_route"] = on_road
	res["batiments_sous_niveau_lac"] = low
	res["lac_niveau"] = zone.lake_level
	res["sol_route"] = zone.ground(300, 620)
	var ok: bool = zone.building_count > 700 and zone.vehicle_count > 50 and on_road == 0 and low == 0 and zone.lake != null \
		and res["sol_route"] > zone.lake_level + 2.0 and true
	res["ok"] = ok
	print(JSON.stringify(res, "  "))
	quit(0 if ok else 1)
