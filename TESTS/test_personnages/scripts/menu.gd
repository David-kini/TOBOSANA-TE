extends Control
## Menu de l'appli de test : choix du personnage.

func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var bg := ColorRect.new()
	bg.color = Color(0.09, 0.11, 0.09)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	var vb := VBoxContainer.new()
	vb.set_anchors_preset(Control.PRESET_CENTER)
	vb.grow_horizontal = Control.GROW_DIRECTION_BOTH
	vb.grow_vertical = Control.GROW_DIRECTION_BOTH
	vb.add_theme_constant_override("separation", 18)
	add_child(vb)
	var t := Label.new()
	t.text = "MAKILA - Test des personnages"
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	t.add_theme_font_size_override("font_size", 44)
	t.add_theme_color_override("font_color", Color(1, 0.85, 0.35))
	vb.add_child(t)
	var st := Label.new()
	st.text = "Choisis le personnage a tester"
	st.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	st.add_theme_font_size_override("font_size", 24)
	vb.add_child(st)
	_choice(vb, "HEROS", "Heros Hyper3D - 10 animations - 4 armes\nEnnemis IA a couvert, stats FPS par animation", "res://heros.tscn")
	_choice(vb, "SOLDAT", "Soldat du jeu - 25 animations - 4 armes\nEnnemis, saut d'obstacle, couvert, reptation", "res://soldat.tscn")
	_choice(vb, "DEMO REACTIONS", "12 soldats au repos : TIRE et ils se baissent,\ncourent vers un abri et se cachent (animations PNJ)", "res://soldat_demo.tscn")
	var q := Button.new()
	q.text = "Quitter"
	q.custom_minimum_size = Vector2(0, 56)
	q.add_theme_font_size_override("font_size", 22)
	q.pressed.connect(func(): get_tree().quit())
	vb.add_child(q)
	var info := Label.new()
	info.text = "Version 0.11  -  Godot %s  -  %s" % [Engine.get_version_info()["string"], OS.get_name()]
	info.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	info.add_theme_font_size_override("font_size", 16)
	info.modulate = Color(1, 1, 1, 0.6)
	vb.add_child(info)
	if ("autotest" in OS.get_cmdline_user_args() or "autotest_arme" in OS.get_cmdline_user_args() or "autotest_soldat_arme" in OS.get_cmdline_user_args()) and not Engine.has_meta("autotest"):
		Engine.set_meta("autotest", true)
		var args := OS.get_cmdline_user_args()
		var script := "res://outils/autotest_arme.gd" if "autotest_arme" in args else ("res://outils/autotest_soldat_arme.gd" if "autotest_soldat_arme" in args else "res://outils/autotest_menu.gd")
		var a = load(script).new()
		add_child(a)

func _choice(parent: Control, title: String, desc: String, scene: String) -> void:
	var b := Button.new()
	b.text = title + "\n" + desc
	b.custom_minimum_size = Vector2(640, 112)
	b.add_theme_font_size_override("font_size", 24)
	for st in ["normal", "hover", "pressed", "focus"]:
		var sb := StyleBoxFlat.new()
		sb.bg_color = {"normal": Color(0.2, 0.27, 0.16), "hover": Color(0.28, 0.37, 0.2), "pressed": Color(0.55, 0.42, 0.12), "focus": Color(0.2, 0.27, 0.16)}[st]
		sb.border_color = Color(1, 0.85, 0.35, 0.8)
		sb.set_border_width_all(2)
		sb.set_corner_radius_all(10)
		b.add_theme_stylebox_override(st, sb)
	b.pressed.connect(func(): Global.go(scene))
	parent.add_child(b)
