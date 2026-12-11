extends Soldat
class_name EnemySoldat
## Ennemi de test : se tourne vers le joueur, le met en joue et tire de temps en temps. Touché 3 fois, il meurt.

var target: Soldat
var main: Node
var hp: int = 3
var dead: bool = false
var _next_shot: float = 2.0
var _label: Label3D

func _ready() -> void:
	super._ready()
	_label = Label3D.new()
	_label.text = "ENNEMI"
	_label.font_size = 48
	_label.modulate = Color(1, 0.25, 0.2)
	_label.outline_size = 10
	_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_label.no_depth_test = true
	_label.position = Vector3(0, 2.1, 0)
	add_child(_label)
	_next_shot = randf_range(1.5, 3.5)
	animator.go("CinematicAim")

func _physics_process(delta: float) -> void:
	super._physics_process(delta)
	if dead or target == null:
		return
	var st: String = animator.current()
	if st == "Move":
		animator.go("CinematicAim")
	if st == "CinematicAim" or st == "CinematicFire":
		var d: Vector3 = target.global_position - global_position
		var want: float = atan2(-d.x, -d.z)
		rotation.y = lerp_angle(rotation.y, want, clampf(delta * 5.0, 0.0, 1.0))
		_next_shot -= delta
		if _next_shot <= 0.0 and st == "CinematicAim":
			animator.fire()
			_next_shot = randf_range(1.5, 3.5)
			if main != null and main.has_method("enemy_fired"):
				main.enemy_fired(self)

func hit() -> void:
	if dead:
		return
	hp -= 1
	if hp <= 0:
		dead = true
		_label.text = "MORT"
		animator.go("Death")
	else:
		animator.go("HitReaction")
