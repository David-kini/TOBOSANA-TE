extends CharacterBody3D
class_name Enemy
## Ennemi IA : va à couvert, se relève pour tirer à distance, se recache.

var main: Node
var vis: SoldierVisual
var agent: NavigationAgent3D
var health := 100.0
var dead := false
var state := "seek"     # seek / cover / peek / exposed / dead
var timer := 0.0
var shot_cd := 0.0
var burst := 0
var cover: Vector3
var has_cover := false
var dead_t := 0.0
var hurt_t := 0.0
const MOVE_SPEED := 1.6

func setup(m: Node, scene: PackedScene) -> void:
	main = m
	collision_layer = 4
	collision_mask = 1 | 2 | 4
	var cs := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.3
	cap.height = 1.8
	cs.shape = cap
	cs.position.y = 0.9
	add_child(cs)
	vis = SoldierVisual.new()
	add_child(vis)
	vis.setup(scene, true)
	agent = NavigationAgent3D.new()
	agent.path_desired_distance = 0.9
	agent.target_desired_distance = 0.9
	agent.path_max_distance = 3.0
	agent.radius = 0.35
	add_child(agent)
	timer = randf_range(0.2, 0.8)
	state = "think"

func take_damage(dmg: float, _from) -> void:
	if dead:
		return
	health -= dmg
	hurt_t = 0.0
	if health <= 0:
		dead = true
		state = "dead"
		collision_layer = 0
		collision_mask = 1
		vis.restart("run_death" if velocity.length() > 0.5 else "death")
		main.on_enemy_killed(self)
		return
	if state == "peek" or state == "exposed":
		vis.restart("hit")
		timer = 0.5
		state = "flinch"
	elif state == "cover" and randf() < 0.5:
		timer = 0.0  # se déplace vers une autre couverture

func _face(p: Vector3, dt: float) -> void:
	var d := p - global_position
	var y := atan2(-d.x, -d.z)
	vis.rotation.y = lerp_angle(vis.rotation.y, y, min(1.0, dt * 8.0))

func _has_los() -> bool:
	var from := global_position + Vector3(0, 1.45, 0)
	var q := PhysicsRayQueryParameters3D.create(from, main.player.aim_point(), 1 | 2)
	q.exclude = [get_rid()]
	var r := get_world_3d().direct_space_state.intersect_ray(q)
	return r and r.collider == main.player

func _physics_process(dt: float) -> void:
	if not is_on_floor():
		velocity.y -= 9.8 * dt
	else:
		velocity.y = 0
	if dead:
		dead_t += dt
		velocity.x = 0
		velocity.z = 0
		move_and_slide()
		if dead_t > 10.0:
			main.remove_enemy(self)
		return
	var player: Player = main.player
	timer -= dt
	shot_cd -= dt
	match state:
		"think":
			velocity.x = 0
			velocity.z = 0
			if timer <= 0:
				var c = main.find_cover(self)
				if c != null:
					cover = c
					has_cover = true
					agent.target_position = cover
					state = "seek"
				else:
					state = "exposed"
					timer = randf_range(2.0, 3.5)
		"seek":
			if agent.is_navigation_finished() or global_position.distance_to(cover) < 0.5:
				state = "cover"
				timer = randf_range(1.0, 2.5)
			else:
				var nxt := agent.get_next_path_position()
				var d := nxt - global_position
				d.y = 0
				if d.length() > 0.01:
					d = d.normalized()
				velocity.x = d.x * MOVE_SPEED
				velocity.z = d.z * MOVE_SPEED
				_face(global_position + d, dt)
				vis.play("walk", 0.2, MOVE_SPEED / 1.31)
				timer = min(timer, 8.0)
		"cover":
			velocity.x = 0
			velocity.z = 0
			vis.play("crouch", 0.25, 0.0)
			_face(player.global_position, dt)
			if timer <= 0:
				if randf() < 0.25:
					state = "think"
					timer = 0.1
				else:
					state = "peek"
					timer = randf_range(1.5, 2.8)
					burst = randi_range(3, 6)
		"peek", "exposed":
			velocity.x = 0
			velocity.z = 0
			_face(player.global_position, dt)
			vis.play("shoot", 0.2)
			if shot_cd <= 0 and burst > 0 and not player.dead:
				shot_cd = 0.28
				burst -= 1
				_shoot_at(player)
			if timer <= 0:
				if state == "peek":
					state = "cover"
					timer = randf_range(1.2, 2.8)
				else:
					state = "think"
					timer = 0.2
				burst = randi_range(3, 6)
		"flinch":
			velocity.x = 0
			velocity.z = 0
			if timer <= 0:
				state = "cover" if has_cover else "think"
				timer = randf_range(0.8, 1.6)
	move_and_slide()

func _shoot_at(player: Player) -> void:
	var from := vis.muzzle.global_position
	var target := player.aim_point()
	var los := _has_los()
	var dist := global_position.distance_to(player.global_position)
	var chance: float = {"stand": 0.28, "crouch": 0.18, "prone": 0.1}[player.stance]
	chance *= clamp(1.4 - dist / 25.0, 0.4, 1.2)
	if los and randf() < chance:
		player.take_damage(6.0)
		main.spawn_tracer(from, target, Color(1, 0.4, 0.3))
	else:
		var miss := target + Vector3(randf_range(-1.2, 1.2), randf_range(-0.4, 1.2), randf_range(-1.2, 1.2))
		var q := PhysicsRayQueryParameters3D.create(from, from + (miss - from).normalized() * 60.0, 1)
		var r := get_world_3d().direct_space_state.intersect_ray(q)
		main.spawn_tracer(from, r.position if r else miss, Color(1, 0.4, 0.3))
