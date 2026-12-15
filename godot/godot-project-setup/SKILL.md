---
name: godot-project-setup
description: Bootstrap and configure Godot projects — project.godot anatomy, input actions (project text and runtime InputMap), autoload singletons, main scene, display and stretch settings, and the asset import pipeline. Use when creating a new Godot project from scratch, editing project.godot, defining input actions or autoloads in text, importing assets headlessly, or diagnosing "no main scene defined" / missing-input errors.
license: MIT
metadata:
  author: greedychipmunk
  version: "1.0"
---

# Godot project setup & configuration

> **Scope:** targets Godot 4.x. `project.godot` text formats below were verified live against Godot 4.6.3 stable (input actions, autoloads, main scene, display all round-tripped through a real project); key constants are from the official class reference.

## Bootstrap: the minimal project

A Godot project is just a directory with a `project.godot` file:

```ini
; Engine configuration file.
config_version=5

[application]

config/name="My Game"
run/main_scene="res://scenes/main.tscn"
config/features=PackedStringArray("4.6")

[display]

window/size/viewport_width=480
window/size/viewport_height=720
```

No editor needed — write this file, then build scenes (see the `godot-mcp` skill) and scripts. `config_version=5` is the Godot 4 format.

**Folder convention** (from the official tutorials):

```
project.godot
scenes/       # .tscn scene files
scripts/      # .gd scripts (or co-located with their scenes)
art/          # images, models, fonts
audio/        # .ogg / .wav
```

## The settings that matter for agent-driven games

| Setting | Section | Why it matters |
| ------- | ------- | -------------- |
| `run/main_scene` | `[application]` | **Required to run.** Without it: *"Can't run project: no main scene defined"* |
| `config/features` | `[application]` | Version compatibility marker |
| `window/size/viewport_width/height` | `[display]` | Game resolution |
| stretch mode + aspect | `[display]` | Window resize behavior (`canvas_items` + `keep` is the 2D tutorial default) |
| `[input]` actions | `[input]` | Custom actions for `Input.is_action_pressed(...)` |
| `[autoload]` | `[autoload]` | Global singletons (game state, music, utilities) |
| `2d/default_gravity` | `[physics]` | Read by `get_gravity()` in CharacterBody2D scripts |

Full anatomy with copy-paste blocks: [references/project-godot.md](references/project-godot.md).

## Input actions — two ways, both text

Actions like `move_left` must exist before scripts call `Input.is_action_pressed("move_left")`. There is no MCP tool for this; edit files.

**Option A — declare in `project.godot` `[input]`** (verified format, works everywhere):

```ini
[input]

jump={
"deadzone": 0.5,
"events": [Object(InputEventKey,"resource_local_to_scene":false,"resource_name":"","device":-1,"window_id":0,"alt_pressed":false,"shift_pressed":false,"ctrl_pressed":false,"meta_pressed":false,"pressed":false,"keycode":0,"physical_keycode":32,"key_label":0,"unicode":32,"location":0,"echo":false,"script":null)
]
}
```

**Option B — register at runtime** (in an autoload's `_ready`):

```gdscript
func _ready() -> void:
    if not InputMap.has_action("move_left"):
        InputMap.add_action("move_left", 0.5)
        var ev := InputEventKey.new()
        ev.physical_keycode = KEY_A
        InputMap.action_add_event("move_left", ev)
```

Prefer `physical_keycode` (keyboard-position based, layout independent) over `keycode` (character-mapped). Keycode table and both methods in detail: [references/input-map.md](references/input-map.md).

## Autoload singletons

Global state that survives scene changes — game state, persistent music, helpers:

```ini
[autoload]

GameState="*res://scripts/game_state.gd"
MusicPlayer="*res://scenes/music_player.tscn"
```

The leading `*` enables the singleton; without it the entry is listed but inactive. Access from any script: `GameState.score`, or `get_node("/root/GameState")`. Autoloads instantiate before the main scene in a normal run (they do **not** instantiate in `godot --script` mode — that's a script-mode artifact, not a config error).

## Asset import

Assets (`.png`, `.glb`, `.wav`, fonts) are not used raw — Godot imports them into `.godot/imported/` and tracks them with `.import` sidecar files. Two ways to trigger import without the GUI editor:

```sh
godot --headless --path . --import     # import all assets, then exit
godot --headless --path . --editor --quit-after 2   # alternative: brief editor run
```

Run this after adding new assets and before `load_sprite` or any `load("res://art/...")`. The `.godot/` directory is generated state — never commit it; `.import` files are committed.

## Display & stretch (2D)

The official 2D tutorial settings — fixed internal resolution, content scales with the window:

```ini
[display]

window/size/viewport_width=480
window/size/viewport_height=720
window/stretch/mode="canvas_items"
window/stretch/aspect="keep"
```

Scripts that clamp the player to the screen (`get_viewport_rect().size`) stay correct at any window size with these settings.

## Validate offline

```sh
python scripts/check_project.py path/to/project.godot
python scripts/check_project.py --dir path/to/project   # finds project.godot files
```

Checks `config_version`, main-scene existence, autoload paths, `[input]` event blocks, and display integers without launching Godot. Tests: [tests/test_check_project.py](tests/test_check_project.py).

## Running the project

| Mode | Command / tool |
| ---- | --------------- |
| MCP debug run | `run_project` + `get_debug_output` (see `godot-mcp` skill) |
| Headless smoke test | `godot --headless --path . --quit-after 3` |
| With editor | `launch_editor` or `godot -e --path .` |

## Additional resources

- [references/project-godot.md](references/project-godot.md) — every section you'll edit
- [references/input-map.md](references/input-map.md) — actions, keycodes, gamepad notes
- Companion skills: `godot-mcp` (scene building + run loop), `godot-gdscript`, `godot-2d-games`, `godot-3d-games`
