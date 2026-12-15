# 3D player & physics

## Complete player script (official tutorial, final form)

```gdscript
extends CharacterBody3D

signal hit

@export var speed = 14
@export var fall_acceleration = 75
@export var jump_impulse = 20
@export var bounce_impulse = 16

var target_velocity = Vector3.ZERO

func _physics_process(delta):
    var direction = Vector3.ZERO
    if Input.is_action_pressed("move_right"):
        direction.x = direction.x + 1
    if Input.is_action_pressed("move_left"):
        direction.x = direction.x - 1
    if Input.is_action_pressed("move_back"):
        direction.z = direction.z + 1
    if Input.is_action_pressed("move_forward"):
        direction.z = direction.z - 1

    if direction != Vector3.ZERO:
        direction = direction.normalized()
        $Pivot.basis = Basis.looking_at(direction)
        $AnimationPlayer.speed_scale = 4
    else:
        $AnimationPlayer.speed_scale = 1

    target_velocity.x = direction.x * speed
    target_velocity.z = direction.z * speed
    if not is_on_floor():
        target_velocity.y = target_velocity.y - (fall_acceleration * delta)
    if is_on_floor() and Input.is_action_just_pressed("jump"):
        target_velocity.y = jump_impulse

    # squash mobs by landing on them
    for index in range(get_slide_collision_count()):
        var collision = get_slide_collision(index)
        if collision.get_collider() == null:
            continue          # mob freed earlier this frame
        if collision.get_collider().is_in_group("mob"):
            var mob = collision.get_collider()
            if Vector3.UP.dot(collision.get_normal()) > 0.1:
                mob.squash()
                target_velocity.y = bounce_impulse
                break           # don't double-count one kill

    velocity = target_velocity
    move_and_slide()
    # jump arc flourish on the visual pivot (layered over animation)
    $Pivot.rotation.x = PI / 6 * velocity.y / jump_impulse

func die():
    hit.emit()
    queue_free()

func _on_mob_detector_body_entered(body):
    die()
```

Why the pieces exist:

- `Basis.looking_at(direction)` rotates the model to face movement (XZ plane).
- The collision loop runs **after** movement because `move_and_slide()` can hit several bodies in one call.
- `collision.get_collider() == null: continue` — a mob freed by an earlier collision in the same frame leaves a null collider.
- `Vector3.UP.dot(normal) > 0.1` = "landed roughly on top" (dot > 0 = within 90°).
- Animate the model under `Pivot`, never the physics body — animations override node properties every frame and would fight the script.

## Mob script

```gdscript
extends CharacterBody3D

@export var min_speed = 10.0
@export var max_speed = 18.0

signal squashed

func _physics_process(_delta):
    move_and_slide()

func initialize(start_position, player_position):
    look_at_from_position(start_position, player_position, Vector3.UP)
    rotate_y(randf_range(-PI / 4, PI / 4))
    var random_speed = randf_range(min_speed, max_speed)
    velocity = Vector3.FORWARD * random_speed
    velocity = velocity.rotated(Vector3.UP, rotation.y)
    $AnimationPlayer.speed_scale = random_speed / min_speed

func _on_visible_on_screen_notifier_3d_screen_exited():
    queue_free()

func squash():
    squashed.emit()
    queue_free()
```

Velocity is set once in `initialize()` — mobs cruise at constant speed with no gravity (Mask empty, by design).

## Death via Area3D

`MobDetector` (Area3D) on the Player: **Monitorable OFF**, Mask = "enemies", CylinderShape3D raised above the body and wider than it — so jumping lifts the detector over mobs, and the wide radius registers contact before the physics push. Connect `body_entered` → `die()`; Player `hit` → Main stops the MobTimer (also prevents `$Player.position` errors after the player is freed).

## CharacterBody3D properties (defaults)

| Property | Default | Meaning |
| -------- | ------- | ------- |
| `velocity` | `Vector3(0,0,0)` | m/s — consumed and modified by `move_and_slide()` |
| `motion_mode` | `MOTION_MODE_GROUNDED` | platformer semantics; `FLOATING` for space games |
| `up_direction` | `Vector3(0,1,0)` | defines floor/wall/ceiling |
| `floor_max_angle` | `0.7853982` (45°) | slope threshold |
| `floor_snap_length` | `0.1` | stick to slopes (not while jumping) |
| `floor_stop_on_slope` | `true` | no sliding when still |
| `max_slides` | `6` | direction changes per move_and_slide |
| `wall_min_slide_angle` | `0.2617994` (15°) | stop vs slide |
| `safe_margin` | `0.001` | collision recovery margin |

Methods: `is_on_floor()` / `is_on_wall()` / `is_on_ceiling()` (+ `_only` variants), `get_slide_collision(i)` / `get_slide_collision_count()`, `get_floor_normal()`, `get_wall_normal()`, `get_last_slide_collision()`, `get_platform_velocity()`, `apply_floor_snap()`.

## 3D collision shapes

- `CollisionShape3D` as a **direct child** of the physics body, with a `Shape3D` resource assigned.
- Primitives for dynamic bodies: `BoxShape3D`, `SphereShape3D`, `CapsuleShape3D`, `CylinderShape3D` — most reliable, best performance.
- Convex (`ConvexPolygonShape3D`): editor Mesh menu → *Create Single Convex Collision Sibling* (Quickhull, fast) or *Multiple Convex Collision Siblings* (V-HACD, accurate for concave models).
- Concave/trimesh (`ConcavePolygonShape3D`): **StaticBody3D only** — level geometry. No volume: things can be inside it.
- Ground boxes: generous thickness blocks fast-moving objects reliably; collision boxes don't need to match the model — game feel decides.
- Don't transform CollisionShape3D nodes; keep counts low on dynamic bodies.
