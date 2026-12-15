---
name: godot-gdscript
description: Write correct GDScript for Godot 4 — script anatomy, node lifecycle callbacks, signals, node access, @export/@onready, scene instancing, input handling, and the style rules the parser enforces. Use when writing or debugging any .gd script, when a script fails to parse or attach, or when deciding between _process and _physics_process, polling and events, or signals and direct calls.
license: MIT
metadata:
  author: greedychipmunk
  version: "1.0"
---

# GDScript

> **Scope:** targets Godot 4.x GDScript per the official docs (pinned `godot-docs` master, 2026-12). Parse-error rules below were verified live against Godot 4.6.3 stable.

## The shape of every script

```gdscript
@tool                        # optional: run in editor
class_name Player            # optional: global class registration
extends CharacterBody2D      # what this script IS (almost always a node type)

signal hit                   # 05 signals
enum State {IDLE, RUN}       # 06 enums
const MAX_SPEED = 400        # 07 constants
@export var speed = 300      # 09 exports (Inspector-visible)
var score = 0                # 10 regular members
@onready var sprite = $Sprite2D   # 11 @onready (children ready)

func _ready():               # 14 lifecycle callbacks
    pass
func _physics_process(delta):
    pass
func take_damage(amount):    # 16 your methods
    pass
```

Style guide order matters for readability; only `extends` is load-bearing for scene attachment. Full language reference: [references/language.md](references/language.md).

## Lifecycle — which callback for what

| Callback | Runs | Use for |
| -------- | ---- | ------- |
| `_ready()` | once, after children are ready | setup, `get_node` children, connect signals |
| `_process(delta)` | every rendered frame | visuals, timers, non-physics movement |
| `_physics_process(delta)` | fixed 60 Hz | **all physics-body movement** (`move_and_slide()`) |
| `_input(event)` | every input event, first | intercepting/consuming events |
| `_unhandled_input(event)` | events UI didn't consume | gameplay input |
| `_enter_tree()` / `_exit_tree()` | on tree entry/exit | rare setup/teardown |

`_ready` runs **bottom-up** (children first); everything else runs top-down. `delta` is seconds since the last call — always multiply speeds by it.

## Node access

```gdscript
@onready var sprite := $Sprite2D            # $ = get_node("Sprite2D")
@onready var anim := $ShieldBar/AnimationPlayer
var hud := get_node("../HUD")               # relative paths
var safe := get_node_or_null("Maybe")       # null instead of error
%ScoreLabel.text = "0"                      # scene-unique name (own scene only)
```

## Signals — declare, emit, connect

```gdscript
signal health_changed(old_value, new_value)   # declare (past-tense names)

func take_damage(amount):
    var old := health
    health -= amount
    health_changed.emit(old, health)          # emit

# connect in _ready of the LISTENING node:
func _ready():
    player.health_changed.connect(_on_player_health_changed)
    # bind() appends extra args:
    player.health_changed.connect(log_entry.bind(player.name))

func _on_player_health_changed(old_value, new_value):   # _on_<node>_<signal>
    update_bar(new_value)
```

Name callbacks `_on_node_name_signal_name`. Prefer code connections over `.tscn` `[connection]` sections when authoring by hand.

## Exports & @onready

```gdscript
@export var speed = 300                 # shows in Inspector, editable per-instance
@export_range(0, 20, 0.5) var volume: float
@export var mob_scene: PackedScene      # drag a scene into the Inspector
@onready var label := $Label            # defers init until _ready
```

**Never combine `@onready` with `@export`** — `@onready` overwrites the exported value (engine error `ONREADY_WITH_EXPORT` by default).

## Instancing scenes at runtime

```gdscript
var mob_scene := preload("res://scenes/mob.tscn")   # or @export + Inspector

func spawn():
    var mob := mob_scene.instantiate()
    mob.position = spawn_point.position
    add_child(mob)                     # not in tree until added
```

`queue_free()` deletes at end of frame (safe); `free()` is immediate (careful).

## Input

```gdscript
Input.is_action_pressed("move_left")     # held (polling, per-frame)
Input.is_action_just_pressed("jump")     # pressed this frame
Input.get_axis("move_left", "move_right")        # -1..1
Input.get_vector("left", "right", "up", "down")  # normalized Vector2
```

Actions must exist first — define them in `project.godot` `[input]` (see the `godot-project-setup` skill). Note: `Input.is_action_released()` **does not exist** on the singleton in Godot 4 — use `is_action_just_released()`.

## Style rules the parser cares about

- **Tabs for indentation** (editor default; mixing tabs and spaces is a parse error)
- `elif`, not `else if` (verified: *"Expected ':' after 'else'"*)
- `null` / `true` / `false`, not `None` / `True` / `False` (verified parse errors)
- `func`, not `def` or `function`
- `and` / `or` / `not` (though `&&` / `||` are also accepted)
- snake_case functions/vars/signals, PascalCase classes/nodes, CONSTANT_CASE constants
- Signals named in past tense: `door_opened`, `health_depleted`

## Check scripts offline

Two layers:

```sh
# 1. fast static checks (no Godot needed):
python scripts/check_gdscript.py scripts/player.gd
python scripts/check_gdscript.py --dir scripts/

# 2. real parse check with the engine (best):
godot --headless --path . --check-only --script res://scripts/player.gd
```

The static checker catches the common agent mistakes (mixed indentation, `else if`, Python/JS keywords, `@onready`+`@export`, unbalanced brackets) before a run. Tests: [tests/test_check_gdscript.py](tests/test_check_gdscript.py).

## Debugging with MCP runs

`print()` lands in `get_debug_output`'s `output`; `push_error()` lands in `errors` **with file:line backtraces** — use `push_error` for failures you need to see reliably. See the `godot-mcp` skill for the run loop.

## Additional resources

- [references/language.md](references/language.md) — variables, typing, functions, enums, arrays/dictionaries, string formatting, match, await
- [references/engine-api.md](references/engine-api.md) — scene tree, autoloads, groups, scene switching, get_tree() cookbook
- Companion skills: `godot-mcp`, `godot-project-setup`, `godot-2d-games`, `godot-3d-games`
