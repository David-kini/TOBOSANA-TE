extends SceneTree
## Test sans rendu de la carte Kivunda : construction, temps, comptes, pont, rues, bâtiments posés au sol.
func _init() -> void:
	var t0: int = Time.get_ticks_msec()
	var zone: KivundaZone = KivundaZone.new()
	root.add_child(zone)
	zone.setup("PC_LIGHT")
	var t1: int = Time.get_ticks_msec()
	print("setup fait ", t1 - t0)
	for i in 200:
		zone.streamer.update_streaming(zone.start_pos)
	var t2: int = Time.get_ticks_msec()
	zone.build_objects()
	var t3: int = Time.get_ticks_msec()
	print("setup ", t1 - t0, " streaming ", t2 - t1, " objets ", t3 - t2)
	var res: Dictionary = {}
	res["setup_ms"] = t1 - t0
	res["streaming_ms"] = t2 - t1
	res["objets_ms"] = t3 - t2
	res["batiments"] = zone.building_count
	res["batiments_interieur"] = zone.interior_count
	res["vehicules"] = zone.vehicle_count
	res["bananiers"] = zone.banana_count
	res["herbes"] = zone.grass_count
	res["noeuds"] = zone.objects_node.get_child_count()
	var g: TerrainGenerator = zone.streamer.generator
	var bc: Vector2 = zone.bridge_center
	res["pont_tablier"] = zone.deck_h
	res["pont_eau"] = zone.river.level_at_s(zone.river.nearest(bc.x, bc.y).y)
	res["sol_village"] = g.height_at(250, 560)
	res["sol_ville"] = g.height_at(840, 500)
	res["sol_eglise"] = g.height_at(250, 690)
	res["route_rampe_ouest"] = g.height_at(bc.x - 60, bc.y + 2)
	res["route_rampe_est"] = g.height_at(bc.x + 60, bc.y - 2)
	var ok: bool = zone.building_count > 300 and zone.vehicle_count > 20 and res["pont_tablier"] > res["pont_eau"] + 5.0
	res["ok"] = ok
	print(JSON.stringify(res, "  "))
	quit(0 if ok else 1)
