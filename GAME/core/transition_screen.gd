class_name TransitionScreen
extends CanvasLayer
## Écran de liaison entre deux missions : fond noir, chapitre, lieu et date, phrase de transition,
## étapes pas encore construites. Place réservée pour une cinématique (retour à la base, convoi, hélicoptère).

var _bg: ColorRect
var _title: Label
var _place: Label
var _line: Label
var _skip: Label
var _bar: ProgressBar

func _init() -> void:
	layer = 100
	_bg = ColorRect.new()
	_bg.color = Color(0, 0, 0, 1)
	_bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_bg)
	var box: VBoxContainer = VBoxContainer.new()
	box.set_anchors_preset(Control.PRESET_CENTER)
	box.alignment = BoxContainer.ALIGNMENT_CENTER
	box.custom_minimum_size = Vector2(900, 300)
	box.position = Vector2(-450, -150)
	_bg.add_child(box)
	_title = _label(box, 34, Color(0.95, 0.92, 0.85))
	_place = _label(box, 22, Color(0.85, 0.65, 0.45))
	_line = _label(box, 20, Color(0.8, 0.8, 0.8))
	_skip = _label(box, 15, Color(0.55, 0.55, 0.55))
	_bar = ProgressBar.new()
	_bar.custom_minimum_size = Vector2(400, 6)
	_bar.show_percentage = false
	box.add_child(_bar)
	visible = false

func _label(parent: Node, size: int, col: Color) -> Label:
	var l: Label = Label.new()
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	parent.add_child(l)
	return l

func show_card(title: String, place: String, line: String, skipped: Array) -> void:
	_title.text = title
	_place.text = place
	_line.text = line
	var names: PackedStringArray = PackedStringArray()
	for s in skipped:
		names.append(String(s["titre"]))
	_skip.text = ("Carte pas encore construite, étapes sautées : " + ", ".join(names)) if names.size() > 0 else ""
	_bar.value = 0.0
	_bg.modulate.a = 1.0
	visible = true

func set_progress(v: float) -> void:
	_bar.value = v * 100.0

func hide_card() -> void:
	var tw: Tween = create_tween()
	tw.tween_property(_bg, "modulate:a", 0.0, 0.6)
	tw.tween_callback(func() -> void: visible = false)
