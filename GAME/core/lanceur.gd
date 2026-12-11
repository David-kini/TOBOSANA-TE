extends Control
## Écran de lancement : choix du profil graphique et de la carte, puis lancement. Sert aussi à l'exécutable Windows de test.
## Le choix est mémorisé dans Engine meta "profil_choisi" / "heure_choisie" (lu par forest_walk.gd).

const PROFILS: Array[Array] = [
	["PC_FORET_LEGERE", "PC forêt LÉGÈRE : le plus léger sur PC (conseillé Intel HD 4600), arbres stylisés"],
	["PC_FORET_MOYENNE", "PC forêt MOYENNE : vrais arbres allégés + imposteurs, ~0,8 M triangles"],
	["PC_LIGHT", "PC_LIGHT : forêt complète d'origine (très lourde en forêt dense)"],
	["PC_ULTRA", "PC_ULTRA : qualité maximale (carte graphique dédiée requise)"],
	["ANDROID_FORET_LEGERE", "Android forêt légère (test sur PC)"],
	["ANDROID_ULTRA_LIGHT_FORET_LEGERE", "Android ultra léger forêt légère (test sur PC)"],
	["ANDROID", "Android d'origine"],
	["ANDROID_ULTRA_LIGHT", "Android ultra léger d'origine"],
]
const CARTES: Array[Array] = [
	["Kivunda + Rutshuru (zone 1)", "res://SCENES/kivunda_walk.tscn"],
	["Forêts de Walikale / Buleusa (zone 2)", "res://SCENES/mabila_walk.tscn"],
	["Camps à l'ouest de Goma (zone 3)", "res://SCENES/camps_goma_walk.tscn"],
	["Goma (zone 4)", "res://SCENES/goma_walk.tscn"],
	["Hauteurs de Pinga (zone 5)", "res://SCENES/pinga_walk.tscn"],
	["Rive du lac, Minova (zone 6)", "res://SCENES/sud_kivu_walk.tscn"],
	["Forêt d'essai (F2 change de biome)", "res://SCENES/forest_walk.tscn"],
]
const HEURES: Array[Array] = [["Jour (10 h 30)", 10.5], ["Fin de journée (17 h)", 17.0], ["Nuit (22 h)", 22.0]]

var _profil: OptionButton
var _heure: OptionButton
var _desc: Label

func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var bg: ColorRect = ColorRect.new()
	bg.color = Color(0.08, 0.10, 0.09)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	var scroll: ScrollContainer = ScrollContainer.new()
	scroll.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(scroll)
	var box: VBoxContainer = VBoxContainer.new()
	box.custom_minimum_size = Vector2(720, 0)
	box.add_theme_constant_override("separation", 8)
	var center: CenterContainer = CenterContainer.new()
	center.custom_minimum_size = Vector2(1000, 0)
	center.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	center.add_child(box)
	scroll.add_child(center)
	scroll.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var t: Label = Label.new()
	t.text = "L'EST N'OUBLIE PAS : version de test"
	t.add_theme_font_size_override("font_size", 28)
	box.add_child(t)
	var gpu: Label = Label.new()
	gpu.text = "Carte graphique : %s  |  rendu : %s" % [RenderingServer.get_video_adapter_name(), String(ProjectSettings.get_setting("rendering/renderer/rendering_method"))]
	box.add_child(gpu)
	box.add_child(_titre("1. Profil graphique"))
	_profil = OptionButton.new()
	for p in PROFILS:
		_profil.add_item(String(p[0]))
	_profil.item_selected.connect(_maj_desc)
	box.add_child(_profil)
	_desc = Label.new()
	_desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(_desc)
	box.add_child(_titre("2. Heure"))
	_heure = OptionButton.new()
	for h in HEURES:
		_heure.add_item(String(h[0]))
	box.add_child(_heure)
	box.add_child(_titre("3. Carte"))
	for c in CARTES:
		var b: Button = Button.new()
		b.text = String(c[0])
		b.custom_minimum_size = Vector2(0, 40)
		b.pressed.connect(_lancer.bind(String(c[1])))
		box.add_child(b)
	var aide: Label = Label.new()
	aide.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	aide.text = "\nDans le jeu : ZQSD/WASD marcher, Maj courir, Espace sauter, C accroupi, F3 / Maj+F3 heure, F4 cycle jour-nuit, F10 retour à cet écran, Échap libère la souris. Le compteur d'images par seconde est affiché en haut à gauche."
	box.add_child(aide)
	_maj_desc(0)

func _titre(s: String) -> Label:
	var l: Label = Label.new()
	l.text = "\n" + s
	l.add_theme_font_size_override("font_size", 20)
	return l

func _maj_desc(i: int) -> void:
	_desc.text = String(PROFILS[i][1])

func _lancer(scene: String) -> void:
	Engine.set_meta("profil_choisi", String(PROFILS[_profil.selected][0]))
	Engine.set_meta("heure_choisie", float(HEURES[_heure.selected][1]))
	get_tree().change_scene_to_file(scene)
