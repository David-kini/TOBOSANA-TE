extends SceneTree
## Nuit : lumières bon marché. Construit Kivunda, passe à la nuit puis au jour, vérifie fenêtres, feux, lampadaires,
## nombre de lumières réelles (plafonné) et phases de lune.
func _init() -> void:
	var zone: KivundaZone = KivundaZone.new()
	root.add_child(zone)
	zone.setup("PC_LIGHT")
	var env: ForestEnvironment = ForestEnvironment.new()
	env.open_land = true
	root.add_child(env)
	env.setup("PC_LIGHT", 10.5)
	zone.build_objects()
	env.night_changed.connect(zone.set_night)
	var res: Dictionary = {}
	res["vitres_materiaux"] = zone.window_materials.size()
	var nl: NightLights = zone.night_lights
	res["lampadaires"] = nl.lamps.size() if nl != null else 0
	res["feux"] = nl.fires.size() if nl != null else 0
	env.set_time(12.0)
	res["emission_jour"] = _max_em(zone)
	env.set_time(22.0)
	res["emission_nuit"] = _max_em(zone)
	var eteintes: int = 0
	for m in zone.window_materials:
		if m.emission_energy_multiplier < 0.01:
			eteintes += 1
	res["groupes_eteints"] = eteintes
	res["flammes_visibles_nuit"] = nl != null and nl.visible
	var lights: int = 0
	for c in nl.get_children():
		if c is OmniLight3D:
			lights += 1
	res["omni_max"] = lights
	var phases: Array = []
	for age in [0.0, 7.4, 14.8, 22.1]:
		env.moon_age = age
		env.set_time(23.0)
		phases.append(snappedf(float(env.sky_mat.get_shader_parameter("moon_phase")), 0.01))
	res["phases_lune"] = phases
	env.cycle_minutes = 10.0
	var h0: float = env.hour
	for i in 120:
		env._process(0.5)
	res["cycle_heures_en_60s"] = snappedf(fposmod(env.hour - h0, 24.0), 0.01)
	res["ok"] = res["vitres_materiaux"] > 0 and res["lampadaires"] > 5 and res["emission_jour"] == 0.0 and res["emission_nuit"] > 0.5 \
		and lights <= NightLights.MAX_LIGHTS and phases[0] < 0.05 and phases[2] > 0.95 and absf(res["cycle_heures_en_60s"] - 2.4) < 0.1
	print(JSON.stringify(res, "  "))
	quit(0 if res["ok"] else 1)

func _max_em(zone) -> float:
	var mx: float = -1.0
	for m in zone.window_materials:
		mx = maxf(mx, m.emission_energy_multiplier)
	return mx
