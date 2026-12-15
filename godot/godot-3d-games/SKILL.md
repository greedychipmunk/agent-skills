---
name: godot-3d-games
description: Build 3D games in Godot 4 — 3D coordinates and units, CharacterBody3D movement with jump and squash mechanics, physics layers and masks, 3D collision shapes, lights, StandardMaterial3D, WorldEnvironment, GridMap levels, and 3D cameras. Use when creating any 3D game - third-person, arcade, FPS-style movement on the XZ plane - when wiring CharacterBody3D scripts, or when setting up lights, materials, and environment for a 3D scene.
license: MIT
metadata:
  author: greedychipmunk
  version: "1.0"
---

# 3D game building

> **Scope:** Godot 4.x, sourced from the official "Your First 3D Game" tutorial, 3D introduction/lights/materials/environment docs, and class references (pinned `godot-docs` master, 2026-12). Tutorial code extracted verbatim.

## 3D ground rules (different from 2D)

- **1 unit = 1 meter.** Physics is tuned to metric scale — work in real-world sizes.
- **Y is up. XZ is the ground plane. -Z is forward** (right-handed system).
- 3D **Y is positive upwards** — unlike 2D where Y points down. Jump impulses are positive.
- Nothing renders without a `Camera3D`; nothing is lit without a light or environment (the editor's preview sun/environment is **editor-only** — add real `DirectionalLight3D`/`WorldEnvironment` nodes).

## The standard 3D game architecture

The official tutorial's structure:

```
Main (Node)                          # game logic
├── Ground (StaticBody3D)            # Layer "world", Mask OFF
│   ├── CollisionShape3D (BoxShape3D 60x2x60)
│   └── MeshInstance3D (BoxMesh 60x2x60)
├── DirectionalLight3D               # Shadow → Enabled
├── Player (CharacterBody3D)         # instanced; Mask "enemies"+"world"
│   ├── Pivot (Node3D)
│   │   └── Character (player.glb)   # animate THIS, not the body
│   ├── CollisionShape3D (SphereShape3D)
│   ├── MobDetector (Area3D)         # Mask "enemies", Monitorable OFF
│   │   └── CollisionShape3D (CylinderShape3D)
│   └── AnimationPlayer
├── CameraPivot (Marker3D, -45° X)   # angled view
│   └── Camera3D (Orthogonal, Size 19)
├── SpawnPath (Path3D — closed loop)
│   └── SpawnLocation (PathFollow3D)
├── MobTimer (Timer, Wait 0.5, Autostart)
└── UserInterface (Control, Full Rect)
    ├── ScoreLabel (Label)
    └── Retry (ColorRect + Label)
```

Mob scene: `CharacterBody3D` root (group "mob", Layer "enemies", Mask empty) + `Pivot`/`Character` + `CollisionShape3D` (BoxShape3D) + `VisibleOnScreenNotifier3D` + `AnimationPlayer`.

## Player movement (XZ plane)

```gdscript
extends CharacterBody3D

signal hit

@export var speed = 14                 # m/s
@export var fall_acceleration = 75     # m/s²
@export var jump_impulse = 20          # m/s
@export var bounce_impulse = 16

var target_velocity = Vector3.ZERO

func _physics_process(delta):
    var direction = Vector3.ZERO
    if Input.is_action_pressed("move_right"): direction.x += 1
    if Input.is_action_pressed("move_left"):  direction.x -= 1
    if Input.is_action_pressed("move_back"):  direction.z += 1
    if Input.is_action_pressed("move_forward"): direction.z -= 1

    if direction != Vector3.ZERO:
        direction = direction.normalized()
        $Pivot.basis = Basis.looking_at(direction)   # face movement
    target_velocity.x = direction.x * speed
    target_velocity.z = direction.z * speed
    if not is_on_floor():
        target_velocity.y -= fall_acceleration * delta
    if is_on_floor() and Input.is_action_just_pressed("jump"):
        target_velocity.y = jump_impulse
    velocity = target_velocity
    move_and_slide()
```

**The #1 3D mistake:** setting `velocity` to desired-velocity × delta. `velocity` is meters/second — `move_and_slide()` applies the physics delta internally.

Jump, squash, death detection, and the full final scripts: [references/player-and-physics.md](references/player-and-physics.md).

## Physics layers & masks

Layers = what an object **is**; masks = what it **detects**. Two bodies interact when at least one masks the other's layer. The tutorial's setup:

| Body | Layer | Mask | Effect |
| ---- | ----- | ---- | ------ |
| Player | player (1) | enemies + world | collides with mobs and ground |
| Mob | enemies (2) | *(empty)* | passes through other mobs, no gravity |
| Ground | world (3) | *(empty)* | just blocks movement |
| MobDetector (Area3D) | *(empty)* | enemies | kills player on mob contact |

Name layers in `project.godot` `[layer_names]` (`godot-project-setup`).

## Spawning mobs on a path

```gdscript
func _on_mob_timer_timeout():
    var mob = mob_scene.instantiate()
    var spawn_location = get_node("SpawnPath/SpawnLocation")
    spawn_location.progress_ratio = randf()
    var player_position = $Player.position
    mob.initialize(spawn_location.position, player_position)
    add_child(mob)
    mob.squashed.connect($UserInterface/ScoreLabel._on_mob_squashed.bind())
```

`mob.initialize()` uses `look_at_from_position(start, player, Vector3.UP)`, random ±45° rotation, `velocity = Vector3.FORWARD * speed` rotated by `rotation.y` — set once; `move_and_slide()` every frame.

## Scene visuals — lights, materials, environment

A minimal playable 3D scene needs a `DirectionalLight3D` (shadows on), a `WorldEnvironment` with an `Environment` resource, and a `Camera3D`.

Lighting/material/environment recipes, renderer limits, and GridMap levels: [references/3d-scene-reference.md](references/3d-scene-reference.md).

## Checklist for a playable 3D game

1. `project.godot` — main scene, input actions, `[layer_names]` 3D physics
2. Ground — StaticBody3D + BoxShape3D + MeshInstance3D
3. Player — CharacterBody3D + CollisionShape3D + model under a Pivot + script
4. Mob — CharacterBody3D + VisibleOnScreenNotifier3D + `initialize()` + group
5. Main — light, environment, camera, spawn path, timers, UI
6. Build via MCP/`.tscn` text (`godot-mcp`), scripts per `godot-gdscript`, run/debug loop

## Additional resources

- [references/player-and-physics.md](references/player-and-physics.md) — full player/mob scripts, jump & squash, CharacterBody3D properties, 3D collision shapes
- [references/3d-scene-reference.md](references/3d-scene-reference.md) — lights, materials, environment, GridMap, cameras
- Companion skills: `godot-mcp`, `godot-gdscript`, `godot-project-setup`, `godot-2d-games`
