extends SceneTree
## Test de l'enchaînement des cartes : données de campagne, étapes sautées (cartes à construire),
## puis chargement réel d'une carte par la transition (étape « Le retour des habitants » -> Hauteurs de Pinga).
func _init() -> void:
	await process_frame
	var c: Node = root.get_node("/root/Campaign")
	var res: Dictionary = {}
	res["etapes"] = c.steps.size()
	var built: Array = []
	for m in c.maps:
		if c.map_ready(m):
			built.append(m)
	res["cartes_construites"] = built
	res["premiere"] = c.next_playable(-1)
	var i_temoins: int = -1
	var i_retour: int = -1
	for k in c.steps.size():
		if c.steps[k]["id"] == "c1_temoins": i_temoins = k
		if c.steps[k]["id"] == "c6_retour": i_retour = k
	res["apres_c1_temoins"] = c.steps[c.next_playable(i_temoins)]["id"]
	res["sautees_apres_c1"] = c.skipped_between(i_temoins, c.next_playable(i_temoins)).size()
	res["apres_derniere"] = c.next_playable(c.steps.size() - 1)
	var t0: int = Time.get_ticks_msec()
	c.go_to(i_retour, [])
	var ok_scene: bool = false
	for f in 4000:
		await process_frame
		if current_scene != null and current_scene.name == "PingaWalk":
			ok_scene = true
			break
	res["chargement_pinga_ms"] = Time.get_ticks_msec() - t0
	res["scene_chargee"] = current_scene.name if current_scene != null else "aucune"
	# les 6 cartes sont construites : plus aucune étape sautée
	var ok: bool = c.steps.size() == 23 and built.size() == 6 and res["premiere"] == 0 \
		and res["apres_c1_temoins"] == "c2_eau" and res["sautees_apres_c1"] == 0 and res["apres_derniere"] == -1 and ok_scene
	res["ok"] = ok
	print(JSON.stringify(res, "  "))
	quit(0 if ok else 1)
