extends Control
# Menu : galerie des 41 PNJ (4 versions, toutes les animations) ou scène de fuite sous les tirs.
func _ready() -> void:
	# les modèles « PC normal » (les plus lourds) sont dans un fichier à part, à poser à côté du .exe
	var pck := OS.get_executable_path().get_base_dir().path_join("PNJ_MAKILA_pc_normal.pck")
	if FileAccess.file_exists(pck) and not ResourceLoader.exists("res://models/eve/eve_pc_normal.glb"):
		ProjectSettings.load_resource_pack(pck)
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var fond := ColorRect.new(); fond.color = Color(0.12, 0.13, 0.12); fond.set_anchors_preset(Control.PRESET_FULL_RECT); add_child(fond)
	var v := VBoxContainer.new(); v.set_anchors_preset(Control.PRESET_CENTER); v.add_theme_constant_override("separation", 22)
	v.position = Vector2(-260, -170); v.custom_minimum_size = Vector2(520, 0); add_child(v)
	var t := Label.new(); t.text = "MAKILA — Personnages non joueurs"; t.add_theme_font_size_override("font_size", 34); t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(t)
	for e in [["GALERIE (41 PNJ, 4 versions, animations)", "res://galerie.tscn"], ["SCÈNE DE FUITE SOUS LES TIRS", "res://fuite.tscn"], ["QUITTER", ""]]:
		var b := Button.new(); b.text = e[0]; b.custom_minimum_size = Vector2(520, 70); b.add_theme_font_size_override("font_size", 24)
		var p: String = e[1]
		b.pressed.connect(_aller.bind(p))
		v.add_child(b)
	var args := OS.get_cmdline_user_args()
	if "autotest_galerie" in args: get_tree().change_scene_to_file.call_deferred("res://galerie.tscn")
	elif "autotest_fuite" in args: get_tree().change_scene_to_file.call_deferred("res://fuite.tscn")

func _aller(p: String) -> void:
	if p == "":
		get_tree().quit()
	else:
		get_tree().change_scene_to_file(p)
