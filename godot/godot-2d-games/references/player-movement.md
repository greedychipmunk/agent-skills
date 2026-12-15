# 2D player movement patterns

Setup common to all: `CharacterBody2D` root with `Sprite2D` + `CollisionShape2D` children, custom input actions defined in the project. All code from the official 2D movement docs (verbatim, tabs normalized).

## 8-way movement (top-down)

```gdscript
extends CharacterBody2D

@export var speed = 400

func get_input():
    var input_direction = Input.get_vector("left", "right", "up", "down")
    velocity = input_direction * speed

func _physics_process(delta):
    get_input()
    move_and_slide()
```

`Input.get_vector()` returns a normalized vector — diagonals aren't faster. For top-down games set `motion_mode = MOTION_MODE_FLOATING` so all collisions count as walls.

## Rotation + movement (Asteroids-style)

```gdscript
extends CharacterBody2D

@export var speed = 400
@export var rotation_speed = 1.5

var rotation_direction = 0

func get_input():
    rotation_direction = Input.get_axis("left", "right")
    velocity = transform.x * Input.get_axis("down", "up") * speed

func _physics_process(delta):
    get_input()
    rotation += rotation_direction * rotation_speed * delta
    move_and_slide()
```

`transform.x` is the body's forward vector.

## Rotation + movement (mouse aim)

```gdscript
func get_input():
    look_at(get_global_mouse_position())
    velocity = transform.x * Input.get_axis("down", "up") * speed

func _physics_process(delta):
    get_input()
    move_and_slide()
```

Manual alternative: `rotation = get_global_mouse_position().angle_to_point(position)`.

## Click-and-move

```gdscript
extends CharacterBody2D

@export var speed = 400

var target = position

func _input(event):
    # single taps only, not drags
    if event.is_action_pressed("click"):
        target = get_global_mouse_position()

func _physics_process(delta):
    velocity = position.direction_to(target) * speed
    if position.distance_to(target) > 10:
        move_and_slide()
```

The `distance_to() > 10` guard prevents jitter/oscillation at the target. Same technique works for "follow" characters — set `target` to any object's position.

## Platformer (gravity + jump)

```gdscript
extends CharacterBody2D

var speed = 300.0
var jump_speed = -400.0

func _physics_process(delta):
    velocity += get_gravity() * delta
    if Input.is_action_just_pressed("jump") and is_on_floor():
        velocity.y = jump_speed
    var direction = Input.get_axis("ui_left", "ui_right")
    velocity.x = direction * speed
    move_and_slide()
```

`get_gravity()` reads the project's 2D gravity (default 980 px/s²). `is_on_floor()` gates the jump — without it you can fly.

## move_and_collide vs move_and_slide

```gdscript
# move_and_collide: stops on hit, returns KinematicCollision2D (or null)
var collision = move_and_collide(velocity * delta)
if collision:
    velocity = velocity.slide(collision.get_normal())   # manual slide
    print("hit ", collision.get_collider().name)

# move_and_slide: automatic sliding; inspect afterwards
move_and_slide()
for i in get_slide_collision_count():
    var collision = get_slide_collision(i)
    print("hit ", collision.get_collider().name)
```

- `move_and_slide()` = the 90% case (platformers, top-down). Uses and mutates `velocity` (px/s). Up to 5 direction changes per call by default.
- `move_and_collide(velocity * delta)` = you own the response: bouncing bullets, custom pushes. `velocity.bounce(collision.get_normal())` for ricochets.
- `get_slide_collision_count()` only counts collisions where the body **changed direction**.
- `move_and_collide` against an angled wall "feels like glue" — that's the signal to switch to `move_and_slide`.

## Key CharacterBody2D properties (defaults)

| Property | Default | Meaning |
| -------- | ------- | ------- |
| `motion_mode` | `MOTION_MODE_GROUNDED` | floor/wall/ceiling semantics; `FLOATING` for top-down |
| `up_direction` | `Vector2(0, -1)` | what counts as "floor" |
| `floor_stop_on_slope` | `true` | don't slide down slopes when still |
| `floor_max_angle` | `0.785398` rad (45°) | slope vs wall threshold |
| `wall_min_slide_angle` | `0.261799` rad (15°) | below this, stop instead of slide |
| `velocity` | `Vector2(0, 0)` | px/s; **modified by move_and_slide()** |
