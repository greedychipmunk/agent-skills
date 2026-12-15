# Engine API patterns

## Scene tree

- Root → autoloads (in `[autoload]` order) → current scene. `get_tree().current_scene` is the main scene's root; the **last child of root** is always the current scene.
- `_ready()` fires children-first; `_exit_tree()` children-first; processing/drawing run parent-first (tree order). `process_priority` overrides.

## Autoloads

```gdscript
# project.godot:
# [autoload]
# GameState="*res://scripts/game_state.gd"

# game_state.gd
extends Node
var score := 0

# anywhere:
GameState.score += 10
```

- Access by name directly; or `get_node("/root/GameState")`.
- Never `free()`/`queue_free()` an autoload at runtime — engine crash.

## Groups

```gdscript
func _ready():
    add_to_group("mobs")                      # also set in the editor Groups dock

get_tree().call_group("mobs", "queue_free")   # call a method on every member
var mobs := get_tree().get_nodes_in_group("mobs")
if body.is_in_group("mob"):
    body.squash()
```

Group names in snake_case. Nodes stay in groups while attached to the tree.

## Scene switching

```gdscript
get_tree().change_scene_to_file("res://levels/level2.tscn")
get_tree().reload_current_scene()             # restart (retry screens)
```

Both delete the current scene immediately. For a deferred/controlled switch, use the autoload pattern: `call_deferred` a method that frees `current_scene`, instantiates the new one, and re-adds it under root.

## Pausing

```gdscript
get_tree().paused = true      # stops physics + processing per each node's process_mode
```

Nodes keep running only if their `process_mode` is `PROCESS_MODE_ALWAYS` (or `WHEN_PAUSED`).

## get_tree() cookbook

| Call | Purpose |
| ---- | ------- |
| `get_tree().quit()` | exit the game |
| `get_tree().reload_current_scene()` | restart level |
| `get_tree().create_timer(1.0).timeout` | awaitable one-shot delay |
| `get_tree().paused` | pause state |
| `get_tree().root` | root viewport (`/root`) |
| `get_tree().current_scene` | current scene root |
| `get_tree().call_group(g, m)` | group message |
| `get_tree().change_scene_to_file(p)` | level change |

## Paths

- `res://` — project root (read-only in exports)
- `user://` — writable saves/settings: `user://save.json` (`%APPDATA%\Godot\app_userdata\<name>` / `~/Library/Application Support/Godot/app_userdata/<name>` / `~/.local/share/godot/app_userdata/<name>`)
- `ProjectSettings.globalize_path("res://x")` → absolute OS path
- All separators are `/`, even on Windows.

## Signals beyond the basics

```gdscript
# one-shot connection
button.pressed.connect(_on_pressed, CONNECT_ONE_SHOT)
# defer to end of frame (safe with tree edits)
mob.tree_exiting.connect(_cleanup, CONNECT_DEFERRED)
# await instead of connecting
await timer.timeout
# check/disconnect
if button.pressed.is_connected(_on_pressed):
    button.pressed.disconnect(_on_pressed)
```

Useful built-in signals: `Node.ready`, `Node.tree_entered` / `tree_exited` / `tree_exiting`, `Timer.timeout`, `CanvasItem.visibility_changed`, `Area2D.body_entered` / `body_exited`, `AnimatedSprite2D.animation_finished`, `AnimationPlayer.animation_finished` (never fires for looping animations), `Button.pressed`, `VisibleOnScreenNotifier2D.screen_exited`.
