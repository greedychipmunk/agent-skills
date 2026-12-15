---
name: godot-2d-games
description: Build 2D games in Godot 4 — player movement patterns (8-way, rotation, mouse, platformer), enemies and spawners, HUD and UI layers, tilemaps, cameras, collision shapes, and the full game loop (score, game over, restart). Use when creating any 2D game - platformers, top-down, arcade, or puzzle - when wiring CharacterBody2D movement, or when structuring scenes for a complete playable game.
license: MIT
metadata:
  author: greedychipmunk
  version: "1.0"
---

# 2D game building

> **Scope:** Godot 4.x, sourced from the official "Your First 2D Game" tutorial, 2D movement/physics/collision docs, and class references (pinned `godot-docs` master, 2026-12). Code samples follow the official style (tabs); tutorial code was extracted verbatim.

## The standard 2D game architecture

The official tutorial's structure scales to most 2D games:

```
Main (Node)                      # game logic container — NOT Node2D
├── Background (ColorRect)       # first child = drawn behind everything
├── Player (CharacterBody2D)     # instanced from player.tscn
├── MobTimer (Timer)             # spawn cadence (Wait Time 0.5)
├── ScoreTimer (Timer)           # score tick (Wait Time 1)
├── StartPosition (Marker2D)     # spawn point
├── MobPath (Path2D)             # closed curve around the play area
│   └── MobSpawnLocation (PathFollow2D)
├── HUD (CanvasLayer)            # instanced — screen-space UI
├── Music (AudioStreamPlayer)
└── DeathSound (AudioStreamPlayer)
```

Player and Mob are **separate scenes** instanced into Main. The HUD is a `CanvasLayer` so it never moves with the camera.

## Player movement — pick a pattern

All movement runs in `_physics_process`, never `_process`:

```gdscript
# 8-way / top-down (normalized diagonals for free)
func _physics_process(delta):
    var dir := Input.get_vector("left", "right", "up", "down")
    velocity = dir * speed
    move_and_slide()
```

```gdscript
# platformer (gravity + jump)
func _physics_process(delta):
    velocity += get_gravity() * delta
    if Input.is_action_just_pressed("jump") and is_on_floor():
        velocity.y = jump_speed
    velocity.x = Input.get_axis("ui_left", "ui_right") * speed
    move_and_slide()
```

Rotation-based (Asteroids), mouse-look, and click-to-move patterns: [references/player-movement.md](references/player-movement.md).

**Rules that bite:**

- `move_and_slide()` **mutates `velocity`** (resets vertical speed on floor contact, up to 5 internal iterations)
- Never set `position` directly on a physics body
- `is_on_floor()` needs `motion_mode = MOTION_MODE_GROUNDED` (default) — set `MOTION_MODE_FLOATING` for top-down
- 2D **Y points down**; jump impulses are negative
- Angles are **radians** — `PI`, `TAU`, `deg_to_rad()`

## Enemies & spawning

```gdscript
extends Node

@export var mob_scene: PackedScene        # drag mob.tscn in the Inspector

func _on_mob_timer_timeout():
    var mob := mob_scene.instantiate()
    var spawn := $MobPath/MobSpawnLocation
    spawn.progress_ratio = randf()        # random point along the curve
    mob.position = spawn.position
    var direction := spawn.rotation + PI / 2   # perpendicular to path
    direction += randf_range(-PI / 4, PI / 4)  # ±45° randomness
    mob.rotation = direction
    var velocity := Vector2(randf_range(150.0, 250.0), 0.0)
    mob.linear_velocity = velocity.rotated(direction)
    add_child(mob)
```

Mob cleanup: connect `VisibleOnScreenNotifier2D.screen_exited` → `queue_free()`. Put mobs in a `mobs` group; on new game: `get_tree().call_group("mobs", "queue_free")`.

**Draw the Path2D clockwise** — counter-clockwise makes mobs spawn facing outward.

## HUD & game loop

HUD scene root = `CanvasLayer` with `ScoreLabel`, `Message`, `StartButton`, `MessageTimer`. The HUD declares its own signal:

```gdscript
extends CanvasLayer

signal start_game

func show_game_over():
    show_message("Game Over")
    await $MessageTimer.timeout
    $Message.text = "Dodge the Creeps!"
    $Message.show()
    await get_tree().create_timer(1.0).timeout
    $StartButton.show()

func update_score(score):
    $ScoreLabel.text = str(score)
```

Main wires: `HUD.start_game` → `new_game()`, Player `hit` → `game_over()`, Timer `timeout`s → score/spawn. Restart: `get_tree().reload_current_scene()` on `ui_accept`.

Full recipes — collision shapes, tilemaps, camera smoothing, parallax layers: [references/game-recipes.md](references/game-recipes.md).

## Checklist for a playable 2D game

1. `project.godot` — `run/main_scene`, `[input]` actions, stretch `canvas_items`/`keep` (`godot-project-setup`)
2. Player scene — `CharacterBody2D` + `Sprite2D`/`AnimatedSprite2D` + `CollisionShape2D` + script
3. Enemy scene — body + sprite + `CollisionShape2D` + `VisibleOnScreenNotifier2D`
4. Main scene — spawner path, timers, HUD instance, audio
5. Build scenes via MCP or `.tscn` text (`godot-mcp`), scripts per `godot-gdscript`
6. `run_project` + `get_debug_output` loop; `push_error()` for traceable failures

## Additional resources

- [references/player-movement.md](references/player-movement.md) — all five movement patterns, CharacterBody2D properties
- [references/game-recipes.md](references/game-recipes.md) — collision, tilemaps, camera, canvas layers, audio gotchas
- Companion skills: `godot-mcp`, `godot-gdscript`, `godot-project-setup`, `godot-3d-games`
