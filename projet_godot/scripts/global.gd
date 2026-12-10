extends CanvasLayer
## Chargé partout (autoload « Global ») : petit bandeau FPS toujours visible, retour au menu (Echap / bouton retour Android).

const MENU := "res://menu.tscn"
var label: Label
var _acc := 0.0
var _n := 0
var _min := 999.0
var _t := 0.0

func _ready() -> void:
	layer = 100
	process_mode = Node.PROCESS_MODE_ALWAYS
	label = Label.new()
	label.add_theme_font_size_override("font_size", 16)
	label.add_theme_color_override("font_color", Color(0.75, 1.0, 0.75))
	label.add_theme_color_override("font_outline_color", Color.BLACK)
	label.add_theme_constant_override("outline_size", 5)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(label)
	get_tree().root.size_changed.connect(_place)
	_place()

func _place() -> void:
	label.position = Vector2(12, get_viewport().get_visible_rect().size.y - 26)

func reset_stats() -> void:
	_acc = 0.0
	_n = 0
	_min = 999.0
	_t = 0.0

func _process(dt: float) -> void:
	var f := Engine.get_frames_per_second()
	_t += dt
	if _t > 2.0:   # on ignore les 2 premières secondes (chargement)
		_acc += f
		_n += 1
		_min = minf(_min, f)
	var moy: int = int(_acc / _n) if _n > 0 else int(f)
	label.text = "%d FPS  (moy %d, min %d)   %s   %s" % [f, moy, int(_min) if _n > 0 else int(f), RenderingServer.get_video_adapter_name(), "Echap = menu" if not OS.has_feature("mobile") else ""]

func go_menu() -> void:
	reset_stats()
	get_tree().paused = false
	get_tree().change_scene_to_file(MENU)

func go(scene: String) -> void:
	reset_stats()
	get_tree().change_scene_to_file(scene)

func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed("ui_cancel"):
		_back()

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST:
		_back()

func _back() -> void:
	var cur := get_tree().current_scene
	if cur != null and cur.scene_file_path == MENU:
		get_tree().quit()
	else:
		go_menu()
