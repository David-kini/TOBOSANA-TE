extends CharacterBody3D
class_name Player

signal died
var main: Node
var vis: SoldierVisual
var cam_pivot: Node3D
var spring: SpringArm3D
var cam: Camera3D
var shape: CollisionShape3D
var yaw := 0.0
var pitch := -0.22
var stance := "stand"   # stand / crouch / prone
var firing := false
var fire_cd := 0.0
var health := 100.0
var since_hit := 10.0
var dead := false
var test_anim := ""     # animation forcée par un bouton de test
var test_t := 0.0
var shots := 0
var hits := 0

const SPEED := {"stand": 1.6, "crouch": 1.2, "prone": 0.6}
# vitesse naturelle de chaque animation (m/s), pour caler les pieds
const ANIM_SPEED := {"walk": 1.31, "crouch": 1.42, "crawl": 0.62, "stealth": 0.95, "crouch_walk": 0.575}

func setup(m: Node, scene: PackedScene) -> void:
	main = m
	collision_layer = 2
	collision_mask = 1 | 4
	shape = CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.3
	cap.height = 1.8
	shape.shape = cap
	shape.position.y = 0.9
	add_child(shape)
	vis = SoldierVisual.new()
	add_child(vis)
	vis.setup(scene)
	cam_pivot = Node3D.new()
	cam_pivot.top_level = true
	add_child(cam_pivot)
	spring = SpringArm3D.new()
	spring.spring_length = 3.0
	spring.collision_mask = 1
	spring.margin = 0.2
	var sph := SphereShape3D.new()
	sph.radius = 0.2
	spring.shape = sph
	spring.position = Vector3(0.55, 0.15, 0)
	cam_pivot.add_child(spring)
	cam = Camera3D.new()
	cam.fov = 70
	cam.far = 120
	spring.add_child(cam)
	cam.current = true

func cycle_weapon() -> void:
	var order: Array = SoldierVisual.WEAPONS.keys()
	var cur: String = vis._pending_weapon if vis._pending_weapon != "" else vis.weapon_id
	var nxt: String = order[(order.find(cur) + 1) % order.size()]
	if stance == "prone" or dead:
		vis.set_weapon(nxt)
	else:
		test_anim = ""
		vis.request_weapon(nxt, stance == "crouch")

func next_weapon_label() -> String:
	return vis._pending_weapon if vis._pending_weapon != "" else vis.weapon_id

func change_model(scene: PackedScene) -> void:
	var cur := vis.current
	var wid := vis.weapon_id
	vis.queue_free()
	vis = SoldierVisual.new()
	add_child(vis)
	vis.setup(scene)
	vis.set_weapon(wid)
	vis.rotation.y = 0
	if cur != "":
		vis.play(cur)

func set_stance(s: String) -> void:
	if stance == s:
		s = "stand"
	stance = s
	var cap: CapsuleShape3D = shape.shape
	var h: float = {"stand": 1.8, "crouch": 1.15, "prone": 0.6}[s]
	cap.height = max(h, cap.radius * 2.0 + 0.01)
	shape.position.y = h * 0.5

func aim_point() -> Vector3:
	# point visé par les ennemis : poitrine, plus bas si accroupi/couché
	var h: float = {"stand": 1.35, "crouch": 0.85, "prone": 0.35}[stance]
	return global_position + Vector3(0, h, 0)

func play_test(key: String) -> void:
	test_anim = key
	test_t = 0.0
	vis.restart(key)

func take_damage(dmg: float) -> void:
	if dead:
		return
	health -= dmg
	since_hit = 0.0
	if health <= 0:
		health = 0
		dead = true
		vis.restart("death")
		died.emit()
	elif test_anim == "" and stance == "stand" and not firing and randf() < 0.35:
		play_test("hit")

func respawn(pos: Vector3) -> void:
	global_position = pos
	health = 100
	dead = false
	test_anim = ""
	stance = "crouch"
	set_stance("stand")
	vis.restart("idle")

func _unhandled_key_input(e: InputEvent) -> void:
	var k := e as InputEventKey
	if k == null or k.echo:
		return
	if k.physical_keycode == KEY_SPACE:
		firing = k.pressed
	elif k.pressed and k.physical_keycode == KEY_C:
		set_stance("crouch")
	elif k.pressed and k.physical_keycode == KEY_X:
		set_stance("prone")
	elif k.pressed and k.physical_keycode == KEY_R:
		cycle_weapon()
		main._update_labels()

func _physics_process(dt: float) -> void:
	var cd: Vector2 = main.overlay.take_cam_delta()
	if Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT):
		pass
	yaw -= cd.x * 0.006
	pitch = clamp(pitch - cd.y * 0.004, -1.0, 0.6)
	var eye: float = {"stand": 1.55, "crouch": 1.05, "prone": 0.55}[stance]
	cam_pivot.global_position = cam_pivot.global_position.lerp(global_position + Vector3(0, eye, 0), min(1.0, dt * 12.0))
	cam_pivot.rotation = Vector3(pitch, yaw, 0)

	if not is_on_floor():
		velocity.y -= 9.8 * dt
	else:
		velocity.y = 0
	since_hit += dt
	if since_hit > 4.0 and not dead:
		health = min(100.0, health + 10.0 * dt)

	if dead:
		velocity.x = 0
		velocity.z = 0
		move_and_slide()
		return

	var iv: Vector2 = main.overlay.joy_vec
	var kv := Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
	# clavier PC : ZQSD / WASD en plus des flèches
	var kk := Vector2(float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A)), float(Input.is_physical_key_pressed(KEY_S)) - float(Input.is_physical_key_pressed(KEY_W)))
	if kk.length() > 0.1:
		kv = kk.normalized()
	if kv.length() > 0.1:
		iv = kv
	var dir := Vector3(iv.x, 0, iv.y).rotated(Vector3.UP, yaw)
	var spd: float = SPEED[stance] * clamp(iv.length(), 0.0, 1.0)
	velocity.x = dir.x * SPEED[stance]
	velocity.z = dir.z * SPEED[stance]
	if iv.length() < 0.1:
		velocity.x = 0
		velocity.z = 0
	move_and_slide()

	# orientation du corps : vers la visée si tir, sinon vers la marche
	var target_yaw := vis.rotation.y
	if firing or test_anim == "shoot":
		target_yaw = yaw
	elif iv.length() > 0.1:
		target_yaw = atan2(-dir.x, -dir.z)
	vis.rotation.y = lerp_angle(vis.rotation.y, target_yaw, min(1.0, dt * 10.0))

	fire_cd -= dt
	if firing and fire_cd <= 0.0:
		fire_cd = 0.15
		_shoot()

	# animations
	if test_anim != "":
		test_t += dt
		var moving := iv.length() > 0.2
		if moving and test_t > 0.3:
			test_anim = ""
		elif not (test_anim in SoldierVisual.LOOPING) and vis.is_finished() and test_t > 0.5:
			test_anim = ""
		elif test_anim in SoldierVisual.LOOPING and test_t > 6.0:
			test_anim = ""
		if test_anim != "":
			return
	var moving2 := iv.length() > 0.1
	if vis.is_swapping():
		return
	var machete := vis.weapon_id == "machette"
	var hand := vis.has_hand_anims   # modèle complet : animations où l'arme est vraiment tenue
	match stance:
		"stand":
			if moving2:
				vis.play("walk", 0.2, spd / ANIM_SPEED["walk"])
			elif machete and hand:
				vis.play("stand_machete", 0.25)
			elif firing:
				vis.play("stand_fire" if hand else "shoot", 0.1)
			else:
				vis.play("stand_ready" if hand else "idle", 0.25)
		"crouch":
			if hand and moving2:
				vis.play("crouch_walk", 0.2, spd / ANIM_SPEED["crouch_walk"])
			elif hand and machete:
				vis.play("crouch_machete", 0.25)
			elif hand and firing:
				vis.play("crouch_fire", 0.1)
			elif hand:
				vis.play("crouch_ready", 0.25)
			else:
				vis.play("crouch", 0.2, (spd / ANIM_SPEED["crouch"]) if moving2 else 0.0)
		"prone":
			vis.play("crawl", 0.3, (spd / ANIM_SPEED["crawl"]) if moving2 else 0.0)

func _shoot() -> void:
	shots += 1
	if vis.weapon_id == "machette":
		_slash()
		return
	var from := cam.global_position
	var to := from + (-cam.global_transform.basis.z) * 80.0
	var q := PhysicsRayQueryParameters3D.create(from, to, 1 | 4)
	q.exclude = [get_rid()]
	var r := get_world_3d().direct_space_state.intersect_ray(q)
	var hit_pos := to
	if r:
		hit_pos = r.position
		if r.collider.has_method("take_damage"):
			r.collider.take_damage(25.0, self)
			hits += 1
	main.spawn_tracer(vis.muzzle.global_position, hit_pos, Color(1, 0.9, 0.4))

## Machette : coup au corps à corps (2,2 m devant le héros), pas de balle.
func _slash() -> void:
	fire_cd = 0.6
	var fwd := -vis.global_transform.basis.z
	for e in main.enemies:
		if e.dead:
			continue
		var d: Vector3 = e.global_position - global_position
		d.y = 0
		if d.length() < 2.2 and fwd.angle_to(d.normalized()) < 0.8:
			e.take_damage(50.0, self)
			hits += 1
			return
