extends Control
class_name TouchOverlay
## Commandes tactiles multipoint : joystick (gauche), caméra (glisser à droite), boutons dessinés.

signal pressed(id: String)
signal released(id: String)

var buttons: Array = []   # {id, label, rect, hold, down, touch, color}
var joy_touch := -1
var joy_center := Vector2.ZERO
var joy_pos := Vector2.ZERO
var joy_vec := Vector2.ZERO
var cam_touch := -1
var cam_last := Vector2.ZERO
var cam_delta := Vector2.ZERO
var font: Font
var hud_lines: PackedStringArray = []
var fps_text := ""
var big_text := ""
var stats_text := ""
var show_stats := false
var health := 1.0
var show_health := true
const JOY_R := 90.0

func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	font = ThemeDB.fallback_font

func add_button(id: String, label: String, rect: Rect2, hold := false, color := Color(0, 0, 0, 0.45)) -> void:
	buttons.append({"id": id, "label": label, "rect": rect, "hold": hold, "down": false, "touch": -1, "color": color})

func clear_buttons() -> void:
	buttons.clear()

func set_label(id: String, label: String) -> void:
	for b in buttons:
		if b.id == id:
			b.label = label

func _btn_at(p: Vector2):
	for b in buttons:
		if b.rect.has_point(p):
			return b
	return null

func _input(e: InputEvent) -> void:
	if e is InputEventScreenTouch:
		var p: Vector2 = e.position
		if e.pressed:
			var b = _btn_at(p)
			if b != null:
				b.down = true
				b.touch = e.index
				pressed.emit(b.id)
			elif p.x < size.x * 0.4 and joy_touch == -1:
				joy_touch = e.index
				joy_center = p
				joy_pos = p
				joy_vec = Vector2.ZERO
			elif cam_touch == -1:
				cam_touch = e.index
				cam_last = p
		else:
			for b in buttons:
				if b.touch == e.index:
					b.down = false
					b.touch = -1
					released.emit(b.id)
			if e.index == joy_touch:
				joy_touch = -1
				joy_vec = Vector2.ZERO
			if e.index == cam_touch:
				cam_touch = -1
	elif e is InputEventScreenDrag:
		if e.index == joy_touch:
			joy_pos = e.position
			var v: Vector2 = joy_pos - joy_center
			if v.length() > JOY_R:
				v = v.normalized() * JOY_R
			joy_vec = v / JOY_R
		elif e.index == cam_touch:
			cam_delta += e.position - cam_last
			cam_last = e.position

func take_cam_delta() -> Vector2:
	var d := cam_delta
	cam_delta = Vector2.ZERO
	return d

func _process(_dt: float) -> void:
	size = get_viewport_rect().size
	queue_redraw()

func _text(t: String, pos: Vector2, fs: int, col := Color.WHITE, width := -1.0, align := HORIZONTAL_ALIGNMENT_LEFT) -> void:
	draw_string_outline(font, pos, t, align, width, fs, 4, Color(0, 0, 0, 0.8))
	draw_string(font, pos, t, align, width, fs, col)

func _draw() -> void:
	# Boutons
	for b in buttons:
		var c: Color = b.color
		if b.down:
			c = Color(1, 0.8, 0.2, 0.6)
		draw_rect(b.rect, c, true)
		draw_rect(b.rect, Color(1, 1, 1, 0.5), false, 2.0)
		var fs := 18 if b.rect.size.y < 60 else 24
		_text(b.label, Vector2(b.rect.position.x, b.rect.position.y + b.rect.size.y * 0.5 + fs * 0.35), fs, Color.WHITE, b.rect.size.x, HORIZONTAL_ALIGNMENT_CENTER)
	# Joystick
	if joy_touch != -1:
		draw_circle(joy_center, JOY_R, Color(1, 1, 1, 0.15))
		draw_circle(joy_center + joy_vec * JOY_R, 38, Color(1, 1, 1, 0.45))
	else:
		var c := Vector2(150, size.y - 150)
		draw_arc(c, JOY_R, 0, TAU, 32, Color(1, 1, 1, 0.25), 3.0)
		_text("deplacement", c + Vector2(-60, 6), 16, Color(1, 1, 1, 0.6))
	# Viseur
	var m := size * 0.5
	draw_line(m + Vector2(-14, 0), m + Vector2(-5, 0), Color.WHITE, 2)
	draw_line(m + Vector2(5, 0), m + Vector2(14, 0), Color.WHITE, 2)
	draw_line(m + Vector2(0, -14), m + Vector2(0, -5), Color.WHITE, 2)
	draw_line(m + Vector2(0, 5), m + Vector2(0, 14), Color.WHITE, 2)
	# FPS en haut au centre
	_text(fps_text, Vector2(300, 46), 38, Color(0.4, 1, 0.4), size.x - 300 - 580, HORIZONTAL_ALIGNMENT_CENTER)
	# Infos en haut à gauche
	var y := 30.0
	for l in hud_lines:
		_text(l, Vector2(14, y), 18)
		y += 24
	# Vie
	if show_health:
		draw_rect(Rect2(14, y, 220, 16), Color(0, 0, 0, 0.5))
		draw_rect(Rect2(14, y, 220 * clamp(health, 0.0, 1.0), 16), Color(0.85, 0.15, 0.1) if health < 0.35 else Color(0.2, 0.8, 0.3))
	if big_text != "":
		_text(big_text, Vector2(0, size.y * 0.38), 44, Color(1, 0.85, 0.3), size.x, HORIZONTAL_ALIGNMENT_CENTER)
	if show_stats and stats_text != "":
		var r := Rect2(size.x * 0.5 - 330, 80, 660, 24 * (stats_text.count("\n") + 2))
		draw_rect(r, Color(0, 0, 0, 0.75))
		var yy := r.position.y + 28
		for l in stats_text.split("\n"):
			_text(l, Vector2(r.position.x + 16, yy), 19)
			yy += 24
