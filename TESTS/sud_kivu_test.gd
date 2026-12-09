extends SceneTree
## Test sans rendu de la zone 6 (rive du lac, Minova–Kalehe) : construction, comptes, rien sur la route ni dans le lac,
## embarcations posées (sur la plage ou à flot), départ au sec.
func _init() -> void:
	var zone: SudKivuZone = SudKivuZone.new()
	root.add_child(zone)
	zone.setup("PC_LIGHT")
	for i in 200:
		zone.streamer.update_streaming(zone.start_pos)
	var t0: int = Time.get_ticks_msec()
	zone.build_objects()
	var res: Dictionary = {"objets_ms": Time.get_ticks_msec() - t0}
	res["batiments"] = zone.building_count
	res["hameaux"] = zone.hamlet_count
	res["bateaux"] = zone.boat_count
	res["lac_niveau"] = zone.lake_level
	var on_road: int = 0
	var wet: int = 0
	for o in zone.plan["objets"]:
		if o["type"] != "batiment":
			continue
		var x: float = float(o["x"])
		var z: float = float(o["z"])
		var e: Array = o["emprise"]
		if zone.road.distance_to_road(x, z) < zone.road.half_width + 0.5 * minf(float(e[0]), float(e[1])):
			on_road += 1
		if zone.ground(x, z) < zone.lake_level + 0.8:
			wet += 1
	res["batiments_sur_route"] = on_road
	res["batiments_mouilles"] = wet
	res["sol_route_ville"] = zone.ground(470, 560)
	res["sol_colline_nord"] = zone.ground(420, 250)
	res["fond_lac"] = zone.ground(512, 900)
	var ok: bool = zone.building_count > 150 and on_road == 0 and wet == 0 and zone.boat_count == 9 \
		and res["sol_route_ville"] > zone.lake_level + 2.0 and res["fond_lac"] < zone.lake_level - 3.0 and res["sol_colline_nord"] > res["sol_route_ville"] + 30.0
	res["ok"] = ok
	print(JSON.stringify(res, "  "))
	quit(0 if ok else 1)
